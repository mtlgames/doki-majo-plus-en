"""Phase 7 insert, fit, and ROM-level verification tests.

Builds a fresh English ROM into a temporary directory (never relying on a stale build/ output)
and checks every ROM-level invariant from references/pipeline.md §Checks:
  - romdiff.py --writes on arm9.bin (exact logged writes, no overlaps, no unlogged bytes)
  - ARM9 Autoload Block #3 stays within main-RAM arena cap (leaving >= MIN_MAIN_HEAP)
  - ARM9 hook branch-target safety (no branch lands strictly inside a multi-instruction hook span)
  - Relocated ARM9 .rodata strings leave zero stale 4-byte references behind
  - Full ROM system regions: header [0x000..0x4000), ARM9 post-data, ARM7, FNT, FAT, DS icon/title
    banner, exact font.NFTR ASCII CGLP/CWDH half-open ranges, and 0xFF padding gaps/tail
  - Full 12,756-file NitroFS leaf allowlist + exact per-record lockstep comparison of every one of
    the 3,104 scripts and 40 tables (surrounding instructions, metadata, ASR readings, length fields,
    and every translated payload verified against its source; actual replacement counts checked)
  - Independent whole-region jp_left.py scan (default and --kanji-runs --min 2) over all built
    script/table ranges and live relocated ARM9 strings, accounting for every run against exact
    verified fields, plus a separate Sweet ECG cell check
"""
import bisect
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
from skill import SCRIPTS  # noqa: E402
sys.path.append(SCRIPTS)

import arm9_patch  # noqa: E402
import extract  # noqa: E402
import font_nftr  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import jp_left  # noqa: E402
import ndsrom  # noqa: E402
import romdiff  # noqa: E402
import scriptfmt  # noqa: E402
import sweet_ecg  # noqa: E402
from tbl import Table  # noqa: E402

JP_CHAR = re.compile(r"[ぁ-ゟァ-ヿ一-鿿]")

NFTR_CGLP_RANGE = range(font_nftr.NFTR_CGLP_DATA, font_nftr.NFTR_CGLP_DATA + 95 * font_nftr.CELL_LEN)
NFTR_CWDH_RANGE = range(font_nftr.NFTR_CWDH_DATA, font_nftr.NFTR_CWDH_DATA + 95 * 3)


class _BuiltEnv:
    """Holder with compact repr so pytest never formats 512 MiB of ROM bytes on failure."""
    def __init__(self, orig_bytes, built_bytes, orig_rom, built_rom, stats, out_dir, built_path):
        self.orig_bytes = orig_bytes
        self.built_bytes = built_bytes
        self.orig_rom = orig_rom
        self.built_rom = built_rom
        self.stats = stats
        self.out_dir = out_dir
        self.built_path = built_path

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
    return _BuiltEnv(orig_bytes, built_bytes, orig_rom, built_rom, stats, out_dir, built_path)


# ---------------------------------------------------------------- reusable verification helpers

def verify_font_nftr(orig_nftr: bytes, built_nftr: bytes):
    """Verify font.NFTR only modifies exact ASCII CGLP [0x3C, 0x68B) and CWDH [0x1D884, 0x1D9A1)."""
    assert NFTR_CGLP_RANGE == range(0x3C, 0x68B)
    assert NFTR_CWDH_RANGE == range(0x1D884, 0x1D9A1)
    assert len(built_nftr) == len(orig_nftr)
    errs, ok = romdiff.check(
        orig_nftr, built_nftr,
        allowed=[NFTR_CGLP_RANGE, NFTR_CWDH_RANGE],
        writes=[],
    )
    assert errs == [], f"font.NFTR unexpected diffs: {errs[:10]}"
    assert ok > 0
    assert built_nftr == font_nftr.patch_nftr(orig_nftr), "font.NFTR does not match font_nftr.patch_nftr()"


