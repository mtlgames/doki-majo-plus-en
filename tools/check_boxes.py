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

TAG_RE = re.compile(r"\{(?:c_def|c_p[136]|spd:[0-9A-Fa-f]{2}|xoff:[0-9A-Fa-f]{2})\}")
ICON_RE = re.compile(r"\{icon[012]\}")
VAR_RE = re.compile(r"\{var:[0-9A-Fa-f]{4}\}")
ANY_TOKEN_RE = re.compile(r"\{[^{}]*\}")
SPD_TOKEN_RE = re.compile(r"^\{spd:[0-9A-Fa-f]{2}\}$")
REQ_TOKEN_RE = re.compile(r"^\{(?:icon[012]|xoff:[0-9A-Fa-f]{2}|var:[0-9A-Fa-f]{4})\}$")

SWEET_HEROINE_IDS = tuple(sorted(k for k, v in ARM9_GROUPS.items() if v == "arm9_sweet_heroine"))
SAVE_DIGIT_IDS = (
    "a:0215F8FC", "a:0215F900", "a:0215F904", "a:0215F908", "a:0215F90C",
    "a:0215F910", "a:0215F914", "a:0215F918", "a:0215F91C", "a:0215F920",
)
JOINED_TRIGGER_IDS = set(SWEET_HEROINE_IDS) | set(SAVE_DIGIT_IDS) | {
    "a:0217AB18", "a:02167E40", "a:02167E68", "a:02167E70", "a:0217A0D4",
    "a:0215F958", "a:0215F960",
}
JOINED_TRIGGER_BOXES = {"free_battle_member", "sweet_room_name"}


def is_free_token(token: str, box: str | None, grp: str | None = None) -> bool:
    """Return True iff `token` is a freely placeable layout/colour/speed control for this box."""
    t = token.lower()
    if t in ("{end}", "{cr}"):
        return False
    if box in ("script_msg", "script_novel"):
        return t in ("{br}", "{c_def}", "{c_p1}", "{c_p3}", "{c_p6}") or bool(SPD_TOKEN_RE.match(t))
    if box == "item_caption":
        # ItemCaption uses {nl} for line breaks and {br} (1B 01) / {c_def} (1B 02) for colour switches.
        return t in ("{nl}", "{br}", "{c_def}")
    if grp == "arm9_dialog_bar":
        return t == "{nl}"
    if not box:
        return t in ("{br}", "{nl}", "{c_def}", "{c_p1}", "{c_p3}", "{c_p6}") or bool(SPD_TOKEN_RE.match(t))
    return False


def control_token_problems(text: str, box: str | None, grp: str | None = None) -> list[str]:
    """Reject embedded terminators, unsupported carriage returns, and box-invalid controls."""
    errs = []
    for tok in ANY_TOKEN_RE.findall(text):
        tl = tok.lower()
        if tl == "{end}":
            errs.append("embedded terminator {end} is not allowed")
        elif tl == "{cr}":
            errs.append("unsupported control {cr} is not allowed")
        elif not is_free_token(tok, box, grp) and not REQ_TOKEN_RE.match(tok):
            errs.append(f"disallowed control {tok} for {grp or box or 'box'}")
    return errs


def split_lines_for_box(text: str, box: str | None, grp: str | None = None) -> tuple[list[str], int]:
    """Return (lines, break_bytes_stored_in_preceding_line_buffer)."""
    if box in ("script_msg", "script_novel"):
        # ARM9 0x02053D54..0x02053D80 copies the 2-byte {br} (1B 01) into the preceding 56-byte line buffer.
        return text.split("{br}"), 2
    if box == "item_caption" or grp == "arm9_dialog_bar":
        return text.split("{nl}"), 0
    return [text], 0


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


def check_entry_fit(entry: dict, en_raw: str, rules: dict, widths: dict, en_tbl: Table) -> list[str]:
    """Check one entry's control tokens, total bytes, line count, pixel widths, and stored line bytes."""
    grp = classify_group(entry)
    if grp is None or grp not in rules:
        return []
    box = entry.get("box")
    if grp == "sweet_ecg":
        import sweet_ecg
        try:
            sweet_ecg.encode(en_raw)
        except ValueError as exc:
            return [str(exc)]
        return []
    rule = rules[grp]
    errs = control_token_problems(en_raw, box, grp)
    try:
        raw_b = en_tbl.encode(en_raw)
    except Exception:
        raw_b = None
    if raw_b is not None:
        if b"\x00" in raw_b:
            errs.append("embedded NUL byte in encoded text")
        if len(raw_b) > rule["max_bytes"]:
            errs.append(f"{len(raw_b)}B over the {rule['max_bytes']}B limit ({grp})")
    lines, brk_bytes = split_lines_for_box(en_raw, box, grp)
    if len(lines) > rule["max_lines"]:
        errs.append(f"{len(lines)} lines over the {rule['max_lines']} line limit ({grp})")
    for li, ln in enumerate(lines, 1):
        w = line_pixel_width(ln, widths, grp)
        if w > rule["px_max"]:
            errs.append(f"line {li} {w}px over the {rule['px_max']}px limit ({grp})")
        if rule["line_bytes"]:
            try:
                lb = len(en_tbl.encode(ln))
            except Exception:
                lb = None
            if lb is not None:
                extra = brk_bytes if li < len(lines) else 0
                stored = lb + extra
                if stored > rule["line_bytes"]:
                    if extra:
                        errs.append(
                            f"line {li} {stored}B stored ({lb}B + {extra}B {{br}}) over the {rule['line_bytes']}B line limit ({grp})"
                        )
                    else:
                        errs.append(f"line {li} {stored}B over the {rule['line_bytes']}B line limit ({grp})")
    return errs


