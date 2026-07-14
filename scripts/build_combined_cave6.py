with open("/root/trampoline7_patched.bin", "rb") as f:
    tramp7 = f.read()
with open("/root/fix_hook2_patched_v3.bin", "rb") as f:
    fix = f.read()

print("trampoline7 length:", len(tramp7))
assert len(tramp7) == 116

combined = bytearray(tramp7)
pad_len = 0x80 - len(combined)
assert pad_len >= 0
combined += bytes(pad_len)
assert len(combined) == 0x80
combined += fix

print("combined length:", len(combined), hex(len(combined)))

with open("/root/combined_cave6.bin", "wb") as f:
    f.write(combined)
print("saved /root/combined_cave6.bin")
