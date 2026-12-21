"""Phase 4 extract tests: byte-exact roundtrip and full text-range coverage against the original ROM."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import extract  # noqa: E402
import scriptfmt  # noqa: E402
from tbl import Table  # noqa: E402


@pytest.fixture(scope="module")
def env():
    rom, raw = extract.load_rom()
    fmap = extract.walk_files(rom)
    tbl = Table.load(ROOT / "tbl" / "jp.tbl")
    return rom, raw, fmap, tbl


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _assert_doc_matches(doc_entries, fresh_entries):
    """Stored JSON must equal a fresh extraction on every field except en/status, which translation
    fills in (en non-empty <=> status done; batches.py merge maintains that invariant)."""
    strip = lambda es: [{k: v for k, v in e.items() if k not in ("en", "status")} for e in es]  # noqa: E731
    assert strip(doc_entries) == strip(fresh_entries)
    for e in doc_entries:
        assert e["status"] == ("done" if e["en"] else "untranslated"), e["id"]


def test_table_codecs_roundtrip_ascii():
    jp = Table.load(ROOT / "tbl" / "jp.tbl")
    en = Table.load(ROOT / "tbl" / "en.tbl")
    data = bytes(range(0x20, 0x7F))
    text, used = en.decode(data, 0, len(data))
    assert used == len(data)
    assert en.encode(text) == data
    assert jp.encode(jp.decode(data, 0, len(data))[0]) == data
    # A representative SJIS string round-trips through jp.tbl.
    sj = "どき魔女ぷらす！？…".encode("cp932")
    assert jp.encode(jp.decode(sj, 0, len(sj))[0]) == sj


def test_tables_roundtrip_and_coverage(env):
    rom, raw, fmap, tbl = env
    table_docs, readings = extract.extract_tables(rom, fmap, tbl)
    assert readings == 722
    exp = {
        "MenuCaption": 12, "ItemCaption": 27, "BGList": 93, "CharaList": 1367,
        "SetExtraData": 18, "SetGalleryData": 130, "CharaName": 103,
        "FreeBattleMember": 18, "SweetSelect": 30, "DicData": 60, "WordData": 246,
    }
    got = {}
    for path, entries in table_docs:
        stem = Path(path).stem
        key = next(k for k in exp if stem.startswith(k))
        got[key] = got.get(key, 0) + len(entries)
        data = rom.files[fmap[path]]
        for e in entries:
            orig = bytes(data[e["offset"]:e["offset"] + e["length"]])
            text, used = tbl.decode(orig, 0, len(orig))
            assert used == len(orig)
            assert text == e["jp"]
            assert tbl.encode(e["jp"]) == orig
            assert e["id"].startswith(f"t:{stem}:")
            assert e["en"] == ""
            assert e["status"] == "untranslated"
        # Extracted JSON matches fresh extraction and is never empty.
        doc = _json(extract.target_path_for_table(path))
        assert doc["source"] == path
        _assert_doc_matches(doc["entries"], entries)
    assert got == exp
    assert len(table_docs) == 40


def test_scripts_roundtrip_and_coverage(env):
    rom, raw, fmap, tbl = env
    speaker_names = extract.parse_chara_names(rom, fmap, tbl)
    script_docs = extract.extract_scripts(rom, fmap, tbl, speaker_names)
    assert len(script_docs) == 3104
    # These nameplates differ from the second header byte. Custom names take precedence.
    speakers = {e["id"]: e["speaker"] for _, entries in script_docs for e in entries if e.get("speaker")}
    assert speakers["s:ScriptCharaData/Chapter09/08/00_0_000:2BF0"] == "夏南きあら"
    assert speakers["s:ScriptCharaData/Chapter09/15/00_0_000:051A"] == "紫仔ゆかり"
    assert speakers["s:ScriptCharaData/Chapter04/23/01_2_000:0B58"] == "小田れんげ"
    assert speakers["s:ScriptCharaData/Chapter09/17/00_0_000:012D"] == "？？？"
    kinds = {}
    total_spans = 0
    for path, entries in script_docs:
        data = rom.files[fmap[path]]
        spans = scriptfmt.parse_file(path, data)
        assert len(spans) == len(entries)
        total_spans += len(spans)
        # parser consumed every byte to exact EOF (parse_file raises otherwise); every span round-trips.
        for sp, e in zip(spans, entries):
            assert sp["offset"] == e["offset"] and sp["length"] == e["length"]
            orig = bytes(data[e["offset"]:e["offset"] + e["length"]])
            text, used = tbl.decode(orig, 0, len(orig))
            assert used == len(orig) and text == e["jp"]
            assert tbl.encode(e["jp"]) == orig
            kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        # Blind-spot scan: bytes outside extracted text spans contain no kana runs.
        covered = bytearray(len(data))
        for sp in spans:
            covered[sp["offset"]:sp["offset"] + sp["length"]] = b"\x01" * sp["length"]
        # Split uncovered bytes into contiguous pieces; separator NUL prevents cross-boundary false pairs.
        pieces = bytearray()
        run = bytearray()
        for i, c in enumerate(covered):
            if c:
                if run:
                    pieces += run + b"\x00"
                    run.clear()
            else:
                run.append(data[i])
        if run:
            pieces += run
        assert not extract.KANA_RUN.search(bytes(pieces)), f"kana left outside text spans in {path}"
        doc = _json(extract.target_path_for_script(path))
        assert doc["source"] == path
        _assert_doc_matches(doc["entries"], entries)
    assert total_spans == 69218
    assert kinds == {"msg": 62956, "custom_name": 2239, "choice": 3253, "novel": 588, "msg_ex": 182}


def test_ecg_roundtrip_and_repack(env):
    import insert
    import sweet_ecg

    rom, _, fmap, _ = env
    documents = dict(extract.extract_ecg(rom, fmap))
    assert set((extract.SCRIPT_DIR / "ecg").rglob("*.json")) == set(documents)
    assert len(documents) == 218
    assert sum(len(doc["entries"]) for doc in documents.values()) == sweet_ecg.COUNT
    for path, doc in documents.items():
        _assert_doc_matches(_json(path)["entries"], doc["entries"])
        src = doc["source"]
        original = bytes(rom.files[fmap[src]])
        phrases = {e["offset"]: bytes(sweet_ecg.JP_IDS[c] for c in e["jp"]) for e in doc["entries"]}
        assert insert.repack_script_file(src, original, phrases) == original
        # Changing lengths must preserve every neighbouring instruction.
        replacement = sweet_ecg.encode("What's Maho up to?")
        edited = insert.repack_script_file(src, original, dict.fromkeys(phrases, replacement))
        spans = scriptfmt.parse_file(src, edited, include_ecg=True)
        offsets = [s["offset"] for s in spans if s["kind"] == "sweet_ecg"]
        restore = dict(zip(offsets, phrases.values(), strict=True))
        assert all(edited[pos:pos+len(replacement)] == replacement for pos in offsets)
        assert insert.repack_script_file(src, edited, restore) == original


def test_arm9_coverage_and_roundtrip(env):
    rom, raw, fmap, tbl = env
    arm9 = bytes(rom.arm9)
    cands = extract.arm9_candidates(arm9)
    entries = extract.extract_arm9(rom, tbl)
    assert len(entries) == 99
    by_addr = {e["offset"] + extract.BASE: e for e in entries}
    # Every referenced .rodata string with Japanese characters is extracted, except known data:
    # 0x02165194 is a single halfwidth kana in a table; 0x0216A568..0x0216A9A0 is the ASR romaji table.
    def has_jp(s):
        for c in s:
            o = ord(c)
            if 0x3040 <= o <= 0x30FF or 0x4E00 <= o <= 0x9FFF or 0xFF01 <= o <= 0xFF5E:
                return True
            if c in extract.ALLOWED_PUNCT:
                return True
        return False

    for addr, off, raw_s, s, refs in cands:
        if not has_jp(s):
            continue
        if extract.is_arm9_text(s):
            assert addr in by_addr, f"missed ARM9 string at {addr:#010x}: {s!r}"
        else:
            assert addr == 0x02165194 or 0x0216A568 <= addr <= 0x0216A9A0, \
                f"unexplained ARM9 JP string at {addr:#010x}: {s!r}"
    for e in entries:
        orig = arm9[e["offset"]:e["offset"] + e["length"]]
        text, used = tbl.decode(orig, 0, len(orig))
        assert used == len(orig) and text == e["jp"]
        assert tbl.encode(e["jp"]) == orig
        assert e["id"] == f"a:{e['offset'] + extract.BASE:08X}"
        assert e["refs"]
    doc = _json(extract.target_path_for_arm9())
    _assert_doc_matches(doc["entries"], entries)


def test_no_unaccounted_text_file_in_nitrofs(env):
    """Scan every non-script .dat/.txt NitroFS file for Japanese; only extracted tables and documented unused files hit."""
    rom, raw, fmap, tbl = env
    table_docs, _ = extract.extract_tables(rom, fmap, tbl)
    extracted = {p for p, _ in table_docs}
    unused = {p for p in fmap if p.startswith("_Data/ASRData/") and p.endswith((".dat", ".txt"))}
    unused.add("_Data/font/readme_font.txt")
    pat = re.compile(rb"(?:(?:[\x81-\x84\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc])|[\x20-\x7e\x0a\x0d]){4,}")
    hits = set()
    for path in sorted(fmap):
        if path.startswith("_Data/Script/") or not path.endswith((".dat", ".txt")):
            continue
        data = rom.files[fmap[path]]
        for m in pat.finditer(data):
            try:
                s = m.group(0).decode("cp932")
            except UnicodeDecodeError:
                continue
            kana = sum(1 for c in s if ("\u3041" <= c <= "\u3096") or ("\u30a1" <= c <= "\u30fa")
                       or c in "ー！？「」『』、。…・")
            kanji = sum(1 for c in s if "\u4e00" <= c <= "\u9fff")
            if kana >= 2 or (kana >= 1 and kanji >= 1) or kanji >= 3:
                if not any(ord(c) < 0x20 and c not in "\r\n" for c in s):
                    hits.add(path)
                    break
    assert hits == extracted | unused
    assert len(extracted) == 40
    assert len(hits) == 53
