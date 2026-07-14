import struct

with open("/root/trampoline7.bin", "rb") as f:
    raw = f.read()
print("trampoline7.bin length:", len(raw))
assert len(raw) == 116

# add rX, pc instruction addresses (from objdump disassembly, VA base 0x26000)
ADD_BUF_PC          = 0x26046
ADD_SHI_BASE_PC     = 0x2604a
ADD_MUTEX_LOCK_PC   = 0x26056
ADD_INIT_PC         = 0x26062
ADD_MUTEX_UNLOCK_PC = 0x2607e
ADD_JUMPBACK_PC     = 0x26094

# targets
BUF_VA       = 0x25000
SHI_BASE_VA  = 0x23cf8
INIT_VA      = 0x1e76d
JUMPBACK_VA  = 0x15749
MUTEX_LOCK_GOT_VA   = 0x229f4   # pristine 0x219f4 + 0x1000 LIEF shift
MUTEX_UNLOCK_GOT_VA = 0x229f8   # pristine 0x219f8 + 0x1000 LIEF shift

def lit(target, add_pc_addr):
    return (target - (add_pc_addr + 4)) & 0xFFFFFFFF

buf_lit = lit(BUF_VA, ADD_BUF_PC)
shi_base_lit = lit(SHI_BASE_VA, ADD_SHI_BASE_PC)
init_lit = lit(INIT_VA, ADD_INIT_PC)
jumpback_lit = lit(JUMPBACK_VA, ADD_JUMPBACK_PC)
mutex_lock_lit = lit(MUTEX_LOCK_GOT_VA, ADD_MUTEX_LOCK_PC)
mutex_unlock_lit = lit(MUTEX_UNLOCK_GOT_VA, ADD_MUTEX_UNLOCK_PC)

print("buf_lit:", hex(buf_lit))
print("shi_base_lit:", hex(shi_base_lit))
print("init_lit:", hex(init_lit))
print("jumpback_lit:", hex(jumpback_lit))
print("mutex_lock_lit:", hex(mutex_lock_lit))
print("mutex_unlock_lit:", hex(mutex_unlock_lit))

# literal pool offsets within trampoline7.bin (relative to file start, VA base 0x26000):
# buf_lit              @ 0x26098 -> rel 0x58
# shi_base_lit         @ 0x2609c -> rel 0x5c
# init_lit             @ 0x260a0 -> rel 0x60
# spin_count_lit       @ 0x260a4 -> rel 0x64 (leave unchanged)
# jumpback_lit         @ 0x260a8 -> rel 0x68
# mutex_lock_got_lit   @ 0x260ac -> rel 0x6c
# mutex_unlock_got_lit @ 0x260b0 -> rel 0x70

patched = bytearray(raw)
patched[0x58:0x5c] = struct.pack("<I", buf_lit)
patched[0x5c:0x60] = struct.pack("<I", shi_base_lit)
patched[0x60:0x64] = struct.pack("<I", init_lit)
patched[0x68:0x6c] = struct.pack("<I", jumpback_lit)
patched[0x6c:0x70] = struct.pack("<I", mutex_lock_lit)
patched[0x70:0x74] = struct.pack("<I", mutex_unlock_lit)

spin_val = struct.unpack("<I", patched[0x64:0x68])[0]
print("spin_count_lit (unchanged):", spin_val)

with open("/root/trampoline7_patched.bin", "wb") as f:
    f.write(patched)
print("saved /root/trampoline7_patched.bin, length:", len(patched))
