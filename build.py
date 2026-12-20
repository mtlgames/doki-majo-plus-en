"""build.py: build build/dokimajo_en.nds from rom/ (checks the dump against rom.sha1 first).

Until the insert step exists this is the identity rebuild (unpack + repack, no edits)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import check_rom  # noqa: E402
import ndsrom  # noqa: E402
import ndspy.rom  # noqa: E402

ORIG = ROOT / "rom" / "Doki Majo Plus (Japan).nds"
OUT = ROOT / "build" / "dokimajo_en.nds"


def main():
    check_rom.check()
    orig = ORIG.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    data = ndsrom.save(rom, orig)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(data)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
