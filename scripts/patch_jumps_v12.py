SRC = "/root/camdev1_v12_fix.so"

OFFSET1 = 0x14742
NEW1 = bytes.fromhex("10f05dbc")

OFFSET2 = 0x147e6
NEW2 = bytes.fromhex("10f03bbc")

with open(SRC, "r+b") as f:
    f.seek(OFFSET1)
    old1 = f.read(4)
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
