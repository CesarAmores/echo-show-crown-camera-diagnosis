import struct

with open("/root/trampoline6.bin", "rb") as f:
    raw = f.read()
print("trampoline6.bin length:", len(raw))
assert len(raw) == 84

# add rX, pc instruction addresses (from objdump disassembly, VA base 0x26000)
ADD_BUF_PC       = 0x26046
ADD_SHI_BASE_PC  = 0x2604a
ADD_INIT_PC      = 0x26058
ADD_JUMPBACK_PC  = 0x2607c

# targets (same absolute VAs as used in the original v7 trampoline5, unaffected by cave layout)
BUF_VA       = 0x25000
SHI_BASE_VA  = 0x23cf8
INIT_VA      = 0x1e76d
JUMPBACK_VA  = 0x15749

def lit(target, add_pc_addr):
    return (target - (add_pc_addr + 4)) & 0xFFFFFFFF

buf_lit = lit(BUF_VA, ADD_BUF_PC)
shi_base_lit = lit(SHI_BASE_VA, ADD_SHI_BASE_PC)
init_lit = lit(INIT_VA, ADD_INIT_PC)
jumpback_lit = lit(JUMPBACK_VA, ADD_JUMPBACK_PC)

print("buf_lit:", hex(buf_lit))
print("shi_base_lit:", hex(shi_base_lit))
print("init_lit:", hex(init_lit))
print("jumpback_lit:", hex(jumpback_lit))

# literal pool offsets within trampoline6.bin (relative), from objdump:
# buf_lit      @ 0x26080 -> rel 0x40
# shi_base_lit @ 0x26084 -> rel 0x44
# init_lit     @ 0x26088 -> rel 0x48
# spin_count_lit @ 0x2608c -> rel 0x4c  (already correct, 3000000, leave as-is)
# jumpback_lit @ 0x26090 -> rel 0x50

patched = bytearray(raw)
patched[0x40:0x44] = struct.pack("<I", buf_lit)
patched[0x44:0x48] = struct.pack("<I", shi_base_lit)
patched[0x48:0x4c] = struct.pack("<I", init_lit)
patched[0x50:0x54] = struct.pack("<I", jumpback_lit)

# sanity check spin_count_lit unaffected
spin_val = struct.unpack("<I", patched[0x4c:0x50])[0]
print("spin_count_lit (unchanged):", hex(spin_val))

with open("/root/trampoline6_patched.bin", "wb") as f:
    f.write(patched)
print("saved /root/trampoline6_patched.bin")