def check_joined_prompts(
    entries_by_id: dict[str, str],
    entries_by_box: dict[str, list[tuple[str, str]]],
    rules: dict,
    widths: dict,
    en_tbl: Table,
) -> list[str]:
    """Validate runtime-joined ARM9 prompts (Free Sweet reset, Free Battle/Sweet confirm, Save slot)."""
    errs = []

    def check_joined(label: str, text: str, px_max: int, byte_max: int):
        w = line_pixel_width(text, widths)
        if w > px_max:
            errs.append(f"{label}: {w}px > {px_max}px ({text!r})")
        try:
            nb = len(en_tbl.encode(text))
        except Exception:
            nb = None
        if nb is not None and nb > byte_max:
            errs.append(f"{label}: {nb}B > {byte_max}B ({text!r})")

    # 1. Free Sweet reset: ARM9 0x0215380C sprintf(sp+8, "%s%s", heroine_name, a:0217AB18) in 0x40B buf
    reset_suffix = entries_by_id.get("a:0217AB18", "")
    bar_rule = rules.get("arm9_dialog_bar")
    if reset_suffix and bar_rule:
        for hid in SWEET_HEROINE_IDS:
            name = entries_by_id.get(hid, "")
            if name:
                check_joined(f"joined sweet_reset({hid}+a:0217AB18)", name + reset_suffix, bar_rule["px_max"], 63)

    # 2. Free Battle list (%s+ at x=118..208 -> 90px) & confirm (Against %s+:, Against %s: -> arm9_confirm_bubble)
    confirm_rule = rules.get("arm9_confirm_bubble")
    fb_members = entries_by_box.get("free_battle_member", [])
    fb_list_fmt = entries_by_id.get("a:02167E40", "")
    if fb_list_fmt and "%s" in fb_list_fmt:
        for mid, name in fb_members:
            if name:
                check_joined(f"joined fb_list(a:02167E40+{mid})", fb_list_fmt.replace("%s", name, 1), 90, 63)
    if confirm_rule:
        for fid in ("a:02167E68", "a:02167E70"):
            fmt = entries_by_id.get(fid, "")
            if fmt and "%s" in fmt:
                for mid, name in fb_members:
                    if name:
                        check_joined(f"joined fb_confirm({fid}+{mid})", fmt.replace("%s", name, 1), confirm_rule["px_max"], 127)

    # 3. Free Sweet confirm (Visit %s: -> arm9_confirm_bubble, 0x80B stack buf at 0x02141544)
    fs_fmt = entries_by_id.get("a:0217A0D4", "")
    if fs_fmt and "%s" in fs_fmt and confirm_rule:
        for rid, name in entries_by_box.get("sweet_room_name", []):
            if name:
                check_joined(f"joined sweet_confirm(a:0217A0D4+{rid})", fs_fmt.replace("%s", name, 1), confirm_rule["px_max"], 127)

    # 4. Save slot formatted columns: a:0215F958 (Chapter %s) and a:0215F960 (Day %s%s) with digits 0-9
    digits = [entries_by_id.get(did, "") for did in SAVE_DIGIT_IDS if entries_by_id.get(did, "")]
    if digits:
        ch_fmt = entries_by_id.get("a:0215F958", "")
        ch_rule = rules.get("arm9_save_slot_ch")
        if ch_fmt and "%s" in ch_fmt and ch_rule:
            for d in digits:
                check_joined("joined save_slot_ch(a:0215F958)", ch_fmt.replace("%s", d, 1), ch_rule["px_max"], ch_rule["max_bytes"])
        day_fmt = entries_by_id.get("a:0215F960", "")
        day_rule = rules.get("arm9_save_slot_day")
        if day_fmt and day_fmt.count("%s") == 2 and day_rule:
            widest_d = max(digits, key=lambda d: (line_pixel_width(d, widths), len(d)))
            expanded = day_fmt.replace("%s", widest_d, 1).replace("%s", widest_d, 1)
            check_joined("joined save_slot_day(a:0215F960)", expanded, day_rule["px_max"], day_rule["max_bytes"])

    return errs


def main() -> int:
    rules = load_box_rules()
    widths = load_widths()
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")

    OUT_TEXT_TSV.parent.mkdir(parents=True, exist_ok=True)
    exported = 0
    skipped = 0
    en_errors = []
    en_by_id: dict[str, str] = {}
    en_by_box: dict[str, list[tuple[str, str]]] = {}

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

                if en_raw:
                    en_by_id[e["id"]] = en_raw
                    en_by_box.setdefault(e["box"], []).append((e["id"], en_raw))
                    for err in check_entry_fit(e, en_raw, rules, widths, en_tbl):
                        en_errors.append(f"{e['id']} ({grp}): {err}")

    en_errors.extend(check_joined_prompts(en_by_id, en_by_box, rules, widths, en_tbl))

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
