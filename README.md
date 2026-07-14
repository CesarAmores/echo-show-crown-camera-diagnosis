# Echo Show "crown" (MT8163) front camera: diagnosis + partial binary fix

This is a writeup of an investigation into the non-functional front-facing camera
(OV9734 sensor) on unofficial LineageOS 18.1 (Android 11) for the Amazon Echo Show 8
"crown" (MediaTek MT8163). It almost certainly applies to the other devices in the
family that share the same 2017-era MTK camera1 HAL blob (checkers / cronos, and
possibly other MT816x-class devices using `TARGET_HAS_LEGACY_CAMERA_HAL1`).

The camera never worked on any unofficial LineageOS 11 build I'm aware of for this
device family. This is **not a full fix** — three of four identified bugs are
resolved, the fourth is diagnosed but not yet fixed — but it moves the failure point
much further into the camera init/preview pipeline than before, and documents a
reusable methodology (binary patching a stripped, Treble-shimmed HAL1 `.so` via LIEF
segment injection) that should make finishing this tractable.

**tl;dr**: `camera.device@1.0-impl.so` (the AOSP `TARGET_HAS_LEGACY_CAMERA_HAL1`
compatibility shim) has two real bugs of its own that crash every single camera open
attempt before any frame is ever produced. Underneath it, `libcam.client.so` (the MTK
proprietary blob) has at least one more crash once preview buffers start flowing.
Below is exactly what's wrong, how to reproduce it, and how it was patched.

## Setup used for all of this

- Device: Echo Show 8 "crown", MT8163, OV9734 front sensor
- ROM: unofficial LineageOS 18.1 (`18.1-20251108-UNOFFICIAL-crown`, Android 11)
- Shim: AOSP `hardware/interfaces/camera/device/1.0/default` (`TARGET_HAS_LEGACY_CAMERA_HAL1`)
- Vendor blob: `libcam.client.so` / `libcam.device1.so` (MediaTek, ~2017, targets Android 7-era camera1 HAL)
- Toolchain for patches: NDK r25c (`armv7a-linux-androideabi30-clang`, `ld.lld`,
  `llvm-objcopy`, `llvm-objdump`, `llvm-readelf`), Python 3 + [LIEF](https://lief.re/)
  for ELF segment injection, Ghidra 11.2.1 headless for decompilation.

## Bug 1 (FIXED) — corruption in `CameraDevice::sGetMemory`

**Crash**: `SIGSEGV`, `CameraDevice::sGetMemory(...)+18`, fault addr `0x8c`.

**Cause**: `HandleImporter` (`sHandleImporter`, the process-wide singleton the AOSP
shim uses to talk to gralloc) was never actually initialized before this code path
used it. The original (unmodified) shim binary writes the **address** of the
`sp<IMapper>` V2.0 slot into a captured-lambda-state stack slot, where the real
(deployed, working) code on other devices writes the slot's **value** (the
dereferenced pointer). Root-caused by binary-diffing against
`camera.device@1.0-impl.jf.so` from an *official* Samsung `jfltexx` LineageOS 18.1
nightly, which uses the exact same AOSP shim source (`TARGET_HAS_LEGACY_CAMERA_HAL1`)
— that device's camera HAL binary is bit-identical in the AOSP-authored parts, so a
side-by-side disassembly diff isolates exactly what the vendor's build differs on.

**Fix**: `scripts/trampoline5.s`. Calls `HandleImporter::initializeLocked(&sHandleImporter)`,
then adds a missing dereference (`ldr r1, [r1]`) before storing the real mapper
pointer where the crash site expects it.

## Bug 2 (FIXED) — `std::bad_function_call` in `BsMapper::importBuffer`

**Crash**: C++ exception from invoking an empty `std::function`, inside the lambda
callback `HandleImporter::importBuffer` builds for the mapper HIDL call.

**Cause**: the vtable pointer + captured-lambda-state (for the `std::function` object
libc++ builds on the stack) were being written into the **wrong stack slot** — `r6`
(really the storage for a totally unrelated `hidl_handle` constructor call a few
instructions earlier) instead of `r7` (the real "this" for the callback, used
directly by the final `blx r4` invocation in the unmodified code). Also found by
diffing against the Samsung reference binary — the reference device's disassembly of
the structurally identical function made it obvious which register the compiler
actually used as the callback's `this`.

**Fix**: `scripts/fix_hook2.s`. Writes vtable pointer + two captured variables into
`r7` instead of `r6`/`r2`, using the same buffer-writing pattern the original
(working, official) binary uses.

## Bug 3 (root-caused, partially fixed) — `BsMapper::importBuffer` NULL `mImpl`, cold-boot-only

**Crash**: real `SIGSEGV`, `SEGV_MAPERR`, `fault addr 0x0`, "Cause: null pointer
dereference", inside `BsMapper::importBuffer(...)+106` (`android.hardware.graphics.mapper@2.0.so`,
stock AOSP code, not the vendor blob). Always immediately preceded by
`E CamDev@1.0-impl: commonInitialization: memory map failed!` in logcat (a red
herring — that specific log line comes from an unrelated function,
`CameraHeapMemory::commonInitialization`, that happens to run moments earlier on the
same thread and fails independently; the two are not causally linked, they're just
close together in time).

