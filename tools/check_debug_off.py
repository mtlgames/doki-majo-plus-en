"""Verify no debug tool, marker text, or QA override is compiled into build/dokimajo_en.nds.

Usage:
    python -X utf8 tools/check_debug_off.py [--rom build/dokimajo_en.nds]
"""
import argparse
import json
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9_patch  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
from tbl import Table  # noqa: E402

FORBIDDEN_ASCII = (
    b"The quick brown fox jumps over the lazy dog.",
    b"warp.lua",
    b"viewer.lua",
    b"DEBUG_WARP",
    b"GOD_MODE",
)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "build" / "dokimajo_en.nds"))
    args = ap.parse_args(argv)

    built_path = Path(args.rom)
    if not built_path.is_file():
        print(f"missing ROM: {built_path}", file=sys.stderr)
        return 1

    orig_bytes = (ROOT / "rom" / "Doki Majo Plus (Japan).nds").read_bytes()
    built_bytes = built_path.read_bytes()
    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    built_rom = ndspy.rom.NintendoDSRom(built_bytes)

    # 1. ARM9 matches clean production patch (only asm/hooks.asm VWF/centering hooks + 99 .rodata strings).
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")
    arm9_doc = json.loads((ROOT / "script" / "arm9" / "rodata.json").read_text(encoding="utf-8"))
    reloc = []
    for e in arm9_doc["entries"]:
        b = insert.encode_entry(e, en_tbl, marker=False, qa_map={})
        if b is not None:
            reloc.append((arm9_patch.BASE + e["offset"], [int(r, 16) for r in e["refs"]], b))
    want_arm9, meta = arm9_patch.patch_arm9(bytes(orig_rom.arm9), reloc)
    if bytes(built_rom.arm9) != want_arm9:
        print("FAIL: built arm9.bin does not match clean production patch", file=sys.stderr)
        return 1

    # 2. No marker filler or debug strings anywhere in arm9.bin or patched text files.
    fmap = extract.walk_files(built_rom)
    for needle in FORBIDDEN_ASCII:
        if needle in bytes(built_rom.arm9):
            print(f"FAIL: forbidden debug/marker bytes {needle!r} in arm9.bin", file=sys.stderr)
            return 1
    for p in sorted(fmap):
        if p.startswith("_Data/Script/") and p.endswith(".dat"):
            data = bytes(built_rom.files[fmap[p]])
            for needle in FORBIDDEN_ASCII:
                if needle in data:
                    print(f"FAIL: forbidden debug/marker bytes {needle!r} in {p}", file=sys.stderr)
                    return 1

    print(
        f"debug_off OK: arm9.bin matches clean production patch "
        f"(block3={meta['block3_len']:#x}B @ {meta['block3_ram']:#x}, 0 debug/marker artifacts)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
