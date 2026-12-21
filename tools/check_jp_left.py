"""Standalone whole-region leftover-Japanese gate for build/dokimajo_en.nds.

Scans every script (3,104), table (40), and live relocated ARM9 Block #3 string
in the built ROM via the skill's jp_left.py (both default text-like min=4 and
--kanji-runs --min 2). Fails if ANY Japanese run falls outside the exact 852
verified keep-JP fields (130 non-displayed SetGalleryData.dat developer CG
comments + 722 WordData00..09.dat microphone ASR katakana readings).

Usage:
    python -X utf8 tools/check_jp_left.py [--rom build/dokimajo_en.nds]
"""
import argparse
import bisect
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
sys.path.append(SCRIPTS)

import arm9_patch  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import jp_left  # noqa: E402
from tbl import Table  # noqa: E402


def collect_verified_fields(built_bytes: bytes, fmap: dict[str, int], fat_range) -> list[tuple[int, int, str]]:
    """Collect exact ROM byte spans of the 130 SetGalleryData comments + 722 WordData ASR readings."""
    fields: list[tuple[int, int, str]] = []

    gal_s, gal_e = fat_range(fmap["_Data/Gallery/SetGalleryData.dat"])
    gal_data = built_bytes[gal_s:gal_e]
    pos = 1
    for i in range(gal_data[0]):
        pos += 17
        ln = gal_data[pos]
        pos += 1
        fields.append((gal_s + pos, gal_s + pos + ln, f"SetGalleryData[{i}]"))
        pos += ln
    if pos != len(gal_data):
        raise SystemExit(f"SetGalleryData.dat parse mismatch: {pos} != {len(gal_data)}")

    for wp in sorted(p for p in fmap if p.startswith("_Data/Sweet/ASRWordData/WordData/WordData")):
        ws, we = fat_range(fmap[wp])
        wdata = built_bytes[ws:we]
        pos = 1
        for i in range(wdata[0]):
            ln = wdata[pos]
            pos += 1 + ln
            pos += 2  # flags
            rc = wdata[pos]
            pos += 1
            for ri in range(rc):
                rl = wdata[pos]
                pos += 1
                fields.append((ws + pos, ws + pos + rl, f"{Path(wp).stem}[{i}].reading[{ri}]"))
                pos += rl
            pos += 3  # trailer
        if pos != len(wdata):
            raise SystemExit(f"{wp} parse mismatch: {pos} != {len(wdata)}")

    if len(fields) != 130 + 722:
        raise SystemExit(f"expected 852 verified keep-JP fields, got {len(fields)}")
    fields.sort()
    return fields


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "build" / "dokimajo_en.nds"))
    args = ap.parse_args(argv)

    built_path = Path(args.rom)
    if not built_path.is_file():
        print(f"missing ROM: {built_path}", file=sys.stderr)
        return 1

    built_bytes = built_path.read_bytes()
    built_rom = ndspy.rom.NintendoDSRom(built_bytes)
    orig_bytes = (ROOT / "rom" / "Doki Majo Plus (Japan).nds").read_bytes()
    orig_arm9 = ndspy.rom.NintendoDSRom(orig_bytes).arm9
    fmap = extract.walk_files(built_rom)

    fat_off = struct.unpack_from("<I", built_bytes, 0x48)[0]

    def fat_range(fid: int) -> tuple[int, int]:
        return struct.unpack_from("<II", built_bytes, fat_off + 8 * fid)

    verified_fields = collect_verified_fields(built_bytes, fmap, fat_range)
    field_starts = [f[0] for f in verified_fields]

    def enclosing_field(s: int, e: int) -> str | None:
        idx = bisect.bisect_right(field_starts, s) - 1
        if idx >= 0:
            flo, fhi, lbl = verified_fields[idx]
            if flo <= s and e <= fhi:
                return lbl
        return None

    script_paths = [p for p in sorted(fmap) if p.startswith("_Data/Script/") and p.endswith(".dat")]
    table_paths = [
        json.loads(p.read_text(encoding="utf-8"))["source"]
        for p in sorted((ROOT / "script" / "tables").glob("*.json"))
    ]
    if len(script_paths) != 3104 or len(table_paths) != 40:
        print(f"unexpected counts: scripts={len(script_paths)}, tables={len(table_paths)}", file=sys.stderr)
        return 1

    # Compute exact start of relocated strings in ARM9 Block #3 from arm9_patch metadata.
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")
    arm9_doc = json.loads((ROOT / "script" / "arm9" / "rodata.json").read_text(encoding="utf-8"))
    reloc = [
        (arm9_patch.BASE + e["offset"], [int(r, 16) for r in e["refs"]], insert.encode_entry(e, en_tbl, marker=False, qa_map={}))
        for e in arm9_doc["entries"]
    ]
    _, am = arm9_patch.patch_arm9(bytes(orig_arm9), reloc)
    hooks_aligned = (am["hooks_len"] + 3) & ~3
    a9_rom_off = struct.unpack_from("<I", built_bytes, 0x20)[0]
    a9_size = struct.unpack_from("<I", built_bytes, 0x2C)[0]
    b3_str_lo = a9_rom_off + arm9_patch.ORIG_AL_TABLE_OFF + hooks_aligned
    b3_str_hi = a9_rom_off + a9_size - 36  # excludes 3-entry autoload table

    scan_ranges = [fat_range(fmap[p]) for p in script_paths + table_paths] + [(b3_str_lo, b3_str_hi)]

    known_lines = []
    gal_hits = 0
    asr_hits = 0
    default_hits = 0
    unexplained = []
    for lo, hi in scan_ranges:
        for s, e in jp_left.scan(built_bytes, jp_left.sjis_char, lo, hi, 2):
            lbl = enclosing_field(s, e)
            if lbl is None:
                unexplained.append((s, e, built_bytes[s:e].decode("shift_jis", "replace")))
                continue
            if lbl.startswith("SetGalleryData"):
                gal_hits += 1
            else:
                asr_hits += 1
            known_lines.append(f"0x{s:08X} # {lbl}\n")
        for s, e in jp_left.scan(built_bytes, jp_left.sjis_char, lo, hi, 4):
            if jp_left.text_like(built_bytes[s:e].decode("shift_jis", "replace")):
                if enclosing_field(s, e) is None:
                    unexplained.append((s, e, built_bytes[s:e].decode("shift_jis", "replace")))
                    continue
                default_hits += 1

    if unexplained:
        for s, e, txt in unexplained[:20]:
            print(f"UNEXPLAINED JP at ROM {s:#08x}..{e:#08x}: {txt!r}", file=sys.stderr)
        print(f"jp_left FAILED: {len(unexplained)} unexplained runs", file=sys.stderr)
        return 1

    jp_left_py = Path(SCRIPTS) / "jp_left.py"
    with tempfile.TemporaryDirectory() as tmp:
        ranges_file = Path(tmp) / "ranges.txt"
        known_file = Path(tmp) / "known.txt"
        ranges_file.write_text(
            "".join(f"{lo:X}-{hi - 1:X}\n" for lo, hi in scan_ranges if hi > lo),
            encoding="utf-8", newline="\n",
        )
        known_file.write_text("".join(known_lines), encoding="utf-8", newline="\n")
        for extra in ([], ["--kanji-runs", "--min", "2"]):
            cmd = [
                sys.executable, "-X", "utf8", str(jp_left_py), str(built_path),
                "--sjis", "--ranges", str(ranges_file), "--known", str(known_file), *extra,
            ]
            r = subprocess.run(cmd, cwd=ROOT)
            if r.returncode != 0:
                print(f"jp_left.py CLI failed ({extra}): exit {r.returncode}", file=sys.stderr)
                return r.returncode

    print(
        f"jp_left OK: 0 unexplained runs across {len(script_paths)} scripts, {len(table_paths)} tables, "
        f"and {len(arm9_doc['entries'])} ARM9 strings "
        f"(known: {gal_hits} SetGalleryData + {asr_hits} WordData ASR; default text-like hits: {default_hits})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