**Reproducibility**: 8/8 on a *clean* boot (full reboot, screen woken + unlocked,
first camera open after `sys.boot_completed`). **0/many** on a "warm" system (camera
already opened/closed once). This is why it went unnoticed for so long — any manual
testing that opens the camera app twice in a row never sees it, because `init`
auto-respawns the crashed `camera-provider` process and the *second* process's first
attempt (almost) always succeeds.

**Root cause** (confirmed via Ghidra decompilation of the real `mapper@2.0.so` pulled
from the device, not guesswork):

```c
// BsMapper::importBuffer, decompiled:
(**(code **)(**(int **)(param_2 + 0x30) + 0x38))(&local_70, *(int **)(param_2+0x30), param_3, &local_58);
```
`param_2+0x30` is `BsMapper::mImpl` — the wrapped real `IMapper` implementation. The
crash is dereferencing `mImpl`'s vtable when `mImpl == nullptr`. Decompiling
`BsMapper::BsMapper(sp<IMapper>)` confirms the constructor accepts a null `sp<IMapper>`
**silently** — `if (param_2 != 0) incStrong(...)`, no error, no exception — so a
failed underlying fetch produces a `BsMapper` that only crashes on first real use.

Tracing further up (also via Ghidra, on `HandleImporter::initializeLocked` in the
pristine `camera.device@1.0-impl.so`):

```c
void HandleImporter::initializeLocked(HandleImporter *this) {
  if (this[4] == 0) {                    // if (!mInitialized)
    ...IMapper::V4_0::getService()...     // always fails, not in device manifest
    ...IMapper::V3_0::getService()...     // always fails, not in device manifest
    ...IMapper::V2_0::getService()...     // passthrough fetch of the vendor gralloc module
    if (iVar2 == 0) {                     // if even V2.0 failed
      __android_log_print(ERROR, ...);
      goto LAB_...;                       // returns WITHOUT setting mInitialized!
    }
    this[4] = 1;                          // mInitialized = true, ONLY on success
  }
}
```

So AOSP's own retry semantics are actually correct — `mInitialized` is a
sticky-on-success flag, not a sticky-on-attempt flag, and a second call would
genuinely retry. The problem is that on a cold boot, the vendor's `mapper@2.0`
passthrough module (`dlopen` + `HIDL_FETCH_IMapper`) fails on its first invocation
— almost certainly because the kernel ION allocator isn't ready yet, evidenced by
`E ion: ioctl c0044901 failed with code -1: Invalid argument` appearing at the exact
same timestamp every single time — and the crashing process only ever calls
`initializeLocked()` **once** before it dies, so the theoretically-working retry
mechanism never gets a second chance within that process's lifetime.

**Fix attempted** (`scripts/trampoline7.s`, deployed as `binaries/camdev1_v13_fix.so`
— **NOT production-ready, see Bug 4 below**): wraps the call to `initializeLocked` in
a bounded retry loop (6 attempts, busy-wait spin between attempts — no `usleep`/libc
sleep call needed, avoids resolving another GOT symbol) and — critically — takes
`sHandleImporter`'s own `pthread_mutex_t` (it's the object's first member) before the
loop and releases it after, exactly like the real AOSP caller does. **A first version
without the mutex (`camdev1_v12_fix.so`, not included) corrupted memory** — real AOSP
code takes this lock before calling `initializeLocked` (confirmed by decompiling the
actual real caller, which does `pthread_mutex_lock((pthread_mutex_t*)this)` before
checking `mInitialized`), and skipping it let a second, concurrent thread race on
`HandleImporter`'s internal `sp<IMapper>` ref-counting while the retry loop held the
object in a half-initialized state for hundreds of milliseconds — crashing somewhere
completely unrelated (`__func<...>::__clone()`, execution jumping into `[stack]`).
With the mutex added, that specific corruption is gone, and the `commonInitialization`
crash no longer reproduces — but see Bug 4.

## Bug 4 (found, NOT fixed) — crash in `sp<VendorTagDescriptorCache>::~sp()`, only reachable after Bug 3 is patched

With the Bug 3 fix applied (mutex + retry), the process gets further than it has ever
gotten before, then crashes again:

```
signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x20508
r0  00020508  r1  ef1accb8  r2  ef1a5a13  r3  00000000
r6  00000029
backtrace:
  #00 sp<VendorTagDescriptorCache>::~sp()+12
  #01 pc 0x00000029 <unknown>
```
`r0` == fault addr exactly, and `r6` == the bogus "return address" for frame #01 —
both small integers, not plausible pointers, i.e. some register/stack slot got
corrupted with a small integer value somewhere before this destructor ran. Not yet
root-caused. It's unclear whether this is a residual bug in the retry-loop patch
itself (e.g. some interaction with `TaskRunner` background threads that
`BsMapper`'s constructor spawns — each retry that gets far enough to construct a new
`BsMapper` also calls `TaskRunner::start()`, so a slow/retried init could plausibly
end up starting more than one) or a genuinely separate, pre-existing bug that was
simply unreachable until now because Bug 3 always killed the process first.

