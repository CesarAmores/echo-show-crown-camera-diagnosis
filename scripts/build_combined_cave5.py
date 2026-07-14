with open("/root/trampoline6_patched.bin", "rb") as f:
    tramp6 = f.read()
with open("/root/fix_hook2_patched_v2.bin", "rb") as f:
    fix = f.read()

print("trampoline6 length:", len(tramp6))
assert len(tramp6) == 84

combined = bytearray(tramp6)
pad_len = 0x60 - len(combined)
assert pad_len >= 0
combined += bytes(pad_len)
assert len(combined) == 0x60
combined += fix

print("combined length:", len(combined), hex(len(combined)))

with open("/root/combined_cave5.bin", "wb") as f:
    f.write(combined)
print("saved /root/combined_cave5.bin")
