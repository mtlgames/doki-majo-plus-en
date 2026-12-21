"""Phase 7 insert, fit, and ROM-level verification tests.

Builds a fresh English ROM into a temporary directory (never relying on a stale build/ output)
and checks every ROM-level invariant from references/pipeline.md §Checks:
  - romdiff.py --writes on arm9.bin (exact logged writes, no overlaps, no unlogged bytes)
  - ARM9 hook branch-target safety (no branch lands strictly inside a multi-instruction hook span)
  - Relocated ARM9 .rodata strings leave zero stale 4-byte references behind
  - arm7.bin byte-identical, font.NFTR changes only ASCII CGLP/CWDH, NDS header/CRC/0xFF tail valid
  - Full 12,756-file NitroFS leaf allowlist (only font, translated scripts/tables, and 235 graphics change)
  - All 3,104 built scripts parse cleanly to exact EOF and have zero leftover Japanese
  - All 40 built tables parse cleanly and have zero leftover Japanese outside documented JP keeps
"""
import json
import re
import struct
import sys
from pathlib import Path

import ndspy.rom
from ndspy import _common
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9_patch  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import ndsrom  # noqa: E402
import romdiff  # noqa: E402
import scriptfmt  # noqa: E402
import sweet_ecg  # noqa: E402
from tbl import Table  # noqa: E402

JP_CHAR = re.compile(r"[ぁ-ゟァ-ヿ一-鿿]")


class _BuiltEnv:
    """Holder with compact repr so pytest never formats 512 MiB of ROM bytes on failure."""
    def __init__(self, orig_bytes, built_bytes, orig_rom, built_rom, stats, out_dir):
        self.orig_bytes = orig_bytes
        self.built_bytes = built_bytes
        self.orig_rom = orig_rom
        self.built_rom = built_rom
        self.stats = stats
        self.out_dir = out_dir

    def __repr__(self):
        return "<BuiltEnv dokimajo_en.nds>"


@pytest.fixture(scope="module")
def built_env(tmp_path_factory):
    """Build a fresh English ROM into tmp_path and return a _BuiltEnv."""
    orig_bytes = (ROOT / "rom" / "Doki Majo Plus (Japan).nds").read_bytes()
    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    work_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    stats = insert.patch_rom(work_rom, marker=False, qa_map={})
    built_bytes = ndsrom.save(work_rom, orig_bytes)
    out_dir = tmp_path_factory.mktemp("phase7_rom")
    built_path = out_dir / "dokimajo_en.nds"
    built_path.write_bytes(built_bytes)
    built_rom = ndspy.rom.NintendoDSRom(built_bytes)
    return _BuiltEnv(orig_bytes, built_bytes, orig_rom, built_rom, stats, out_dir)


def test_arm9_romdiff_writes_and_safety(built_env):
    orig_rom, built_rom, stats, out_dir = built_env.orig_rom, built_env.built_rom, built_env.stats, built_env.out_dir
    orig_arm9 = bytes(orig_rom.arm9)
    built_arm9 = bytes(built_rom.arm9)
    am = stats["arm9_meta"]
    writes = am["writes"]

    # Round-trip the write log through romdiff.load_writes and verify zero unlogged/overlapping/unexpected writes.
    writes_file = out_dir / "arm9_writes.txt"
    writes_file.write_text(arm9_patch.format_writes(writes), encoding="utf-8", newline="\n")
    loaded = romdiff.load_writes(str(writes_file))
    assert len(loaded) == len(writes)
    errs, ok = romdiff.check(orig_arm9, built_arm9, allowed=[], writes=loaded)
    assert errs == [], f"arm9 romdiff errors: {errs[:10]}"
    assert ok > 0

    # No ARM B/BL/Bcc instruction in ARM9 code lands strictly inside a multi-instruction hook span.
    multi_spans = [(lbl, lo, hi) for lbl, lo, hi in am["hook_spans"] if hi - lo > 4]
    assert multi_spans
    for off in range(0, 0x15EB00, 4):
        word = struct.unpack_from("<I", orig_arm9, off)[0]
        if (word & 0x0E000000) == 0x0A000000 and (word >> 28) != 0xF:
            imm = word & 0x00FFFFFF
            if imm & 0x00800000:
                imm -= 0x01000000
            dst = arm9_patch.BASE + off + 8 + (imm << 2)
            for lbl, lo, hi in multi_spans:
                assert not (lo < dst < hi), f"branch @ {arm9_patch.BASE + off:#010x} targets inside hook {lbl} ({dst:#010x})"

    # Every 4-byte reference in orig_arm9 to any of the 99 relocated .rodata string addresses was repointed.
    arm9_doc = json.loads((ROOT / "script" / "arm9" / "rodata.json").read_text(encoding="utf-8"))
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")
    repointed = am["repointed"]
    assert len(repointed) == 99 == stats["arm9_relocated"]
    by_orig = {arm9_patch.BASE + e["offset"]: e for e in arm9_doc["entries"]}
    assert set(repointed) == set(by_orig)
    for off in range(0, len(orig_arm9) - 3, 4):
        val = struct.unpack_from("<I", orig_arm9, off)[0]
        if val in repointed:
            new_val = struct.unpack_from("<I", built_arm9, off)[0]
            assert new_val == repointed[val], f"stale ARM9 ref @ {arm9_patch.BASE + off:#010x} still points to {val:#010x}"

    # Verify each relocated string in Block #3 matches encoded English and has no Japanese.
    for orig_addr, new_addr in repointed.items():
        e = by_orig[orig_addr]
        want = en_tbl.encode(e["en"]) + b"\x00"
        off = arm9_patch.ORIG_AL_TABLE_OFF + (new_addr - arm9_patch.BLOCK3_RAM)
        assert built_arm9[off:off + len(want)] == want, e["id"]
        assert not JP_CHAR.search(e["en"]), e["id"]


