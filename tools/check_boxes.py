"""check_boxes.py: Phase 5 Width Gate — export text.tsv, run $SKILL/scripts/boxes.py, and enforce pixel/line/byte budgets.

Usage:
    python -X utf8 tools/check_boxes.py
Exits 0 only when:
  1. Every translatable text entry maps to a measured visual box group in docs/boxes.tsv.
  2. $SKILL/scripts/boxes.py exits 0 (every group has a row + proof shot file).
  3. Every translated `en` entry fits its group's measured pixel width (fonts/en_vwf_widths.tsv),
     max_lines, and max_bytes limits.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
from tbl import Table  # noqa: E402

SCRIPT_DIR = ROOT / "script"
BOXES_TSV = ROOT / "docs" / "boxes.tsv"
WIDTHS_TSV = ROOT / "fonts" / "en_vwf_widths.tsv"
OUT_TEXT_TSV = ROOT / "work" / "qa" / "boxes" / "text.tsv"

# ARM9 .rodata address -> visual box group
ARM9_GROUPS = {
    # Yes/No pills
    "a:0215F078": "arm9_yesno", "a:0215F080": "arm9_yesno",
    "a:0216EEA4": "arm9_yesno", "a:0216EEAC": "arm9_yesno",
    "a:02177624": "arm9_yesno", "a:0217762C": "arm9_yesno",
    "a:02177634": "arm9_yesno", "a:0217763C": "arm9_yesno",
    "a:0217AB40": "arm9_yesno", "a:0217AB48": "arm9_yesno",
    # Save slot columns
    "a:0215F950": "arm9_save_slot_ch", "a:0215F958": "arm9_save_slot_ch",
    "a:0215F960": "arm9_save_slot_day", "a:0215F96C": "arm9_save_slot_day",
    "a:0215F974": "arm9_save_slot_time", "a:0215F97C": "arm9_save_slot_time",
    "a:0215F984": "arm9_save_slot_time",
    "a:0215F924": "arm9_save_slot_full", "a:0215F93C": "arm9_save_slot_full",
    # Unlock banners & popup
    "a:0215FBC0": "arm9_unlock_banner", "a:0215FBE4": "arm9_unlock_banner",
    "a:0215FC10": "arm9_unlock_banner", "a:0215FC38": "arm9_unlock_banner",
    "a:0215FC54": "arm9_unlock_banner", "a:0215FC74": "arm9_unlock_banner",
    "a:0215FC98": "arm9_unlock_banner", "a:02162854": "arm9_unlock_banner",
    # Extra / Gallery / FreeBattle / Sweet bubbles
    "a:0216676C": "arm9_extra_bubble", "a:02166788": "arm9_extra_bubble",
    "a:02166798": "arm9_extra_bubble",
    "a:0216BFD0": "arm9_gallery_bubble",
    "a:02167E4C": "arm9_fb_bubble", "a:0217A0BC": "arm9_fb_bubble",
    "a:02167E40": "arm9_confirm_bubble", "a:02167E68": "arm9_confirm_bubble",
    "a:02167E70": "arm9_confirm_bubble", "a:02167E78": "arm9_confirm_bubble",
    "a:02167E8C": "arm9_confirm_bubble", "a:0217A0D4": "arm9_confirm_bubble",
    "a:0217A0DC": "arm9_confirm_bubble",
    # Book mode pill & choice header
    "a:02178DC0": "arm9_book_mode",
    "a:02163DAC": "arm9_choice_hdr",
    # FreeSweet reset heroine names
    "a:0217A8D4": "arm9_sweet_heroine", "a:0217A8DC": "arm9_sweet_heroine",
    "a:0217A8E8": "arm9_sweet_heroine", "a:0217A8F4": "arm9_sweet_heroine",
    "a:0217A900": "arm9_sweet_heroine", "a:0217A90C": "arm9_sweet_heroine",
    "a:0217A918": "arm9_sweet_heroine", "a:0217A924": "arm9_sweet_heroine",
    "a:0217A930": "arm9_sweet_heroine", "a:0217A93C": "arm9_sweet_heroine",
    # Symbols: digits 0-9 (2 tables), animated dots, clear star
    "a:0215F6B8": "arm9_symbol", "a:0215F768": "arm9_symbol",
    "a:0215FEBC": "arm9_symbol", "a:0217AB50": "arm9_symbol",
    "a:0215F94C": "arm9_symbol",
    "a:0215F8FC": "arm9_symbol", "a:0215F900": "arm9_symbol",
    "a:0215F904": "arm9_symbol", "a:0215F908": "arm9_symbol",
    "a:0215F90C": "arm9_symbol", "a:0215F910": "arm9_symbol",
    "a:0215F914": "arm9_symbol", "a:0215F918": "arm9_symbol",
    "a:0215F91C": "arm9_symbol", "a:0215F920": "arm9_symbol",
    "a:02162B7C": "arm9_symbol", "a:02162B80": "arm9_symbol",
    "a:02162B84": "arm9_symbol", "a:02162B88": "arm9_symbol",
    "a:02162B8C": "arm9_symbol", "a:02162B90": "arm9_symbol",
    "a:02162B94": "arm9_symbol", "a:02162B98": "arm9_symbol",
    "a:02162B9C": "arm9_symbol", "a:02162BA0": "arm9_symbol",
    # Dialog bars (Save/Load/Backup/Reset/Gallery/Exit prompts & errors)
    "a:0215F438": "arm9_dialog_bar", "a:0215F480": "arm9_dialog_bar",
    "a:0215F5EC": "arm9_dialog_bar", "a:0215F688": "arm9_dialog_bar",
    "a:0215F6A8": "arm9_dialog_bar", "a:0215F6BC": "arm9_dialog_bar",
    "a:0215F738": "arm9_dialog_bar", "a:0215F758": "arm9_dialog_bar",
    "a:0215F76C": "arm9_dialog_bar", "a:0215FCB8": "arm9_dialog_bar",
    "a:0215FD00": "arm9_dialog_bar", "a:0215FE50": "arm9_dialog_bar",
    "a:0215FE98": "arm9_dialog_bar", "a:02160914": "arm9_dialog_bar",
    "a:0216AC68": "arm9_dialog_bar", "a:0216BFB4": "arm9_dialog_bar",
    "a:02177614": "arm9_dialog_bar", "a:02177644": "arm9_dialog_bar",
    "a:0217AAE0": "arm9_dialog_bar", "a:0217AAF0": "arm9_dialog_bar",
    "a:0217AB18": "arm9_dialog_bar", "a:0217AB54": "arm9_dialog_bar",
}

TAG_RE = re.compile(r"\{(?:c_def|c_p[136]|spd:[0-9A-Fa-f]{2}|xoff:[0-9A-Fa-f]{2}|end|cr)\}")
ICON_RE = re.compile(r"\{icon[012]\}")
VAR_RE = re.compile(r"\{var:[0-9A-Fa-f]{4}\}")


def classify_group(entry: dict) -> str | None:
    """Return the visual box group for entry, or None if non-displayed data."""
    box = entry["box"]
    if entry.get("status") == "data":
        return None
    if box == "gallery_title":
        # Verified non-displayed developer CG comments in CProcGallery (0x020BB090, 0x28B buffer).
        return None
    if box == "arm9_rodata":
        eid = entry["id"]
        if eid not in ARM9_GROUPS:
            raise KeyError(f"unclassified ARM9 rodata entry {eid} ({entry['jp']!r})")
        return ARM9_GROUPS[eid]
    return box


def render_for_boxes(text: str, box: str) -> str:
    """Strip control codes and convert line breaks to literal \\n for boxes.py."""
    if box == "item_caption":
        # In ItemCaption, {br} (1B 01) and {c_def} (1B 02) are color switches, {nl} is newline.
        s = text.replace("{br}", "").replace("{c_def}", "")
        s = s.replace("{nl}", "\\n")
    else:
        s = text.replace("{br}", "\\n").replace("{nl}", "\\n")
    s = TAG_RE.sub("", s)
    # Inline icons are 12px wide (2 cells); dynamic vars are 2-digit numbers ("99")
    s = ICON_RE.sub("@@", s)
    s = VAR_RE.sub("99", s)
    return s.replace("\t", " ").replace("\r", "").replace("\n", "\\n")


def load_widths() -> dict[str, int]:
    px = {}
    for line in WIDTHS_TSV.read_text(encoding="utf-8").splitlines():
        c, _, w = line.partition("\t")
        if w.strip():
            px[c] = int(w)
    return px


def load_box_rules() -> dict[str, dict]:
    rules = {}
    for line in BOXES_TSV.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        assert len(cols) >= 5, f"short row in docs/boxes.tsv: {line!r}"
        grp, wrap, line_max, shot, note = cols[:5]
        r = {"wrap": wrap, "px_max": int(line_max), "shot": shot, "max_lines": 1, "max_bytes": 255, "line_bytes": 0}
        for m in re.finditer(r"(max_lines|max_bytes|line_bytes)=(\d+)", note):
            r[m.group(1)] = int(m.group(2))
        rules[grp] = r
    return rules


def line_pixel_width(line: str, widths: dict[str, int], group=None) -> int:
    # Slot day receives two digit strings (tens, units), chapter just one.
    # Measure the expanded label. Encoded byte limits still use the format.
    if group in ("arm9_save_slot_ch", "arm9_save_slot_day"):
        line = line.replace("%s", "9")
    total = 0
    # Handle {icon0/1/2} (12px), {xoff:xx} ((signed(n-11))*6), {var:xxxx} (12px), skip color/spd
    pos = 0
    while pos < len(line):
        if line[pos] == "{":
            end = line.find("}", pos)
            if end != -1:
                tok = line[pos:end + 1]
                if tok in ("{icon0}", "{icon1}", "{icon2}"):
                    total += 12
                elif tok.startswith("{var:"):
                    total += 12
                elif tok.startswith("{xoff:") and len(tok) == 9:
                    n = int(tok[6:8], 16)
                    if n >= 128:
                        n -= 256
                    total += (n - 11) * 6
                pos = end + 1
                continue
        ch = line[pos]
        total += widths.get(ch, 12)
        pos += 1
    return total


def main() -> int:
    rules = load_box_rules()
    widths = load_widths()
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")

    OUT_TEXT_TSV.parent.mkdir(parents=True, exist_ok=True)
    exported = 0
    skipped = 0
    en_errors = []

    with open(OUT_TEXT_TSV, "w", encoding="utf-8", newline="\n") as out:
        for jpath in sorted(SCRIPT_DIR.rglob("*.json")):
            doc = json.loads(jpath.read_text(encoding="utf-8"))
            for e in doc["entries"]:
                grp = classify_group(e)
                if grp is None:
                    skipped += 1
                    continue
                jp_clean = render_for_boxes(e["jp"], e["box"])
                en_raw = e.get("en", "")
                en_clean = render_for_boxes(en_raw, e["box"]) if en_raw else ""
                out.write(f"{e['id']}\t{grp}\t{jp_clean}\t{en_clean}\n")
                exported += 1

                if en_raw and grp in rules:
                    rule = rules[grp]
                    if grp == "sweet_ecg":
                        import sweet_ecg
                        try:
                            sweet_ecg.encode(en_raw)
                        except ValueError as exc:
                            en_errors.append(f"{e['id']}: {exc}")
                        continue
                    raw_b = en_tbl.encode(en_raw)
                    if len(raw_b) > rule["max_bytes"]:
                        en_errors.append(f"{e['id']} ({grp}): {len(raw_b)}B > max_bytes {rule['max_bytes']}")
                    sep = "{nl}" if e["box"] == "item_caption" else ("{br}" if "{br}" in en_raw else "{nl}")
                    lines = en_raw.split(sep)
                    if len(lines) > rule["max_lines"]:
                        en_errors.append(f"{e['id']} ({grp}): {len(lines)} lines > max_lines {rule['max_lines']}")
                    for li, ln in enumerate(lines, 1):
                        w = line_pixel_width(ln, widths, grp)
                        if w > rule["px_max"]:
                            en_errors.append(f"{e['id']} ({grp}) L{li}: {w}px > {rule['px_max']}px")
                        if rule["line_bytes"] and len(en_tbl.encode(ln)) > rule["line_bytes"]:
                            en_errors.append(f"{e['id']} ({grp}) L{li}: {len(en_tbl.encode(ln))}B > line_bytes {rule['line_bytes']}")

    boxes_py = os.path.join(SCRIPTS, "boxes.py")
    r = subprocess.run(
        [sys.executable, "-X", "utf8", boxes_py, str(OUT_TEXT_TSV), str(BOXES_TSV), "--root", str(ROOT)],
        cwd=ROOT,
    )
    print(f"check_boxes: exported={exported}, excluded_non_visual={skipped}, groups={len(rules)}, en_errors={len(en_errors)}")
    for err in en_errors[:20]:
        print("ERROR:", err)
    return 1 if (r.returncode != 0 or en_errors) else 0


if __name__ == "__main__":
    sys.exit(main())
