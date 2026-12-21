"""insert.py: Repack scripts, tables, font.NFTR, and arm9.bin for Doki Majo Plus.

Supports:
  - Normal English build (inserts `en` where non-empty, keeps `jp` where empty)
  - Marker build (`--marker`: replaces every translatable string with `[id] ...` marker text)
  - Single-line QA overrides (`--qa ID=TEXT` for glyph torture / width ruler measurements)
  - Identity repack test (repacking every script & table with original bytes is byte-exact)
"""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9_patch  # noqa: E402
import extract  # noqa: E402
import font_nftr  # noqa: E402
import gfx  # noqa: E402
import scriptfmt  # noqa: E402
import sweet_ecg  # noqa: E402
from tbl import Table  # noqa: E402

SCRIPT_DIR = ROOT / "script"
TBL_DIR = ROOT / "tbl"

# ARM9 .rodata special entries (digits, animated dots, star, printf formats)
ARM9_DIGITS = {
    "０": "0", "１": "1", "２": "2", "３": "3", "４": "4",
    "５": "5", "６": "6", "７": "7", "８": "8", "９": "9",
    "．": ".", "★": "*",
}
ARM9_FMT_MARKERS = {
    "第%s話": "Ch.%s",
    "%s%s日目": "Day %s%s",
    "%s＋": "%s+",
    "%s＋ と": "%s+ &",
    "%s と": "%s &",
    "%s に": "To %s",
}

FILLER = "The quick brown fox jumps over the lazy dog. 0123456789 ABCDEFGHIJKLMNOPQRSTUVWXYZ "


def short_id(eid: str) -> str:
    """Compact human-readable marker tag for an entry ID."""
    if eid.startswith("a:"):
        return eid[2:][-4:]
    if eid.startswith("t:"):
        parts = eid.split(":")
        stem = parts[1][:6]
        return f"{stem}:{parts[2]}"
    # s:ScriptCharaData/Chapter01/00/00_0_000:0036 -> 00_0_000:0036
    body = eid[2:]
    path_part, _, off = body.rpartition(":")
    base = path_part.rsplit("/", 1)[-1]
    return f"{base}:{off}"