def test_arm7_font_header_and_padding_romdiff(built_env):
    orig_bytes, built_bytes = built_env.orig_bytes, built_env.built_bytes
    orig_rom, built_rom = built_env.orig_rom, built_env.built_rom
    assert len(built_bytes) == len(orig_bytes) == 0x10000000

    # ARM7 must be 100% byte-identical.
    errs, ok = romdiff.check(bytes(orig_rom.arm7), bytes(built_rom.arm7), allowed=[], writes=[])
    assert errs == [] and ok == 0

    # font.NFTR may only modify ASCII glyphs 0..94 in CGLP (0x3C..0x6B4) and CWDH (0x1D87E..0x1D9A0).
    orig_fmap = extract.walk_files(orig_rom)
    built_fmap = extract.walk_files(built_rom)
    orig_nftr = bytes(orig_rom.files[orig_fmap["_Data/font/font.NFTR"]])
    built_nftr = bytes(built_rom.files[built_fmap["_Data/font/font.NFTR"]])
    assert len(built_nftr) == len(orig_nftr)
    errs, ok = romdiff.check(
        orig_nftr, built_nftr,
        allowed=[range(0x3C, 0x6B4), range(0x1D87E, 0x1D9A1)],
        writes=[],
    )
    assert errs == [], f"font.NFTR unexpected diffs: {errs[:10]}"
    assert ok > 0

    # NDS header: only expected layout/size/CRC fields may differ; CRC16 must be valid.
    # 0x2C: arm9_size, 0x30: arm7_rom_offset, 0x40: fnt_offset, 0x48: fat_offset,
    # 0x68: icon_banner_offset, 0x80: used_rom_size, 0x15E: header_crc16
    allowed_hdr = [
        range(0x2C, 0x34), range(0x40, 0x44), range(0x48, 0x4C),
        range(0x68, 0x6C), range(0x80, 0x84), range(0x15E, 0x160),
    ]
    errs, _ = romdiff.check(orig_bytes[:0x160], built_bytes[:0x160], allowed=allowed_hdr, writes=[])
    assert errs == [], f"NDS header unexpected diffs: {errs}"
    want_crc = _common.crc16(built_bytes[:0x15E])
    got_crc = struct.unpack_from("<H", built_bytes, 0x15E)[0]
    assert got_crc == want_crc

    # Unused cart tail past used_rom_size must remain pure 0xFF padding.
    used = struct.unpack_from("<I", built_bytes, 0x80)[0]
    assert used < len(built_bytes)
    assert set(built_bytes[used:]) == {0xFF}


