import lief

SRC = "/root/pristine_for_lief.so"
DST = "/root/camdev1_v12_fix.so"

with open("/root/combined_cave5.bin", "rb") as f:
    CAVE_BYTES = f.read()
print("cave length:", len(CAVE_BYTES))

b = lief.ELF.parse(SRC)

seg_buf = lief.ELF.Segment()
seg_buf.type = lief.ELF.Segment.TYPE.LOAD
seg_buf.flags = lief.ELF.Segment.FLAGS.R | lief.ELF.Segment.FLAGS.W
seg_buf.content = [0] * 0x100
seg_buf.alignment = 0x1000
new_buf = b.add(seg_buf)
print("BUF segment VA:", hex(new_buf.virtual_address))
assert new_buf.virtual_address == 0x25000

seg_code = lief.ELF.Segment()
seg_code.type = lief.ELF.Segment.TYPE.LOAD
seg_code.flags = lief.ELF.Segment.FLAGS.R | lief.ELF.Segment.FLAGS.X
seg_code.content = list(CAVE_BYTES)
seg_code.alignment = 0x1000
new_code = b.add(seg_code)
print("CODE segment VA:", hex(new_code.virtual_address))
assert new_code.virtual_address == 0x26000

b.write(DST)
print("Saved:", DST)
