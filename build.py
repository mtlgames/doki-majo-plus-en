"""build.py: build build/dokimajo_en.nds from rom/ (checks the dump against rom.sha1 first).

Modes:
  python -X utf8 build.py                      normal English build (font + ARM9 hooks + translated entries)
  python -X utf8 build.py --marker             marker build (every untranslated line replaced by [id] marker)
  python -X utf8 build.py --qa ID=TEXT ...     override specific entry IDs (repeatable)
  python -X utf8 build.py --identity           byte-identical unpack/repack with no edits
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import check_boxes  # noqa: E402
import check_rom  # noqa: E402
import insert  # noqa: E402
import json  # noqa: E402
import ndsrom  # noqa: E402
import ndspy.rom  # noqa: E402

ORIG = ROOT / "rom" / "Doki Majo Plus (Japan).nds"
OUT = ROOT / "build" / "dokimajo_en.nds"


def write_build_metadata(out_dir: Path) -> None:
    """Emit build/strings.tsv (id<TAB>hex_id for textcover.py) and build/text.tsv (for qa_gate.py --export)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    strings_lines = ["# id\thex_id\n"]
    text_lines = ["id\tgroup\tjp\ten\n"]
    idx = 0
    for jpath in sorted((ROOT / "script").rglob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        for e in doc["entries"]:
            grp = check_boxes.classify_group(e)
            if grp is None:
                continue
            idx += 1
            eid = e["id"]
            strings_lines.append(f"{eid}\t{idx:06X}\n")
            jp = e.get("jp", "").replace("\t", " ").replace("\r", "").replace("\n", "\\n")
            en = e.get("en", "").replace("\t", " ").replace("\r", "").replace("\n", "\\n")
            text_lines.append(f"{eid}\t{grp}\t{jp}\t{en}\n")
    (out_dir / "strings.tsv").write_text("".join(strings_lines), encoding="utf-8", newline="\n")
    (out_dir / "text.tsv").write_text("".join(text_lines), encoding="utf-8", newline="\n")


def parse_qa(items: list[str]) -> dict[str, str]:
    qa = {}
    for item in items:
        if "=" not in item:
            raise SystemExit(f"--qa expects ID=TEXT, got {item!r}")
        eid, text = item.split("=", 1)
        qa[eid] = text
    return qa


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="unpack + repack with no edits (byte-identical)")
    ap.add_argument("--marker", action="store_true", help="replace untranslated entries with [id] markers")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT", help="override an entry ID")
    ap.add_argument("--out", default=str(OUT), help="output ROM path (default: build/dokimajo_en.nds)")
    args = ap.parse_args(argv)

    check_rom.check()
    orig = ORIG.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    if not args.identity:
        qa_map = parse_qa(args.qa)
        stats = insert.patch_rom(rom, marker=args.marker, qa_map=qa_map)
        am = stats["arm9_meta"]
        print(
            f"patched: tables={stats['tables_written']} ({stats['table_entries']} entries), "
            f"scripts={stats['scripts_written']} ({stats['script_entries']} entries), "
            f"arm9={stats['arm9_relocated']} relocated (block3={am['block3_len']:#x}B @ {am['block3_ram']:#x}, "
            f"arena_lo={am['new_arena_lo']:#x}), gfx={stats['gfx_written']} image(s)"
        )
    data = ndsrom.save(rom, orig)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    if not args.identity and not args.marker and not args.qa:
        write_build_metadata(out_path.parent)
    rel = out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path
    print(f"wrote {rel} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
