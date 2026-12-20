"""Run the in-game String Viewer (tools/debug/viewer.lua) on a block of strings and build a zoomed text-box sheet.

Examples:
    python -X utf8 tools/debug/view_strings.py --demo --rom "rom/Doki Majo Plus (Japan).nds" --out work/qa/viewer_demo
    python -X utf8 tools/debug/view_strings.py --tsv work/qa/block1.tsv --rom build/dokimajo_en.nds --out work/qa/view_b1
    python -X utf8 tools/debug/view_strings.py --ids s:ScriptCharaData/Chapter01/00/01_2_400:03DF --rom build/dokimajo_en.nds --out work/qa/view_en
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def make_demo_tsv(out_tsv: Path) -> None:
    """Create a small 6-string sample covering JP, multiline 1B 01, color 1B 03/02, inline icon 1B 15, custom name, and ASCII."""
    rows = [
        # (id, speaker_id, raw_bytes, custom_name_bytes)
        ("0001_jp_basic", 0, "テストメッセージ１！\x1b\x01ゲーム内の会話ボックスで表示しています。".encode("cp932"), b""),
        ("0002_color_icon", 1, "\x1b\x03赤い文字\x1b\x02とアイコン\x1b\x15テスト！\x1b\x01２行目の確認です。".encode("cp932"), b""),
        ("0003_no_spk", -1, "話者なし（ナレーション）のテスト。\x1b\x01３行目まで\x1b\x01問題なく入りますか？".encode("cp932"), b""),
        ("0004_custom_name", 0, "カスタム話者名の表示テストです。".encode("cp932"), "？？？".encode("cp932")),
        ("0005_wide_jp", 2, "一二三四五六七八九十一二三四五六七八\x1b\x01二行目もいっぱいに表示するテストです".encode("cp932"), b""),
        ("0006_spk_maria", 3, "６件目のメッセージ。\x1b\x01ビューアーの連続送りが正常に完了！".encode("cp932"), b""),
    ]
    out_tsv.parent.mkdir(parents=True, exist_ok=True)
    with open(out_tsv, "w", encoding="utf-8", newline="\n") as f:
        f.write("# id\tspeaker_id\thex_bytes\tcustom_name_hex\n")
        for sid, spk, raw, cname in rows:
            f.write(f"{sid}\t{spk}\t{raw.hex()}\t{cname.hex()}\n")


def make_dialogue_tsv(out_tsv, rom_path, ids):
    """Read English dialogue from the build by span order. Offsets in IDs belong to the Japanese ROM."""
    import ndspy.rom
    import scriptfmt
    from tbl import Table

    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    table = Table.load(ROOT / "tbl/en.tbl")
    rows = {}
    wanted = set(ids)
    for relative in sorted({key.rsplit(":", 1)[0].removeprefix("s:") for key in ids}):
        source = "_Data/Script/" + relative + ".dat"
        data = rom.getFileByName(source)
        path = ROOT / "script/script" / (relative + ".json")
        entries = json.loads(path.read_text(encoding="utf8"))["entries"]
        names = {}
        for entry, span in zip(entries, scriptfmt.parse_file(source, data), strict=True):
            start = span["offset"]
            raw = data[start:start + span["length"]]
            cmd = span.get("sub_id"), span.get("cmd")
            if span["kind"] == "custom_name":
                names[cmd] = raw.hex()
            key = entry["id"]
            if key not in wanted:
                continue
            if span["kind"] not in ("msg", "msg_ex") or not entry.get("en"):
                raise ValueError(f"{key} is not translated dialogue")
            if raw != table.encode(entry["en"]):
                raise ValueError(f"{key} differs from the build, rebuild before QA")
            speaker = span.get("speaker_id", 255)
            name = names[cmd] if span.get("has_custom_name") else ""
            rows[key] = f"{key}\t{speaker if speaker < 103 else -1}\t{raw.hex()}\t{name}\n"
    if wanted - rows.keys():
        raise ValueError(f"missing dialogue: {sorted(wanted - rows.keys())}")
    out_tsv.write_text("".join(rows[key] for key in ids), encoding="utf8", newline="\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "rom" / "Doki Majo Plus (Japan).nds"))
    ap.add_argument("--out", required=True)
    inputs = ap.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--tsv", help="input TSV (id<TAB>speaker_id<TAB>hex_bytes[<TAB>custom_name_hex])")
    inputs.add_argument("--demo", action="store_true", help="generate and view a 6-string demo block")
    inputs.add_argument("--ids", nargs="+", help="translated dialogue IDs to verify and display from --rom")
    ap.add_argument("--frames", type=int, default=6000, help="frame cap (viewer stops early via L.stop())")
    ap.add_argument("--crop", default="0,284,256,100", help="dialogue box crop x,y,w,h for sheet.py (default bottom textbox)")
    ap.add_argument("--zoom", type=int, default=2, help="sheet.py zoom factor")
    a = ap.parse_args(argv)

    out_dir = Path(a.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if a.demo:
        tsv_path = out_dir / "demo_strings.tsv"
        make_demo_tsv(tsv_path)
    elif a.tsv:
        tsv_path = Path(a.tsv).resolve()
    else:
        tsv_path = out_dir / "dialogue.tsv"
        make_dialogue_tsv(tsv_path, a.rom, a.ids)

    # Convert to forward slashes for Lua string literal
    lua_tsv = str(tsv_path).replace("\\", "/")
    emu_py = str(Path(SKILL) / "scripts" / "emu.py")
    sheet_py = str(Path(SKILL) / "scripts" / "sheet.py")

    cmd = [
        sys.executable, "-X", "utf8", emu_py, a.rom,
        "--out", str(out_dir),
        "--debugger",
        "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
        "--script", str(ROOT / "tools" / "debug" / "viewer.lua"),
        "--var", "SCENE='adv_talk'",
        "--var", f"VIEW_FILE='{lua_tsv}'",
        "--frames", str(a.frames),
        "--smoke",
    ]
    print("+", " ".join(cmd), flush=True)
    rc = subprocess.call(cmd, cwd=ROOT)
    if rc != 0:
        return rc

    shots = sorted(glob.glob(str(out_dir / "s*.png")))
    if not shots:
        print("ERROR: viewer produced 0 string screenshots", file=sys.stderr)
        return 1

    # Check log.txt has TEXT lines for all entries
    log_text = (out_dir / "log.txt").read_text(encoding="utf-8", errors="replace")
    text_lines = [ln for ln in log_text.splitlines() if ln.startswith("TEXT ")]
    print(f"Viewer captured {len(shots)} shots, {len(text_lines)} TEXT log entries")
    if a.ids and (len(shots) != len(a.ids) or text_lines != [f"TEXT {key}" for key in a.ids]):
        sys.exit("viewer did not capture exactly the requested dialogue IDs, use a fresh output folder")

    scmd = [
        sys.executable, "-X", "utf8", sheet_py, *shots,
        "--out", str(out_dir / "viewer_sheet.png"),
        "--crop", a.crop, "--zoom", str(a.zoom), "--cols", "2", "--div", "1",
    ]
    rc = subprocess.call(scmd, cwd=ROOT)
    return rc


if __name__ == "__main__":
    sys.exit(main())