def test_nitrofs_leaf_allowlist_and_reimport_counts(built_env):
    orig_rom, built_rom, stats = built_env.orig_rom, built_env.built_rom, built_env.stats
    orig_fmap = extract.walk_files(orig_rom)
    built_fmap = extract.walk_files(built_rom)
    assert orig_fmap == built_fmap
    assert len(orig_fmap) == 12756

    # Build the exact expected set of modified NitroFS paths from source artifacts.
    expected_tables = set()
    expected_table_entries = 0
    for jpath in sorted((ROOT / "script" / "tables").glob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        translated = [e for e in doc["entries"] if e.get("en") and e.get("status") not in ("data", "keep_jp")]
        if translated:
            expected_tables.add(doc["source"])
            expected_table_entries += len(translated)

    ecg = sweet_ecg.replacements(ROOT / "script")
    assert len(ecg) == 218
    expected_scripts = set()
    expected_script_entries = 0
    for jpath in sorted((ROOT / "script" / "script").rglob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        n_tr = sum(1 for e in doc["entries"] if e.get("en") and e.get("status") not in ("data", "keep_jp"))
        n_ecg = len(ecg.get(doc["source"], {}))
        if n_tr + n_ecg:
            expected_scripts.add(doc["source"])
            expected_script_entries += n_tr + n_ecg

    expected_gfx = {}
    for man in sorted(gfx.OUT_DIR.glob("*/manifest.tsv")):
        for line in man.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            src, name = line.split("\t")
            png = man.parent / name
            for part in gfx.graphic_parts(src):
                expected_gfx[part] = (src, png)

    assert len(expected_tables) == 39 == stats["tables_written"]
    assert expected_table_entries == 1974 == stats["table_entries"]
    assert len(expected_scripts) == 2959 == stats["scripts_written"]
    assert expected_script_entries == 73919 == stats["script_entries"]
    assert len(expected_gfx) == 235 == stats["gfx_written"]
    assert "_Data/Gallery/SetGalleryData.dat" not in expected_tables

    expected_all = {"_Data/font/font.NFTR"} | expected_tables | expected_scripts | set(expected_gfx)
    changed = {
        path for path, fid in orig_fmap.items()
        if bytes(orig_rom.files[fid]) != bytes(built_rom.files[fid])
    }
    assert changed == expected_all

    # Every one of the 235 redrawn graphics files in the built ROM matches gfx/out/*/*.png,
    # preserves exact original byte length, and leaves RGCN/RAHC header & trailer bytes intact.
    checked_srcs = set()
    for part, (src, png) in sorted(expected_gfx.items()):
        if src in checked_srcs:
            continue
        checked_srcs.add(src)
        parts = gfx.graphic_parts(src)
        orig_raw = b"".join(bytes(orig_rom.files[orig_fmap[p]]) for p in parts)
        built_raw = b"".join(bytes(built_rom.files[built_fmap[p]]) for p in parts)
        assert len(built_raw) == len(orig_raw), src
        info = gfx.parse_ncgr(orig_raw)
        off, sz = info["data_off"], info["data_size"]
        assert built_raw[:off] == orig_raw[:off], f"header changed in {src}"
        assert built_raw[off + sz:] == orig_raw[off + sz:], f"trailer changed in {src}"
        with Image.open(png) as im:
            want = gfx.reencode_ncgr(orig_raw, im)
        assert built_raw == want, f"built ROM graphic mismatch for {src}"


def test_built_scripts_and_tables_parse_clean_and_no_leftover_jp(built_env):
    built_rom = built_env.built_rom
    fmap = extract.walk_files(built_rom)
    jp_tbl = Table.load(ROOT / "tbl" / "jp.tbl")
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")
    valid_ecg = set(sweet_ecg.EN_IDS.values())

    # 1. Re-parse all 3,104 built scripts to exact EOF and verify zero leftover JP in any span.
    script_paths = [p for p in sorted(fmap) if p.startswith("_Data/Script/") and p.endswith(".dat")]
    assert len(script_paths) == 3104
    total_text = 0
    total_ecg = 0
    blank_pad = 0
    for path in script_paths:
        data = bytes(built_rom.files[fmap[path]])
        spans = scriptfmt.parse_file(path, data, include_ecg=True)
        for sp in spans:
            raw = data[sp["offset"]:sp["offset"] + sp["length"]]
            if sp["kind"] == "sweet_ecg":
                total_ecg += 1
                assert all(b in valid_ecg for b in raw), f"invalid ECG byte in {path}@{sp['offset']:#x}"
            else:
                total_text += 1
                if path == "_Data/Script/ScriptSceneData/Chapter01/02_07/00_006.dat" and raw == b"\x81\x40" * 18:
                    blank_pad += 1
                    continue
                text, used = en_tbl.decode(raw, 0, len(raw))
                assert used == len(raw)
                assert "[?" not in text and not re.search(r"\[[0-9A-Fa-f]{2}\]", text), \
                    f"non-ASCII/unknown byte in built script {path}@{sp['offset']:#x}: {text!r}"
                assert not JP_CHAR.search(text), f"leftover JP in {path}@{sp['offset']:#x}: {text!r}"
    assert total_text == 69218
    assert total_ecg == 4702
    assert blank_pad == 1

    # 2. Re-parse all 40 built tables; only SetGalleryData (130 non-displayed dev comments)
    #    and WordData ASR readings (722 Japanese phoneme strings) may contain Japanese.
    table_docs, readings = extract.extract_tables(built_rom, fmap, jp_tbl)
    assert len(table_docs) == 40
    assert readings == 722
    for path, entries in table_docs:
        if path == "_Data/Gallery/SetGalleryData.dat":
            assert len(entries) == 130
            continue
        data = bytes(built_rom.files[fmap[path]])
        for e in entries:
            raw = data[e["offset"]:e["offset"] + e["length"]]
            text, used = en_tbl.decode(raw, 0, len(raw))
            assert used == len(raw)
            assert not re.search(r"\[[0-9A-Fa-f]{2}\]", text), \
                f"non-ASCII/unknown byte in built table {path}@{e['offset']:#x}: {text!r}"
            assert not JP_CHAR.search(text), f"leftover JP in {path}@{e['offset']:#x}: {text!r}"
