import struct

def encode_bw(instr_va, target_va):
    offset = target_va - (instr_va + 4)
    assert offset % 2 == 0
    V = (offset >> 1) & 0xFFFFFF
    S = (V >> 23) & 1
    I1 = (V >> 22) & 1
    I2 = (V >> 21) & 1
    imm10 = (V >> 11) & 0x3FF
    imm11 = V & 0x7FF
    J1 = 1 ^ I1 ^ S
    J2 = 1 ^ I2 ^ S
    hw1 = 0xF000 | (S << 10) | imm10
    hw2 = 0x9000 | (J1 << 13) | (J2 << 11) | imm11
    return struct.pack("<HH", hw1, hw2)

SRC = "/root/camdev1_v13_fix.so"

OFFSET1 = 0x14742
NEW1 = bytes.fromhex("10f05dbc")  # unchanged, target still VA 0x26000

OFFSET2 = 0x147e6
jump2_va = 0x157e6
jump2_target = 0x26080  # fix_hook2's new position
NEW2 = encode_bw(jump2_va, jump2_target)
print("computed jump2 bytes:", NEW2.hex())

with open(SRC, "r+b") as f:
    f.seek(OFFSET1)
    f.write(NEW1)

    f.seek(OFFSET2)
    old2 = f.read(4)
    assert old2 == bytes.fromhex("3846a047"), f"unexpected bytes: {old2.hex()}"
    f.seek(OFFSET2)
    f.write(NEW2)

with open(SRC, "rb") as f:
    f.seek(OFFSET1); c1 = f.read(4)
    f.seek(OFFSET2); c2 = f.read(4)
    assert c1 == NEW1
    assert c2 == NEW2
    print("jump1:", c1.hex())
    print("jump2:", c2.hex())