**This is the next thing to chase.** `binaries/camdev1_v13_fix.so` should NOT be
treated as more than a debugging waypoint — install `camdev1_v11_fix.so` for a
stable (if camera-still-broken) baseline instead.

## Methodology notes (useful regardless of where this bug hunt goes next)

- **LIEF's `add_pltgot_relocation()` is broken** (upstream issue
  [lief-project/LIEF#184](https://github.com/lief-project/LIEF/issues/184)) — it
  corrupts relocations and causes `SIGBUS` in the dynamic linker. Don't use it.
  Instead, add two plain `LOAD` segments (`b.add(lief.ELF.Segment())`) — one
  writable-zeroed scratch buffer, one executable code cave — and reference them with
  **PC-relative addressing only** (`ldr rX, [pc,#n]; add rX, pc`), computed against
  the segments' *final* virtual addresses. No new dynamic symbols, no new
  relocations, nothing the linker needs to touch.
- **LIEF shifts existing addresses by `+0x1000`** when it grows the program header
  table to fit new segments — anything you compute from the pristine binary's
  `readelf`/`nm` output (existing GOT slots, existing function addresses) needs that
  offset added when used from code that runs in the *patched* binary. Verify with
  `llvm-readelf -r` on the actual output file, don't assume the shift is always
  exactly `0x1000` — re-derive it per build.
- Calling an already-imported libc/AOSP symbol from injected code: find its GOT slot
  via `llvm-readelf -r pristine.so | grep symbol_name` (use `llvm-readelf`, not GNU
  `readelf` — GNU truncates long C++ demangled names with `[...]`), add the LIEF
  shift, then `ldr r2, [pc,#n]; add r2, pc; ldr r2, [r2]; blx r2` to call through it.
- The NDK integrated assembler mis-encodes some standalone absolute `b.w` branches
  when a `.s` file is assembled in isolation (single-instruction files can get a
  wrong 32-bit Thumb2 T4 encoding). Verify computed branch bytes against a hand
  reference (see the `encode_bw`/`decode_bw` functions in `scripts/encode_bw_v12.py`,
  cross-checked against a known-working branch) rather than trusting the assembler's
  output for a lone `b.w`.
- Android's `debuggerd` intercepts live `SIGSEGV`s before an externally-attached
  `lldb-server`/`ptrace` debugger reliably gets a chance to stop on them — only
  post-crash `SIGABRT`s are reliably catchable live this way. To inspect live
  register state at an arbitrary point, self-inject a call to
  `__android_log_print` (resolved via its own GOT slot the same way as above) rather
  than relying on an attached debugger for `SIGSEGV`s.
- Clean-boot testing matters a lot here: several of these bugs (Bug 3 especially)
  are **100% invisible** unless you do a full reboot, wake+unlock the screen, and
  open the camera app as the very first action — `adb shell input keyevent
  KEYCODE_WAKEUP && adb shell wm dismiss-keyguard` before every single test, always
  after a fresh `adb reboot`, not just once at the start of a session.

## Files in this package

- `README.md` — this file
- `scripts/` — every build/patch script, in the order they were developed:
  - `trampoline5.s` — Bug 1 fix (the original working cave)
  - `fix_hook2.s` — Bug 2 fix
  - `trampoline6.s` — Bug 3 fix attempt WITHOUT the mutex (do not use — corrupts memory, kept for reference only)
  - `trampoline7.s` — Bug 3 fix WITH the mutex (current best attempt)
  - `patch_fixhook2_literals.py`, `patch_trampoline6_literals.py`, `patch_trampoline7_literals.py` — PC-relative literal-pool patchers for each cave revision
  - `build_combined_cave4.py` / `...5.py` / `...6.py` — concatenate cave stages into one blob
  - `add_final_v11.py` / `...v12.py` / `...v13.py` — LIEF segment injection
  - `patch_jumps_v11.py` / `...v12.py` / `...v13.py` — patch the two `b.w` redirects into the injected cave
  - `encode_bw_v12.py` — verified Thumb2 T4 branch encoder/decoder used to compute the jump redirects
- `binaries/`
  - `pristine_for_lief.so` — unmodified reference `camera.device@1.0-impl.so` from this ROM build, useful as a diffing baseline
  - `camdev1_v11_fix.so` — **stable**: Bug 1 + Bug 2 fixed, Bug 3 still crashes (deterministically, on cold boot only)
  - `camdev1_v13_fix.so` — **experimental**: Bug 1 + Bug 2 + Bug 3 fixed, but exposes Bug 4 (not yet fixed) — do not use as a daily driver

Happy to share raw logcat captures / tombstones for any of this on request, and to
keep iterating if this is useful to whoever picks up the camera work next.