def make_marker_text(entry: dict) -> str:
    """Generate a safe ASCII marker string for an entry that shows its ID and fills its box."""
    jp = entry["jp"]
    box = entry["box"]
    eid = entry["id"]

    if box == "arm9_rodata":
        if jp in ARM9_DIGITS:
            return ARM9_DIGITS[jp]
        if jp in ARM9_FMT_MARKERS:
            return ARM9_FMT_MARKERS[jp]
        tag = f"[{short_id(eid)}] "
        lines = jp.split("{nl}")
        # Keep within safe buffer limits (<= 48 bytes for 0x40 popup/reset stack buffers)
        max_total = 44 if len(lines) == 1 else 84
        if len(lines) == 1:
            if len(jp) <= 6:  # short button / label like はい/いいえ/午前/終了
                return f"[{short_id(eid)}]"
            return (tag + FILLER)[:max_total].rstrip()
        per = max(16, (max_total - len(lines) + 1) // len(lines))
        out = [(tag + FILLER)[:per].rstrip()]
        for i in range(1, len(lines)):
            out.append(f"L{i+1} " + FILLER[:max(0, per - 3)].rstrip())
        return "{nl}".join(out)

    tag = f"[{short_id(eid)}] "
    if box in ("speaker_name", "script_name"):
        # Backlog speaker buffer is 0x20 bytes (max 31 bytes + NUL)!
        return (tag + "SpeakerName")[:24].rstrip()
    if box == "script_choice":
        return (tag + "Choice option text here")[:34].rstrip()
    if box == "script_novel":
        # Preserve multi-line structure up to 10 lines, well under 0x230 buffer
        nlines = max(1, min(jp.count("{br}") + 1, 8))
        out = [(tag + FILLER)[:40].rstrip()]
        for i in range(1, nlines):
            out.append(f"L{i+1} " + FILLER[:37].rstrip())
        return "{br}".join(out)
    if box == "script_msg":
        # 3-line or JP-line-count marker (each line <= 44 bytes < 0x38 line buffer)
        nlines = max(1, min(jp.count("{br}") + 1, 3))
        out = [(tag + FILLER)[:42].rstrip()]
        for i in range(1, nlines):
            out.append(f"L{i+1} " + FILLER[:39].rstrip())
        return "{br}".join(out)
    if box == "item_caption":
        # ItemCaption uses {nl} for breaks (1B 01/02 are color switches!)
        nlines = max(1, min(jp.count("{nl}") + 1, 4))
        out = [(tag + FILLER)[:36].rstrip()]
        for i in range(1, nlines):
            out.append(f"L{i+1} " + FILLER[:33].rstrip())
        return "{nl}".join(out)
    if box == "menu_caption":
        return (tag + FILLER)[:42].rstrip()
    if box in ("book_bg_name", "chara_name", "chara_pose", "chara_voice",
               "extra_title", "gallery_title", "free_battle_member",
               "sweet_room_name", "sweet_room_msg", "sweet_category", "sweet_word"):
        return (tag + FILLER)[:26].rstrip()
    return (tag + FILLER)[:32].rstrip()


def encode_entry(entry: dict, en_tbl: Table, *, marker: bool, qa_map: dict[str, str]) -> bytes | None:
    """Return replacement encoded bytes for entry, or None to keep original bytes unchanged."""
    eid = entry["id"]
    if eid in qa_map:
        return en_tbl.encode(qa_map[eid])
    if entry.get("status") in ("data", "keep_jp"):
        return None
    en = entry.get("en", "")
    if en:
        return en_tbl.encode(en)
    if marker:
        return en_tbl.encode(make_marker_text(entry))
    return None


# ---------------------------------------------------------------- script repacking

def _repack_stream(
    data: bytes, start: int, end: int, repl_by_off: dict[int, bytes], spans: list[dict], used: set[int]
) -> bytes:
    """Rebuild one regular script stream [start..end) replacing spans whose offset is in repl_by_off."""
    out = bytearray()
    cur = start
    for sp in spans:
        off = sp["offset"]
        ln = sp["length"]
        if off < start or off >= end:
            continue
        if off not in repl_by_off:
            continue
        assert off not in used, f"duplicate script span replacement @ {off:#x}"
        used.add(off)
        new_b = repl_by_off[off]
        if sp["kind"] == "novel":
            assert len(new_b) <= 0xFFFF, f"novel span @ {off:#x} exceeds u16: {len(new_b)}"
            len_off = off - 2
            out.extend(data[cur:len_off])
            out.extend(struct.pack("<H", len(new_b)))
        else:
            assert len(new_b) <= 0xFF, f"script span @ {off:#x} ({sp['kind']}) exceeds u8: {len(new_b)}"
            len_off = off - 1
            out.extend(data[cur:len_off])
            out.append(len(new_b))
        out.extend(new_b)
        cur = off + ln
    out.extend(data[cur:end])
    return bytes(out)


def _repack_script_checked(path: str, orig_data: bytes, repl_by_off: dict[int, bytes]) -> tuple[bytes, int]:
    """Repack a `_Data/Script/**/*.dat` file and return (bytes, actual_replacements)."""
    if not repl_by_off:
        return orig_data, 0
    spans = scriptfmt.parse_file(path, orig_data, include_ecg=True)
    used: set[int] = set()
    if not scriptfmt.is_pack(path):
        rebuilt = _repack_stream(orig_data, 0, len(orig_data), repl_by_off, spans, used)
    else:
        scount = struct.unpack_from("<H", orig_data, 0)[0]
        out = bytearray(struct.pack("<H", scount))
        pos = 2
        for _ in range(scount):
            slen, sid = struct.unpack_from("<HH", orig_data, pos)
            sub_start = pos + 4
            sub_end = sub_start + slen
            new_sub = _repack_stream(orig_data, sub_start, sub_end, repl_by_off, spans, used)
            assert len(new_sub) <= 0xFFFF, f"{path} sub {sid} exceeds u16: {len(new_sub)}"
            out.extend(struct.pack("<HH", len(new_sub), sid))
            out.extend(new_sub)
            pos = sub_end
        assert pos == len(orig_data)
        rebuilt = bytes(out)
    unapplied = set(repl_by_off) - used
    assert not unapplied, f"{path}: unapplied script replacement offsets: {sorted(hex(x) for x in unapplied)}"
    return rebuilt, len(used)


def repack_script_file(path: str, orig_data: bytes, repl_by_off: dict[int, bytes]) -> bytes:
    """Repack a `_Data/Script/**/*.dat` file (regular or Trial PackScript)."""
    return _repack_script_checked(path, orig_data, repl_by_off)[0]


# ---------------------------------------------------------------- table repacking

def _take_repl(data: bytes, off: int, ln: int, repl: dict[int, bytes], used: set[int]) -> bytes:
    if off in repl:
        assert off not in used, f"duplicate table entry replacement @ {off:#x}"
        used.add(off)
        return repl[off]
    return data[off:off + ln]


def _repack_u8_meta(data: bytes, repl: dict[int, bytes], pre_meta: int, post_meta: int, used: set[int]) -> bytes:
    n = data[0]
    pos = 1
    out = bytearray([n])
    for _ in range(n):
        if pre_meta:
            out.extend(data[pos:pos + pre_meta])
            pos += pre_meta
        ln = data[pos]
        pos += 1
        off = pos
        raw = _take_repl(data, off, ln, repl, used)
        assert len(raw) <= 0xFF, f"table entry @ {off:#x} exceeds u8: {len(raw)}"
        out.append(len(raw))
        out.extend(raw)
        pos += ln
        if post_meta:
            out.extend(data[pos:pos + post_meta])
            pos += post_meta
    assert pos == len(data)
    return bytes(out)


def _repack_table_checked(path: str, data: bytes, repl: dict[int, bytes]) -> tuple[bytes, int]:
    """Repack any of the 40 non-script `.dat` tables in NitroFS and return (bytes, actual_replacements)."""
    if not repl:
        return data, 0
    used: set[int] = set()
    if path.startswith("_Data/AdvMove/MenuData/MenuCaption_"):
        n = data[0]
        pos = 1
        out = bytearray([n])
        for _ in range(n):
            ln = struct.unpack_from("<H", data, pos)[0]
            pos += 2
            off = pos
            raw = _take_repl(data, off, ln, repl, used)
            out.extend(struct.pack("<H", len(raw)))
            out.extend(raw)
            pos += ln
        assert pos == len(data)
        rebuilt = bytes(out)
    elif path.startswith("_Data/ItemData/Data/ItemCaption_"):
        n = struct.unpack_from("<I", data, 0)[0]
        pos = 4
        out = bytearray(struct.pack("<I", n))
        for _ in range(n):
            iid, ln = struct.unpack_from("<II", data, pos)
            pos += 8
            off = pos
            raw = _take_repl(data, off, ln, repl, used)
            out.extend(struct.pack("<II", iid, len(raw)))
            out.extend(raw)
            pos += ln
        assert pos == len(data)
        rebuilt = bytes(out)
    elif path == "_Data/Book/ListData/BGList.dat":
        rebuilt = _repack_u8_meta(data, repl, 0, 3, used)
    elif path == "_Data/ExtraMode/SetExtraData.dat":
        rebuilt = _repack_u8_meta(data, repl, 0, 9, used)
    elif path == "_Data/Gallery/SetGalleryData.dat":
        rebuilt = _repack_u8_meta(data, repl, 17, 0, used)
    elif path == "_Data/Talk/CharaName.dat":
        rebuilt = _repack_u8_meta(data, repl, 0, 6, used)
    elif path == "_Data/Talk/FreeBattleData/SetData/FreeBattleMember.dat":
        rebuilt = _repack_u8_meta(data, repl, 0, 0, used)
    elif path.startswith("_Data/Sweet/ASRWordData/DicData/DicData"):
        rebuilt = _repack_u8_meta(data, repl, 0, 0, used)
    elif path == "_Data/Book/ListData/CharaList.dat":
        n = data[0]
        pos = 1
        out = bytearray([n])
        def copy_str_meta(p):
            ln = data[p]
            p += 1
            off = p
            raw = _take_repl(data, off, ln, repl, used)
            assert len(raw) <= 0xFF
            out.append(len(raw))
            out.extend(raw)
            p += ln
            out.extend(data[p:p + 3])
            return p + 3
        for _ in range(n):
            pos = copy_str_meta(pos)
            np = data[pos]; pos += 1; out.append(np)
            for _ in range(np):
                pos = copy_str_meta(pos)
            nv = data[pos]; pos += 1; out.append(nv)
            for _ in range(nv):
                pos = copy_str_meta(pos)
        assert pos == len(data)
        rebuilt = bytes(out)
    elif path == "_Data/Talk/SweetSelect/SweetSelect.dat":
        n = data[0]
        pos = 1
        out = bytearray([n])
        for _ in range(n):
            out.extend(data[pos:pos + 14]); pos += 14
            ln = data[pos]; pos += 1
            raw = _take_repl(data, pos, ln, repl, used)
            assert len(raw) <= 0xFF
            out.append(len(raw)); out.extend(raw); pos += ln
            mc = data[pos]; pos += 1; out.append(mc)
            for _ in range(mc):
                ml = data[pos]; pos += 1
                mraw = _take_repl(data, pos, ml, repl, used)
                assert len(mraw) <= 0xFF
                out.append(len(mraw)); out.extend(mraw); pos += ml
        assert pos == len(data)
        rebuilt = bytes(out)
    elif path.startswith("_Data/Sweet/ASRWordData/WordData/WordData"):
        n = data[0]
        pos = 1
        out = bytearray([n])
        for _ in range(n):
            ln = data[pos]; pos += 1
            raw = _take_repl(data, pos, ln, repl, used)
            assert len(raw) <= 0xFF
            out.append(len(raw)); out.extend(raw); pos += ln
            out.extend(data[pos:pos + 2]); pos += 2
            rc = data[pos]; pos += 1; out.append(rc)
            for _ in range(rc):
                rl = data[pos]; pos += 1
                out.append(rl); out.extend(data[pos:pos + rl]); pos += rl
            out.extend(data[pos:pos + 3]); pos += 3
        assert pos == len(data)
        rebuilt = bytes(out)
    else:
        raise ValueError(f"unsupported table format: {path}")
    unapplied = set(repl) - used
    assert not unapplied, f"{path}: unapplied table replacement offsets: {sorted(hex(x) for x in unapplied)}"
    return rebuilt, len(used)


def repack_table_file(path: str, data: bytes, repl: dict[int, bytes]) -> bytes:
    """Repack any of the 40 non-script `.dat` tables in NitroFS."""
    return _repack_table_checked(path, data, repl)[0]


# ---------------------------------------------------------------- full ROM patch

def patch_rom(rom, *, marker: bool = False, qa_map: dict[str, str] | None = None) -> dict:
    """Apply font, ARM9 hooks/rodata, tables, and scripts in-place to an ndspy NintendoDSRom."""
    qa_map = qa_map or {}
    en_tbl = Table.load(TBL_DIR / "en.tbl")
    fmap = extract.walk_files(rom)

    # 1. Patch _Data/font/font.NFTR with proportional ASCII VWF
    font_fid = fmap["_Data/font/font.NFTR"]
    rom.files[font_fid] = font_nftr.patch_nftr(rom.files[font_fid])

    # 2. Patch 40 non-script tables
    tables_written = 0
    table_entries_written = 0
    table_counts: dict[str, int] = {}
    for jpath in sorted((SCRIPT_DIR / "tables").glob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        src = doc["source"]
        repl = {}
        for e in doc["entries"]:
            b = encode_entry(e, en_tbl, marker=marker, qa_map=qa_map)
            if b is not None:
                repl[e["offset"]] = b
        if repl:
            fid = fmap[src]
            rebuilt, applied = _repack_table_checked(src, rom.files[fid], repl)
            assert applied == len(repl), f"{src}: applied {applied} != requested {len(repl)}"
            rom.files[fid] = rebuilt
            tables_written += 1
            table_entries_written += applied
            table_counts[src] = applied

    # 3. Patch 3,104 scripts
    ecg = sweet_ecg.replacements(SCRIPT_DIR, marker=marker, qa_map=qa_map)
    scripts_written = 0
    script_entries_written = 0
    script_counts: dict[str, int] = {}
    for jpath in sorted((SCRIPT_DIR / "script").rglob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        src = doc["source"]
        repl = dict(ecg.get(src, {}))
        for e in doc["entries"]:
            b = encode_entry(e, en_tbl, marker=marker, qa_map=qa_map)
            if b is not None:
                repl[e["offset"]] = b
        if repl:
            fid = fmap[src]
            rebuilt, applied = _repack_script_checked(src, rom.files[fid], repl)
            assert applied == len(repl), f"{src}: applied {applied} != requested {len(repl)}"
            rom.files[fid] = rebuilt
            scripts_written += 1
            script_entries_written += applied
            script_counts[src] = applied

    # 4. Patch ARM9 (Autoload Block #3 + hooks + relocated .rodata strings)
    arm9_doc = json.loads((SCRIPT_DIR / "arm9" / "rodata.json").read_text(encoding="utf-8"))
    reloc = []
    for e in arm9_doc["entries"]:
        b = encode_entry(e, en_tbl, marker=marker, qa_map=qa_map)
        if b is not None:
            orig_addr = arm9_patch.BASE + e["offset"]
            refs = [int(r, 16) for r in e["refs"]]
            reloc.append((orig_addr, refs, b))
    new_arm9, arm9_meta = arm9_patch.patch_arm9(bytes(rom.arm9), reloc)
    rom.arm9 = new_arm9

    # 5. Patch redrawn graphics (gfx/out/*/manifest.tsv)
    gfx_written = gfx.apply_outputs(rom, fmap, english_ecg=bool(ecg))

    return {
        "tables_written": tables_written,
        "table_entries": table_entries_written,
        "table_counts": table_counts,
        "scripts_written": scripts_written,
        "script_entries": script_entries_written,
        "script_counts": script_counts,
        "arm9_relocated": len(reloc),
        "arm9_meta": arm9_meta,
        "gfx_written": gfx_written,
    }
