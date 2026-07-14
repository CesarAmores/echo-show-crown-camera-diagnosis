import struct

SRC = "/root/fix_hook2.bin"
DST = "/root/fix_hook2_patched.bin"
BASE = 0x26040

with open(SRC, "rb") as f:
    data = bytearray(f.read())

VTABLE_VA = 0x226b4
BUF_ERROR_VA = 0x25080
BUF_HANDLE_VA = 0x25084
JUMPBACK_VA = 0x157ea

def lit(target, add_pc_instr_addr):
    pc = add_pc_instr_addr + 4
    return (target - pc) & 0xFFFFFFFF

patches = [
    (0x26060, 0x26042, VTABLE_VA),
    (0x26064, 0x2604a, BUF_ERROR_VA),
    (0x26068, 0x26050, BUF_HANDLE_VA),
    (0x2606c, 0x2605a, JUMPBACK_VA),
]

for sym_addr, add_pc_addr, target in patches:
    off = sym_addr - BASE
    val = lit(target, add_pc_addr)
    struct.pack_into("<I", data, off, val)
    print(f"offset {hex(off)}: target={hex(target)} -> literal={hex(val)}")

with open(DST, "wb") as f:
    f.write(data)
print("Saved:", DST)
