import struct

def encode_bw(instr_va, target_va):
    # T4 unconditional B.W encoding
    offset = target_va - (instr_va + 4)
    assert offset % 2 == 0
    V = (offset >> 1) & 0xFFFFFF  # 24-bit value: S:I1:I2:imm10:imm11
    S = (V >> 23) & 1
    I1 = (V >> 22) & 1
    I2 = (V >> 21) & 1
    imm10 = (V >> 11) & 0x3FF
    imm11 = V & 0x7FF
    J1 = 1 ^ I1 ^ S
    J2 = 1 ^ I2 ^ S
    hw1 = 0xF000 | (S << 10) | imm10
    hw2 = 0x9000 | (J1 << 13) | (J2 << 11) | imm11
    # little-endian: each halfword stored as 2 bytes LE, hw1 first then hw2
    return struct.pack("<HH", hw1, hw2)

def decode_bw(data, instr_va):
    hw1, hw2 = struct.unpack("<HH", data)
    S = (hw1 >> 10) & 1
    imm10 = hw1 & 0x3FF
    J1 = (hw2 >> 13) & 1
    J2 = (hw2 >> 11) & 1
    imm11 = hw2 & 0x7FF
    I1 = 1 ^ (J1 ^ S)
    I2 = 1 ^ (J2 ^ S)
    imm = (S << 23) | (I1 << 22) | (I2 << 21) | (imm10 << 11) | imm11
    # sign extend 24-bit
    if imm & 0x800000:
        imm -= 0x1000000
    offset = imm << 1
    return instr_va + 4 + offset

# sanity check against known-good jump1: file offset 0x14742 -> VA 0x15742, target VA 0x26000, known bytes 10f05dbc
jump1_va = 0x15742
jump1_target = 0x26000
known_bytes = bytes.fromhex("10f05dbc")
computed = encode_bw(jump1_va, jump1_target)
print("known jump1 bytes:", known_bytes.hex())
print("computed jump1 bytes:", computed.hex())
assert computed == known_bytes, "encoder mismatch!"
print("encoder verified OK against known jump1")

decoded = decode_bw(known_bytes, jump1_va)
print("decoded jump1 target:", hex(decoded))
assert decoded == jump1_target

# now compute jump2 for NEW fix_hook2 position (VA 0x26060 instead of 0x26040)
jump2_va = 0x157e6
jump2_new_target = 0x26060
new_jump2_bytes = encode_bw(jump2_va, jump2_new_target)
print("NEW jump2 bytes (target 0x26060):", new_jump2_bytes.hex())

decoded2 = decode_bw(new_jump2_bytes, jump2_va)
print("decoded new jump2 target:", hex(decoded2))
assert decoded2 == jump2_new_target
