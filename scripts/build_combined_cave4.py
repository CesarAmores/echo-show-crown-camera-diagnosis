with open("/root/trampoline5_patched.bin", "rb") as f:
    v7_cave = f.read()
with open("/root/fix_hook2_patched.bin", "rb") as f:
    fix = f.read()

print("v7 cave length:", len(v7_cave))
assert len(v7_cave) == 60

combined = bytearray(v7_cave)
pad_len = 0x40 - len(combined)
assert pad_len >= 0
combined += bytes(pad_len)
combined += fix

print("combined length:", len(combined))

with open("/root/combined_cave4.bin", "wb") as f:
    f.write(combined)
print("saved /root/combined_cave4.bin")
