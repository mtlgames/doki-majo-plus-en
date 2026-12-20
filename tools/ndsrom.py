"""ndsrom.py ROM.nds   -- ndspy rebuild with no edits; exit 0 if byte-identical, else print the first diffs, exit 1.

In a build: `out = ndsrom.save(rom, orig)` instead of `rom.save()` (copy this file into tools/). ndspy's save is not
byte-exact against a retail dump; save() undoes it:
  - ndspy writes its RSA-signature offset into the zero gap at 0x1000;
  - it trims the image to the used size, a cart is 0xFF-padded to its full size;
  - it zero-pads the last file to 0x20 and rounds header 0x80 (used size) up, where a retail ROM with no
    signature (0xFF there) ends at the last file's unaligned end. Header 0x80 and its CRC must still follow an
    edit (trimmers cut at 0x80), so they are recomputed, not copied;
  - zero-length files share a FAT offset (start == end) and ndspy loses them in its sortedFileIds
    duplicate-key map, so it appends them at the end of the image. Their original FAT entry is kept.
"""
import struct
import sys

import ndspy.rom
from ndspy import _common


def save(rom, orig):
	out = bytearray(rom.save())
	out[0x1000:0x1004] = orig[0x1000:0x1004]
	fat, size = struct.unpack_from("<II", out, 0x48)
	fat_o = struct.unpack_from("<I", orig, 0x48)[0]
	for i in range(size // 8):
		o_start, o_end = struct.unpack_from("<II", orig, fat_o + 8 * i)
		n_start, n_end = struct.unpack_from("<II", out, fat + 8 * i)
		if o_start == o_end and n_start == n_end:  # still empty: keep the retail entry
			out[fat + 8 * i:fat + 8 * i + 8] = orig[fat_o + 8 * i:fat_o + 8 * i + 8]
	used = struct.unpack_from("<I", orig, 0x80)[0]
	if set(orig[used:used + 0x88]) <= {0xFF}:  # no signature: shortcut, a signed (download play) ROM keeps ndspy's layout
		end = max(struct.unpack_from("<II", out, fat + 8 * i)[1] for i in range(size // 8)) if size else used
		del out[end:]
		struct.pack_into("<I", out, 0x80, end)
		struct.pack_into("<H", out, 0x15E, _common.crc16(out[:0x15E]))
	return bytes(out + b"\xff" * (len(orig) - len(out)))


if __name__ == "__main__":
	if sys.argv[1:] in (["-h"], ["--help"]):
		sys.exit(print(__doc__))
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	orig = open(sys.argv[1], "rb").read()
	new = save(ndspy.rom.NintendoDSRom(orig), orig)
	if new == orig:
		sys.exit(print("identical"))
	diffs = [c for c in range(0, max(len(new), len(orig)), 0x1000) if new[c:c + 0x1000] != orig[c:c + 0x1000]]
	print("sizes %#x %#x; %d differing 4 KiB blocks, first at %s" % (len(orig), len(new), len(diffs), ", ".join(hex(c) for c in diffs[:8])))
	sys.exit(1)