def verify_system_regions(orig_bytes: bytes, built_bytes: bytes, orig_rom, built_rom):
    """Verify every non-NitroFS-payload byte of the 256 MiB NDS ROM image."""
    assert len(built_bytes) == len(orig_bytes) == 0x10000000

    # 1. NDS header [0x000..0x160): only expected layout/size/CRC fields may differ; CRC16 valid.
    #    0x2C: arm9_size, 0x30: arm7_rom_offset, 0x40: fnt_offset, 0x48: fat_offset,
    #    0x68: icon_banner_offset, 0x80: used_rom_size, 0x15E: header_crc16
    allowed_hdr = [
        range(0x2C, 0x34), range(0x40, 0x44), range(0x48, 0x4C),
        range(0x68, 0x6C), range(0x80, 0x84), range(0x15E, 0x160),
    ]
    errs, _ = romdiff.check(orig_bytes[:0x160], built_bytes[:0x160], allowed=allowed_hdr, writes=[])
    assert errs == [], f"NDS header [0..0x160) unexpected diffs: {errs}"
    want_crc = _common.crc16(built_bytes[:0x15E])
    got_crc = struct.unpack_from("<H", built_bytes, 0x15E)[0]
    assert got_crc == want_crc

    # 2. Rest of 16 KiB header [0x160..0x4000) must be byte-identical.
    hdr_size = struct.unpack_from("<I", built_bytes, 0x84)[0]
    assert hdr_size == 0x4000
    errs, ok = romdiff.check(orig_bytes[0x160:hdr_size], built_bytes[0x160:hdr_size], allowed=[], writes=[])
    assert errs == [] and ok == 0, f"NDS header [0x160..0x4000) unexpected diffs: {errs[:10]}"

    # 3. Overlays remain absent.
    for off in (0x50, 0x54, 0x58, 0x5C):
        assert struct.unpack_from("<I", built_bytes, off)[0] == 0

    def _hdr_pair(raw, off_a, off_b):
        return struct.unpack_from("<I", raw, off_a)[0], struct.unpack_from("<I", raw, off_b)[0]

    o_a9_off, o_a9_sz = _hdr_pair(orig_bytes, 0x20, 0x2C)
    b_a9_off, b_a9_sz = _hdr_pair(built_bytes, 0x20, 0x2C)
    assert o_a9_off == b_a9_off == 0x4000
    assert built_bytes[b_a9_off:b_a9_off + b_a9_sz] == bytes(built_rom.arm9)

    # 4. ARM9 post-data (12 bytes immediately after ARM9) must be byte-identical.
    post_len = len(orig_rom.arm9PostData)
    assert post_len == 12
    o_post = orig_bytes[o_a9_off + o_a9_sz:o_a9_off + o_a9_sz + post_len]
    b_post = built_bytes[b_a9_off + b_a9_sz:b_a9_off + b_a9_sz + post_len]
    errs, ok = romdiff.check(o_post, b_post, allowed=[], writes=[])
    assert errs == [] and ok == 0, f"ARM9 post-data changed: {errs}"
    assert bytes(built_rom.arm9PostData) == bytes(orig_rom.arm9PostData) == b_post

    # 5. ARM7 binary must be 100% byte-identical (raw slice and ndspy payload).
    o_a7_off, o_a7_sz = _hdr_pair(orig_bytes, 0x30, 0x3C)
    b_a7_off, b_a7_sz = _hdr_pair(built_bytes, 0x30, 0x3C)
    assert o_a7_sz == b_a7_sz
    errs, ok = romdiff.check(
        orig_bytes[o_a7_off:o_a7_off + o_a7_sz],
        built_bytes[b_a7_off:b_a7_off + b_a7_sz],
        allowed=[], writes=[],
    )
    assert errs == [] and ok == 0, f"ARM7 changed: {errs[:10]}"
    assert bytes(built_rom.arm7) == bytes(orig_rom.arm7)

    # 6. FNT must be 100% byte-identical.
    o_fnt_off, o_fnt_sz = _hdr_pair(orig_bytes, 0x40, 0x44)
    b_fnt_off, b_fnt_sz = _hdr_pair(built_bytes, 0x40, 0x44)
    assert o_fnt_sz == b_fnt_sz
    errs, ok = romdiff.check(
        orig_bytes[o_fnt_off:o_fnt_off + o_fnt_sz],
        built_bytes[b_fnt_off:b_fnt_off + b_fnt_sz],
        allowed=[], writes=[],
    )
    assert errs == [] and ok == 0, f"FNT changed: {errs[:10]}"

    # 7. Relocated DS icon/title banner must be 100% byte-identical with valid CRC16.
    o_ban_off = struct.unpack_from("<I", orig_bytes, 0x68)[0]
    b_ban_off = struct.unpack_from("<I", built_bytes, 0x68)[0]
    ban_len = len(orig_rom.iconBanner)
    assert ban_len == 0x840
    o_ban = orig_bytes[o_ban_off:o_ban_off + ban_len]
    b_ban = built_bytes[b_ban_off:b_ban_off + ban_len]
    errs, ok = romdiff.check(o_ban, b_ban, allowed=[], writes=[])
    assert errs == [] and ok == 0, f"DS banner changed: {errs[:10]}"
    assert bytes(built_rom.iconBanner) == bytes(orig_rom.iconBanner) == b_ban
    assert struct.unpack_from("<H", b_ban, 2)[0] == _common.crc16(b_ban[0x20:0x840])

    # 8. FAT consistency + every inter-region gap and unused cart tail must be pure 0xFF.
    o_fat_off, o_fat_sz = _hdr_pair(orig_bytes, 0x48, 0x4C)
    b_fat_off, b_fat_sz = _hdr_pair(built_bytes, 0x48, 0x4C)
    assert o_fat_sz == b_fat_sz == 12756 * 8
    nonempty_spans = []
    for fid in range(b_fat_sz // 8):
        os_, oe = struct.unpack_from("<II", orig_bytes, o_fat_off + 8 * fid)
        bs, be = struct.unpack_from("<II", built_bytes, b_fat_off + 8 * fid)
        if os_ == oe:
            assert (bs, be) == (os_, oe), f"empty file {fid} FAT entry moved"
            assert built_rom.files[fid] == b""
        else:
            assert bs < be
            assert built_bytes[bs:be] == bytes(built_rom.files[fid])
            nonempty_spans.append((bs, be))
    nonempty_spans.sort()
    first_file_off = nonempty_spans[0][0]
    last_file_end = nonempty_spans[-1][1]
    used = struct.unpack_from("<I", built_bytes, 0x80)[0]
    assert used == last_file_end < len(built_bytes)

    gaps = [
        ("post->arm7", b_a9_off + b_a9_sz + post_len, b_a7_off),
        ("arm7->fnt", b_a7_off + b_a7_sz, b_fnt_off),
        ("fnt->fat", b_fnt_off + b_fnt_sz, b_fat_off),
        ("fat->banner", b_fat_off + b_fat_sz, b_ban_off),
        ("banner->files", b_ban_off + ban_len, first_file_off),
        ("cart_tail", used, len(built_bytes)),
    ]
    for label, lo, hi in gaps:
        assert lo <= hi, f"overlapping region at {label}: {lo:#x} > {hi:#x}"
        assert set(built_bytes[lo:hi]) <= {0xFF}, f"non-0xFF byte in {label} [{lo:#x}..{hi:#x})"
    for (s1, e1), (s2, e2) in zip(nonempty_spans, nonempty_spans[1:]):
        assert e1 <= s2, f"overlapping NitroFS files: ({s1:#x},{e1:#x}) vs ({s2:#x},{e2:#x})"
        assert set(built_bytes[e1:s2]) <= {0xFF}, f"non-0xFF inter-file gap [{e1:#x}..{s2:#x})"


def _verify_script_stream(
    path: str,
    orig_data: bytes, o_start: int, o_end: int, o_spans: list[dict],
    built_data: bytes, b_start: int, b_end: int, b_spans: list[dict],
    expected_repl: dict[int, bytes],
) -> int:
    assert len(o_spans) == len(b_spans), f"{path}: span count {len(b_spans)} != {len(o_spans)}"
    o_cur, b_cur = o_start, b_start
    replaced = 0
    for osp, bsp in zip(o_spans, b_spans):
        for k in ("kind", "cmd", "sub_id", "window_flag", "speaker_id", "has_custom_name",
                  "flag", "choice_index", "choice_count"):
            assert osp.get(k) == bsp.get(k), f"{path}: span metadata {k} mismatch {osp} vs {bsp}"
        len_sz = 2 if osp["kind"] == "novel" else 1
        o_len_off = osp["offset"] - len_sz
        b_len_off = bsp["offset"] - len_sz
        assert built_data[b_cur:b_len_off] == orig_data[o_cur:o_len_off], \
            f"{path}: surrounding instruction bytes differ before orig {osp['offset']:#x} / built {bsp['offset']:#x}"
        b_len_val = struct.unpack_from("<H", built_data, b_len_off)[0] if len_sz == 2 else built_data[b_len_off]
        assert b_len_val == bsp["length"], f"{path}: length field mismatch at {b_len_off:#x}"
        o_raw = orig_data[osp["offset"]:osp["offset"] + osp["length"]]
        b_raw = built_data[bsp["offset"]:bsp["offset"] + bsp["length"]]
        if osp["offset"] in expected_repl:
            assert b_raw == expected_repl[osp["offset"]], \
                f"{path}@{osp['offset']:#x}: built payload does not match expected source translation"
            replaced += 1
        else:
            assert b_raw == o_raw, f"{path}@{osp['offset']:#x}: untouched span modified"
        o_cur = osp["offset"] + osp["length"]
        b_cur = bsp["offset"] + bsp["length"]
    assert built_data[b_cur:b_end] == orig_data[o_cur:o_end], \
        f"{path}: trailing instruction bytes differ at end of stream"
    return replaced


def verify_rebuilt_script(path: str, orig_data: bytes, built_data: bytes, expected_repl: dict[int, bytes]) -> int:
    """Lockstep comparison of original vs built script: every non-payload byte identical, every payload verified."""
    o_spans = scriptfmt.parse_file(path, orig_data, include_ecg=True)
    b_spans = scriptfmt.parse_file(path, built_data, include_ecg=True)
    if not scriptfmt.is_pack(path):
        replaced = _verify_script_stream(
            path, orig_data, 0, len(orig_data), o_spans,
            built_data, 0, len(built_data), b_spans, expected_repl,
        )
    else:
        o_cnt = struct.unpack_from("<H", orig_data, 0)[0]
        b_cnt = struct.unpack_from("<H", built_data, 0)[0]
        assert o_cnt == b_cnt, f"{path}: pack count {b_cnt} != {o_cnt}"
        o_pos = b_pos = 2
        replaced = 0
        for _ in range(o_cnt):
            o_slen, o_sid = struct.unpack_from("<HH", orig_data, o_pos)
            b_slen, b_sid = struct.unpack_from("<HH", built_data, b_pos)
            assert o_sid == b_sid, f"{path}: pack sub_id {b_sid} != {o_sid}"
            o_sub_s, o_sub_e = o_pos + 4, o_pos + 4 + o_slen
            b_sub_s, b_sub_e = b_pos + 4, b_pos + 4 + b_slen
            sub_o_spans = [sp for sp in o_spans if o_sub_s <= sp["offset"] < o_sub_e]
            sub_b_spans = [sp for sp in b_spans if b_sub_s <= sp["offset"] < b_sub_e]
            replaced += _verify_script_stream(
                path, orig_data, o_sub_s, o_sub_e, sub_o_spans,
                built_data, b_sub_s, b_sub_e, sub_b_spans, expected_repl,
            )
            o_pos, b_pos = o_sub_e, b_sub_e
        assert o_pos == len(orig_data) and b_pos == len(built_data)
    assert replaced == len(expected_repl), f"{path}: replaced {replaced} != expected {len(expected_repl)}"
    return replaced


def verify_rebuilt_table(path: str, orig_data: bytes, built_data: bytes, expected_repl: dict[int, bytes]) -> int:
    """Lockstep comparison of original vs built table: every metadata/reading byte identical, every string verified."""
    replaced = 0

    def check_str(o_off, o_len, b_off, b_len):
        nonlocal replaced
        o_raw = orig_data[o_off:o_off + o_len]
        b_raw = built_data[b_off:b_off + b_len]
        if o_off in expected_repl:
            assert b_raw == expected_repl[o_off], \
                f"{path}@{o_off:#x}: built table string does not match source translation"
            replaced += 1
        else:
            assert b_raw == o_raw, f"{path}@{o_off:#x}: untouched table string modified"

    def check_u8_meta(pre_meta: int, post_meta: int):
        o_n, b_n = orig_data[0], built_data[0]
        assert o_n == b_n, f"{path}: record count {b_n} != {o_n}"
        o_pos = b_pos = 1
        for i in range(o_n):
            if pre_meta:
                assert built_data[b_pos:b_pos + pre_meta] == orig_data[o_pos:o_pos + pre_meta], \
                    f"{path}: pre-meta mismatch on entry {i} (orig {o_pos:#x}, built {b_pos:#x})"
                o_pos += pre_meta
                b_pos += pre_meta
            o_len, b_len = orig_data[o_pos], built_data[b_pos]
            o_pos += 1
            b_pos += 1
            check_str(o_pos, o_len, b_pos, b_len)
            o_pos += o_len
            b_pos += b_len
            if post_meta:
                assert built_data[b_pos:b_pos + post_meta] == orig_data[o_pos:o_pos + post_meta], \
                    f"{path}: post-meta mismatch on entry {i} (orig {o_pos:#x}, built {b_pos:#x})"
                o_pos += post_meta
                b_pos += post_meta
        assert o_pos == len(orig_data) and b_pos == len(built_data)

    if path.startswith("_Data/AdvMove/MenuData/MenuCaption_"):
        assert orig_data[0] == built_data[0]
        o_pos = b_pos = 1
        for _ in range(orig_data[0]):
            o_len = struct.unpack_from("<H", orig_data, o_pos)[0]
            b_len = struct.unpack_from("<H", built_data, b_pos)[0]
            o_pos += 2; b_pos += 2
            check_str(o_pos, o_len, b_pos, b_len)
            o_pos += o_len; b_pos += b_len
        assert o_pos == len(orig_data) and b_pos == len(built_data)
    elif path.startswith("_Data/ItemData/Data/ItemCaption_"):
        o_n = struct.unpack_from("<I", orig_data, 0)[0]
        b_n = struct.unpack_from("<I", built_data, 0)[0]
        assert o_n == b_n
        o_pos = b_pos = 4
        for i in range(o_n):
            o_iid, o_len = struct.unpack_from("<II", orig_data, o_pos)
            b_iid, b_len = struct.unpack_from("<II", built_data, b_pos)
            assert o_iid == b_iid, f"{path}: item_id mismatch on entry {i}"
            o_pos += 8; b_pos += 8
            check_str(o_pos, o_len, b_pos, b_len)
            o_pos += o_len; b_pos += b_len
        assert o_pos == len(orig_data) and b_pos == len(built_data)
    elif path == "_Data/Book/ListData/BGList.dat":
        check_u8_meta(0, 3)
    elif path == "_Data/ExtraMode/SetExtraData.dat":
        check_u8_meta(0, 9)
    elif path == "_Data/Gallery/SetGalleryData.dat":
        check_u8_meta(17, 0)
    elif path == "_Data/Talk/CharaName.dat":
        check_u8_meta(0, 6)
    elif path == "_Data/Talk/FreeBattleData/SetData/FreeBattleMember.dat":
        check_u8_meta(0, 0)
    elif path.startswith("_Data/Sweet/ASRWordData/DicData/DicData"):
        check_u8_meta(0, 0)
    elif path == "_Data/Book/ListData/CharaList.dat":
        assert orig_data[0] == built_data[0]
        o_pos = b_pos = 1

        def check_str_meta(op, bp, tag):
            ol, bl = orig_data[op], built_data[bp]
            op += 1; bp += 1
            check_str(op, ol, bp, bl)
            op += ol; bp += bl
            assert built_data[bp:bp + 3] == orig_data[op:op + 3], f"{path}: meta mismatch at {tag}"
            return op + 3, bp + 3

        for ci in range(orig_data[0]):
            o_pos, b_pos = check_str_meta(o_pos, b_pos, f"chara={ci}")
            o_np, b_np = orig_data[o_pos], built_data[b_pos]
            assert o_np == b_np
            o_pos += 1; b_pos += 1
            for pi in range(o_np):
                o_pos, b_pos = check_str_meta(o_pos, b_pos, f"chara={ci} pose={pi}")
            o_nv, b_nv = orig_data[o_pos], built_data[b_pos]
            assert o_nv == b_nv
            o_pos += 1; b_pos += 1
            for vi in range(o_nv):
                o_pos, b_pos = check_str_meta(o_pos, b_pos, f"chara={ci} voice={vi}")
        assert o_pos == len(orig_data) and b_pos == len(built_data)
    elif path == "_Data/Talk/SweetSelect/SweetSelect.dat":
        assert orig_data[0] == built_data[0]
        o_pos = b_pos = 1
        for i in range(orig_data[0]):
            assert built_data[b_pos:b_pos + 14] == orig_data[o_pos:o_pos + 14], f"{path}: room {i} meta mismatch"
            o_pos += 14; b_pos += 14
            ol, bl = orig_data[o_pos], built_data[b_pos]
            o_pos += 1; b_pos += 1
            check_str(o_pos, ol, b_pos, bl)
            o_pos += ol; b_pos += bl
            o_mc, b_mc = orig_data[o_pos], built_data[b_pos]
            assert o_mc == b_mc
            o_pos += 1; b_pos += 1
            for _ in range(o_mc):
                oml, bml = orig_data[o_pos], built_data[b_pos]
                o_pos += 1; b_pos += 1
                check_str(o_pos, oml, b_pos, bml)
                o_pos += oml; b_pos += bml
        assert o_pos == len(orig_data) and b_pos == len(built_data)
    elif path.startswith("_Data/Sweet/ASRWordData/WordData/WordData"):
        assert orig_data[0] == built_data[0]
        o_pos = b_pos = 1
        for i in range(orig_data[0]):
            ol, bl = orig_data[o_pos], built_data[b_pos]
            o_pos += 1; b_pos += 1
            check_str(o_pos, ol, b_pos, bl)
            o_pos += ol; b_pos += bl
            assert built_data[b_pos:b_pos + 2] == orig_data[o_pos:o_pos + 2], f"{path}: entry {i} flags mismatch"
            o_pos += 2; b_pos += 2
            o_rc, b_rc = orig_data[o_pos], built_data[b_pos]
            assert o_rc == b_rc, f"{path}: entry {i} reading count mismatch"
            o_pos += 1; b_pos += 1
            for ri in range(o_rc):
                orl, brl = orig_data[o_pos], built_data[b_pos]
                assert orl == brl, f"{path}: entry {i} reading {ri} length mismatch"
                o_pos += 1; b_pos += 1
                assert built_data[b_pos:b_pos + brl] == orig_data[o_pos:o_pos + orl], \
                    f"{path}: entry {i} microphone reading {ri} mismatch"
                o_pos += orl; b_pos += brl
            assert built_data[b_pos:b_pos + 3] == orig_data[o_pos:o_pos + 3], f"{path}: entry {i} trailer mismatch"
            o_pos += 3; b_pos += 3
        assert o_pos == len(orig_data) and b_pos == len(built_data)
    else:
        raise ValueError(f"unsupported table format: {path}")

    assert replaced == len(expected_repl), f"{path}: replaced {replaced} != expected {len(expected_repl)}"
    return replaced


# ---------------------------------------------------------------- Phase 7 ROM tests

def test_arm9_romdiff_writes_and_safety(built_env):
    orig_rom, built_rom, stats, out_dir = built_env.orig_rom, built_env.built_rom, built_env.stats, built_env.out_dir
    orig_arm9 = bytes(orig_rom.arm9)
    built_arm9 = bytes(built_rom.arm9)
    am = stats["arm9_meta"]
    writes = am["writes"]

    # Arena cap: Autoload Block #3 must stay within safe main-RAM budget.
    assert am["block3_len"] <= arm9_patch.MAX_BLOCK3_LEN
    assert am["remaining_heap"] >= arm9_patch.MIN_MAIN_HEAP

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


def test_arm7_font_header_banner_and_system_regions(built_env):
    orig_bytes, built_bytes = built_env.orig_bytes, built_env.built_bytes
    orig_rom, built_rom = built_env.orig_rom, built_env.built_rom

    verify_system_regions(orig_bytes, built_bytes, orig_rom, built_rom)

    orig_fmap = extract.walk_files(orig_rom)
    built_fmap = extract.walk_files(built_rom)
    orig_nftr = bytes(orig_rom.files[orig_fmap["_Data/font/font.NFTR"]])
    built_nftr = bytes(built_rom.files[built_fmap["_Data/font/font.NFTR"]])
    verify_font_nftr(orig_nftr, built_nftr)


def test_nitrofs_leaf_allowlist_and_lockstep_records(built_env):
    orig_rom, built_rom, stats = built_env.orig_rom, built_env.built_rom, built_env.stats
    orig_fmap = extract.walk_files(orig_rom)
    built_fmap = extract.walk_files(built_rom)
    assert orig_fmap == built_fmap
    assert len(orig_fmap) == 12756

    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")

    # 1. Expected table replacements from source JSON + lockstep verification of all 40 tables.
    expected_table_repl: dict[str, dict[int, bytes]] = {}
    for jpath in sorted((ROOT / "script" / "tables").glob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        src = doc["source"]
        repl = {}
        for e in doc["entries"]:
            b = insert.encode_entry(e, en_tbl, marker=False, qa_map={})
            if b is not None:
                repl[e["offset"]] = b
        expected_table_repl[src] = repl

    assert len(expected_table_repl) == 40
    expected_tables = {src for src, r in expected_table_repl.items() if r}
    assert len(expected_tables) == 39 == stats["tables_written"]
    assert "_Data/Gallery/SetGalleryData.dat" not in expected_tables
    assert stats["table_counts"] == {src: len(r) for src, r in expected_table_repl.items() if r}

    total_table_replaced = 0
    for src, repl in sorted(expected_table_repl.items()):
        orig_data = bytes(orig_rom.files[orig_fmap[src]])
        built_data = bytes(built_rom.files[built_fmap[src]])
        n_rep = verify_rebuilt_table(src, orig_data, built_data, repl)
        assert n_rep == stats["table_counts"].get(src, 0)
        total_table_replaced += n_rep
    assert total_table_replaced == 1974 == stats["table_entries"]

    # 2. Expected script + ECG replacements from source JSON + lockstep verification of all 3,104 scripts.
    ecg = sweet_ecg.replacements(ROOT / "script")
    assert len(ecg) == 218
    expected_script_repl: dict[str, dict[int, bytes]] = {}
    for jpath in sorted((ROOT / "script" / "script").rglob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        src = doc["source"]
        repl = dict(ecg.get(src, {}))
        for e in doc["entries"]:
            b = insert.encode_entry(e, en_tbl, marker=False, qa_map={})
            if b is not None:
                assert e["offset"] not in repl
                repl[e["offset"]] = b
        expected_script_repl[src] = repl

    assert len(expected_script_repl) == 3104
    expected_scripts = {src for src, r in expected_script_repl.items() if r}
    assert len(expected_scripts) == 2959 == stats["scripts_written"]
    assert stats["script_counts"] == {src: len(r) for src, r in expected_script_repl.items() if r}

    total_script_replaced = 0
    for src, repl in sorted(expected_script_repl.items()):
        orig_data = bytes(orig_rom.files[orig_fmap[src]])
        built_data = bytes(built_rom.files[built_fmap[src]])
        n_rep = verify_rebuilt_script(src, orig_data, built_data, repl)
        assert n_rep == stats["script_counts"].get(src, 0)
        total_script_replaced += n_rep
    assert total_script_replaced == 73919 == stats["script_entries"]

    # 3. Expected graphics + full NitroFS changed-file allowlist.
    expected_gfx = {}
    for man in sorted(gfx.OUT_DIR.glob("*/manifest.tsv")):
        for line in man.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            src, name = line.split("\t")
            png = man.parent / name
            for part in gfx.graphic_parts(src):
                expected_gfx[part] = (src, png)
    assert len(expected_gfx) == 235 == stats["gfx_written"]

    expected_all = {"_Data/font/font.NFTR"} | expected_tables | expected_scripts | set(expected_gfx)
    changed = {
        path for path, fid in orig_fmap.items()
        if bytes(orig_rom.files[fid]) != bytes(built_rom.files[fid])
    }
    assert changed == expected_all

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


def test_whole_region_jp_left_and_ecg_cells(built_env):
    """Independent whole-region jp_left.py scan (default & --kanji-runs --min 2) + separate ECG cell check."""
    built_bytes = built_env.built_bytes
    built_rom = built_env.built_rom
    out_dir = built_env.out_dir
    built_path = built_env.built_path
    am = built_env.stats["arm9_meta"]

    fmap = extract.walk_files(built_rom)
    fat_off = struct.unpack_from("<I", built_bytes, 0x48)[0]

    def fat_range(fid):
        return struct.unpack_from("<II", built_bytes, fat_off + 8 * fid)

    # 1. Collect exact verified JP-keep fields from the built ROM:
    #    - 130 SetGalleryData.dat non-displayed developer CG comments
    #    - 722 WordData00..09.dat microphone ASR katakana readings
    verified_fields: list[tuple[int, int, str]] = []

    gal_s, gal_e = fat_range(fmap["_Data/Gallery/SetGalleryData.dat"])
    gal_data = built_bytes[gal_s:gal_e]
    pos = 1
    for i in range(gal_data[0]):
        pos += 17
        ln = gal_data[pos]
        pos += 1
        verified_fields.append((gal_s + pos, gal_s + pos + ln, f"SetGalleryData[{i}]"))
        pos += ln
    assert pos == len(gal_data)

    for wp in sorted(p for p in fmap if p.startswith("_Data/Sweet/ASRWordData/WordData/WordData")):
        ws, we = fat_range(fmap[wp])
        wdata = built_bytes[ws:we]
        pos = 1
        for i in range(wdata[0]):
            ln = wdata[pos]; pos += 1 + ln
            pos += 2  # flags
            rc = wdata[pos]; pos += 1
            for ri in range(rc):
                rl = wdata[pos]; pos += 1
                verified_fields.append((ws + pos, ws + pos + rl, f"{Path(wp).stem}[{i}].reading[{ri}]"))
                pos += rl
            pos += 3  # trailer
        assert pos == len(wdata)

    assert len(verified_fields) == 130 + 722
    verified_fields.sort()
    field_starts = [f[0] for f in verified_fields]

    def enclosing_field(s: int, e: int) -> str | None:
        idx = bisect.bisect_right(field_starts, s) - 1
        if idx >= 0:
            flo, fhi, lbl = verified_fields[idx]
            if flo <= s and e <= fhi:
                return lbl
        return None

    # 2. Whole-region scan ranges: all 3,104 scripts, all 40 tables, and live relocated ARM9 Block #3 strings.
    script_paths = [p for p in sorted(fmap) if p.startswith("_Data/Script/") and p.endswith(".dat")]
    table_paths = [json.loads(p.read_text(encoding="utf-8"))["source"]
                   for p in sorted((ROOT / "script" / "tables").glob("*.json"))]
    assert len(script_paths) == 3104 and len(table_paths) == 40

    a9_rom_off = struct.unpack_from("<I", built_bytes, 0x20)[0]
    a9_size = struct.unpack_from("<I", built_bytes, 0x2C)[0]
    hooks_aligned = (am["hooks_len"] + 3) & ~3
    b3_str_lo = a9_rom_off + arm9_patch.ORIG_AL_TABLE_OFF + hooks_aligned
    b3_str_hi = a9_rom_off + a9_size - 36  # excludes 3-entry autoload table at end of arm9
    assert b3_str_lo < b3_str_hi

    scan_ranges = [fat_range(fmap[p]) for p in script_paths + table_paths] + [(b3_str_lo, b3_str_hi)]

    # Scan every byte of every region with jp_left.scan (--kanji-runs --min 2 and default min=4 text_like)
    # and require every single hit to lie strictly inside one of the 852 exact verified fields.
    known_lines = []
    gal_hits = 0
    asr_hits = 0
    default_hits = 0
    for lo, hi in scan_ranges:
        for s, e in jp_left.scan(built_bytes, jp_left.sjis_char, lo, hi, 2):
            lbl = enclosing_field(s, e)
            assert lbl is not None, (
                f"unexplained JP run at ROM {s:#08x}..{e:#08x}: "
                f"{built_bytes[s:e].decode('shift_jis', 'replace')!r}"
            )
            if lbl.startswith("SetGalleryData"):
                gal_hits += 1
            else:
                asr_hits += 1
            known_lines.append(f"0x{s:08X} # {lbl}\n")
        for s, e in jp_left.scan(built_bytes, jp_left.sjis_char, lo, hi, 4):
            if jp_left.text_like(built_bytes[s:e].decode("shift_jis", "replace")):
                assert enclosing_field(s, e) is not None
                default_hits += 1

    assert gal_hits == 173
    assert asr_hits == 787
    assert gal_hits + asr_hits == 960
    assert default_hits == 767

    # Also exercise jp_left.main CLI end-to-end on the built ROM file for both modes.
    ranges_file = out_dir / "jp_left_ranges.txt"
    ranges_file.write_text(
        "".join(f"{lo:X}-{hi - 1:X}\n" for lo, hi in scan_ranges if hi > lo),
        encoding="utf-8", newline="\n",
    )
    known_file = out_dir / "jp_left_known.txt"
    known_file.write_text("".join(known_lines), encoding="utf-8", newline="\n")

    assert jp_left.main([
        str(built_path), "--sjis", "--ranges", str(ranges_file), "--known", str(known_file),
    ]) == 0
    assert jp_left.main([
        str(built_path), "--sjis", "--kanji-runs", "--min", "2",
        "--ranges", str(ranges_file), "--known", str(known_file),
    ]) == 0

    # 3. Separate Sweet ECG cell check: all 4,702 opcode-CC phrases use only valid English NCER cells.
    valid_ecg = set(sweet_ecg.EN_IDS.values())
    total_ecg = 0
    for path in script_paths:
        data = bytes(built_rom.files[fmap[path]])
        for sp in scriptfmt.parse_file(path, data, include_ecg=True):
            if sp["kind"] == "sweet_ecg":
                raw = data[sp["offset"]:sp["offset"] + sp["length"]]
                assert all(b in valid_ecg for b in raw), f"invalid ECG cell in {path}@{sp['offset']:#x}"
                total_ecg += 1
    assert total_ecg == sweet_ecg.COUNT == 4702


def test_verification_catches_tampering(built_env):
    """Mutation regression tests proving our Phase 7 checks fail on unintended changes."""
    orig_bytes, built_bytes = built_env.orig_bytes, built_env.built_bytes
    orig_rom, built_rom = built_env.orig_rom, built_env.built_rom
    fmap = extract.walk_files(orig_rom)
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")

    # 1. Flip first metadata byte in built BGList.dat at offset 0x14 (0 -> 1).
    bg_path = "_Data/Book/ListData/BGList.dat"
    bg_doc = json.loads((ROOT / "script" / "tables" / "BGList.json").read_text(encoding="utf-8"))
    bg_repl = {e["offset"]: en_tbl.encode(e["en"]) for e in bg_doc["entries"] if e.get("en")}
    bg_orig = bytes(orig_rom.files[fmap[bg_path]])
    bg_built = bytearray(built_rom.files[fmap[bg_path]])
    bg_built[0x14] ^= 1
    with pytest.raises(AssertionError, match="post-meta mismatch"):
        verify_rebuilt_table(bg_path, bg_orig, bytes(bg_built), bg_repl)

    # 2. Flip a microphone reading byte inside WordData00.dat.
    wd_path = "_Data/Sweet/ASRWordData/WordData/WordData00.dat"
    wd_doc = json.loads((ROOT / "script" / "tables" / "WordData00.json").read_text(encoding="utf-8"))
    wd_repl = {e["offset"]: en_tbl.encode(e["en"]) for e in wd_doc["entries"] if e.get("en")}
    wd_orig = bytes(orig_rom.files[fmap[wd_path]])
    wd_built = bytearray(built_rom.files[fmap[wd_path]])
    first_disp_len = wd_built[1]
    first_reading_byte_off = 1 + 1 + first_disp_len + 2 + 1 + 1
    wd_built[first_reading_byte_off] ^= 1
    with pytest.raises(AssertionError, match="microphone reading"):
        verify_rebuilt_table(wd_path, wd_orig, bytes(wd_built), wd_repl)

    # 3. Flip a translated payload byte in BGList.dat.
    bg_bad_txt = bytearray(built_rom.files[fmap[bg_path]])
    bg_bad_txt[2] ^= 1
    with pytest.raises(AssertionError, match="does not match source translation"):
        verify_rebuilt_table(bg_path, bg_orig, bytes(bg_bad_txt), bg_repl)

    # 4. Flip a surrounding instruction byte in a built script.
    sc_path = "_Data/Script/Logue/Chapter00/00_0_000.dat"
    sc_doc = json.loads((ROOT / "script" / "script" / "Logue" / "Chapter00" / "00_0_000.json").read_text(encoding="utf-8"))
    sc_repl = {e["offset"]: en_tbl.encode(e["en"]) for e in sc_doc["entries"] if e.get("en")}
    sc_orig = bytes(orig_rom.files[fmap[sc_path]])
    sc_built = bytearray(built_rom.files[fmap[sc_path]])
    sc_built[3] ^= 1  # argument byte of first fixed opcode before first text span
    with pytest.raises(AssertionError, match="surrounding instruction bytes"):
        verify_rebuilt_script(sc_path, sc_orig, bytes(sc_built), sc_repl)

    # 5. Unapplied replacement offset in repackers must raise AssertionError.
    with pytest.raises(AssertionError, match="unapplied table replacement"):
        insert.repack_table_file(bg_path, bg_orig, {0xFFFF: b"bad"})
    with pytest.raises(AssertionError, match="unapplied script replacement"):
        insert.repack_script_file(sc_path, sc_orig, {0xFFFF: b"bad"})

    # 6. Flip 1 bit at protected NFTR offsets 0x68B (right after ASCII glyphs) and 0x1D87E (HDWC header).
    orig_nftr = bytes(orig_rom.files[fmap["_Data/font/font.NFTR"]])
    built_nftr = bytes(built_rom.files[fmap["_Data/font/font.NFTR"]])
    for bad_off in (0x68B, 0x1D87E):
        mut = bytearray(built_nftr)
        mut[bad_off] ^= 1
        with pytest.raises(AssertionError, match="font.NFTR unexpected diffs"):
            verify_font_nftr(orig_nftr, bytes(mut))

    # 7. Flip 1 bit at DS banner +0x240 and in ARM9 post-data.
    ban_off = struct.unpack_from("<I", built_bytes, 0x68)[0]
    mut_rom = bytearray(built_bytes)
    mut_rom[ban_off + 0x240] ^= 1
    with pytest.raises(AssertionError, match="DS banner changed"):
        verify_system_regions(orig_bytes, bytes(mut_rom), orig_rom, built_rom)

    a9_off, a9_sz = struct.unpack_from("<I", built_bytes, 0x20)[0], struct.unpack_from("<I", built_bytes, 0x2C)[0]
    mut_rom2 = bytearray(built_bytes)
    mut_rom2[a9_off + a9_sz] ^= 1
    with pytest.raises(AssertionError, match="ARM9 post-data changed"):
        verify_system_regions(orig_bytes, bytes(mut_rom2), orig_rom, built_rom)


# ---------------------------------------------------------------- Unicorn ARM9 runtime verification

def _make_arm9_uc(built_arm9: bytes):
    """Map rebuilt ARM9 + crt0 autoload blocks (ITCM, DTCM, Block #3) into a Unicorn ARM emulator."""
    import faulthandler
    from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
    from unicorn.arm_const import UC_ARM_REG_SP

    uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    fh_on = faulthandler.is_enabled()
    if fh_on:
        faulthandler.disable()
    try:
        uc.mem_map(0x01FF8000, 0x8000)      # ITCM (32 KiB)
        uc.mem_map(0x02000000, 0x400000)    # Main RAM (4 MiB)
        uc.mem_map(0x027E0000, 0x4000)      # DTCM (16 KiB)
    finally:
        if fh_on:
            faulthandler.enable()

    al_start, al_end, al_data, _, _ = struct.unpack_from("<5I", built_arm9, arm9_patch.MODULE_PARAMS_OFF)
    static_end = al_data - arm9_patch.BASE
    uc.mem_write(arm9_patch.BASE, built_arm9[:static_end])

    # Replay crt0 do_autoload for all 3 autoload blocks (ITCM, DTCM, resident Block #3 at 0x0220E2A0).
    src_off = al_data - arm9_patch.BASE
    for tbl_addr in range(al_start, al_end, 12):
        dst, size, bss_sz = struct.unpack_from("<3I", built_arm9, tbl_addr - arm9_patch.BASE)
        uc.mem_write(dst, built_arm9[src_off:src_off + size])
        if bss_sz:
            uc.mem_write(dst + size, b"\x00" * bss_sz)
        src_off += size

    uc.reg_write(UC_ARM_REG_SP, 0x023E8000)
    return uc


def _run_typewriter(uc, encoded: bytes, msg_win: int = 0x023C0000) -> list[bytes]:
    """Run rebuilt ARM9 CMsgWindow typewriter (0x02053CFC + hook_typewriter_char) to completion."""
    from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_SP

    sentinel = 0x023F0000
    uc.mem_write(msg_win, b"\x00" * 0x900)
    uc.mem_write(msg_win + 4, encoded + b"\x00")
    uc.mem_write(msg_win + 0x65C, struct.pack("<I", len(encoded)))  # total_len
    uc.mem_write(msg_win + 0x668, struct.pack("<I", 0))             # src_pos
    uc.mem_write(msg_win + 0x8C7, bytes([1, 0]))                    # line_count=1, line_buf_pos=0

    for _ in range(len(encoded) + 16):
        src_pos = struct.unpack("<I", uc.mem_read(msg_win + 0x668, 4))[0]
        if src_pos >= len(encoded):
            break
        uc.reg_write(UC_ARM_REG_SP, 0x023E8000)
        uc.reg_write(UC_ARM_REG_R0, msg_win)
        uc.reg_write(UC_ARM_REG_LR, sentinel)
        uc.emu_start(0x02053CFC, sentinel, count=20000)

    assert struct.unpack("<I", uc.mem_read(msg_win + 0x668, 4))[0] == len(encoded)
    line_cnt = uc.mem_read(msg_win + 0x8C7, 1)[0]
    bufs = []
    for i in range(line_cnt):
        buf = bytes(uc.mem_read(msg_win + 0x697 + i * 0x38, 0x38))
        bufs.append(buf)
    return bufs


def test_arm9_var_expand_chapter2_tune_runtime(built_env):
    """Execute rebuilt ARM9 0x02054594 + 0x02012644 + 0x02053CFC on the shipped Chapter 2 tune line."""
    from unicorn import UC_HOOK_CODE
    from unicorn.arm_const import (
        UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
        UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_SP,
    )

    built_arm9 = bytes(built_env.built_rom.arm9)
    fmap = extract.walk_files(built_env.built_rom)
    sc_path = "_Data/Script/ScriptCharaData/Chapter02/00/08_3_035.dat"
    sc_data = bytes(built_env.built_rom.files[fmap[sc_path]])
    spans = scriptfmt.parse_file(sc_path, sc_data)
    tune_sp = next(sp for sp in spans if sp["kind"] == "msg" and sp["cmd"] == 16)
    tune_bytes = sc_data[tune_sp["offset"]:tune_sp["offset"] + tune_sp["length"]]

    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")
    assert tune_bytes == en_tbl.encode(
        "{var:0115}, {var:0116}, {var:0117}, {var:0118},{br}{var:0119}, {var:011A}, {var:011B}, {var:011C}."
    )

    uc = _make_arm9_uc(built_arm9)
    var_vals: dict[int, int] = {}

    def on_get_var(emu, addr, size, user_data):
        vid = emu.reg_read(UC_ARM_REG_R0) & 0xFFFF
        emu.reg_write(UC_ARM_REG_R0, var_vals[vid])
        emu.reg_write(UC_ARM_REG_PC, emu.reg_read(UC_ARM_REG_LR))

    uc.hook_add(UC_HOOK_CODE, on_get_var, begin=0x0206C528, end=0x0206C528)
    sentinel = 0x023F0000
    src_addr, dst_addr = 0x023B0000, 0x023B0400

    cases = [
        [1, 2, 3, 4, 5, 6, 7, 8],
        [11, 12, 13, 14, 15, 16, 17, 18],
        [0, 9, 10, 99, 100, 1234, 99999, 7],
    ]
    for vals in cases:
        var_vals.clear()
        for idx, v in enumerate(vals):
            var_vals[0x15 + idx] = v
        uc.mem_write(src_addr, tune_bytes + b"\x00")
        uc.mem_write(dst_addr, b"\xAA" * 0x230)
        uc.reg_write(UC_ARM_REG_SP, 0x023E8000)
        uc.reg_write(UC_ARM_REG_R0, 0x023C0000)
        uc.reg_write(UC_ARM_REG_R1, src_addr)
        uc.reg_write(UC_ARM_REG_R2, dst_addr)
        uc.reg_write(UC_ARM_REG_R3, len(tune_bytes))
        uc.reg_write(UC_ARM_REG_LR, sentinel)
        uc.emu_start(0x02054594, sentinel, count=50000)

        want = (
            f"{vals[0]}, {vals[1]}, {vals[2]}, {vals[3]},".encode("ascii")
            + b"\x1b\x01"
            + f"{vals[4]}, {vals[5]}, {vals[6]}, {vals[7]}.".encode("ascii")
        )
        got = bytes(uc.mem_read(dst_addr, len(want) + 1))
        assert got == want + b"\x00", f"expanded mismatch for {vals}: got={got!r}, want={want + b'\\x00'!r}"

        # Game's strlen at 0x02012644 must return the full message length (no embedded NUL truncation).
        uc.reg_write(UC_ARM_REG_SP, 0x023E8000)
        uc.reg_write(UC_ARM_REG_R0, dst_addr)
        uc.reg_write(UC_ARM_REG_LR, sentinel)
        uc.emu_start(0x02012644, sentinel, count=5000)
        assert uc.reg_read(UC_ARM_REG_R0) == len(want)

        # Feed expanded bytes through the rebuilt typewriter and assert all 8 numbers + punctuation + {br} arrive.
        bufs = _run_typewriter(uc, want)
        assert len(bufs) == 2
        line0 = bufs[0].split(b"\x00", 1)[0]
        line1 = bufs[1].split(b"\x00", 1)[0]
        assert line0 == f"{vals[0]}, {vals[1]}, {vals[2]}, {vals[3]},".encode("ascii") + b"\x1b\x01"
        assert line1 == f"{vals[4]}, {vals[5]}, {vals[6]}, {vals[7]}.".encode("ascii")


def test_arm9_typewriter_line_buffer_boundaries_runtime(built_env):
    """Verify rebuilt typewriter 0x02053CFC preserves trailing NUL on Chapter 8 and max-boundary lines."""
    built_arm9 = bytes(built_env.built_rom.arm9)
    fmap = extract.walk_files(built_env.built_rom)
    uc = _make_arm9_uc(built_arm9)

    # 1. Shipped Chapter 8 line s:ScriptCharaData/Chapter08/99/00_0_004:05EC
    ch8_path = "_Data/Script/ScriptCharaData/Chapter08/99/00_0_004.dat"
    ch8_data = bytes(built_env.built_rom.files[fmap[ch8_path]])
    ch8_sp = next(sp for sp in scriptfmt.parse_file(ch8_path, ch8_data) if sp["kind"] == "msg" and sp["cmd"] == 105)
    ch8_bytes = ch8_data[ch8_sp["offset"]:ch8_sp["offset"] + ch8_sp["length"]]
    bufs = _run_typewriter(uc, ch8_bytes)
    assert len(bufs) == 2
    assert bufs[0][0x37] == 0 and bufs[1][0x37] == 0
    assert bufs[0].split(b"\x00", 1)[0] == b"I... said... you're... cut... and more...\x1b\x01"
    assert bufs[1].split(b"\x00", 1)[0] == b"beautiful... than any fire... work...!"

    # 2. Exact maximum stored boundary: 53B + 2B {br} = 55B in buffer 0, 55B in buffer 1 (both NUL-terminated at +0x37)
    max_msg = (b"a" * 53) + b"\x1b\x01" + (b"b" * 55)
    bufs = _run_typewriter(uc, max_msg)
    assert len(bufs) == 2
    assert bufs[0] == (b"a" * 53) + b"\x1b\x01\x00"
    assert bufs[1] == (b"b" * 55) + b"\x00"

    # 3. Novel max single-line boundary: 55 lowercase 'i' chars all stored cleanly with trailing NUL
    bufs = _run_typewriter(uc, b"i" * 55)
    assert len(bufs) == 1
    assert bufs[0] == (b"i" * 55) + b"\x00"
