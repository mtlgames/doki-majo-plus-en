"""Phase 5 engine spike tests: proportional NFTR font, ARM9 hooks/autoload Block #3, and script/table repackers."""
import struct
import sys
from pathlib import Path

import pytest
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import arm9_patch  # noqa: E402
import extract  # noqa: E402
import font_nftr  # noqa: E402
import insert  # noqa: E402
import scriptfmt  # noqa: E402


@pytest.fixture(scope="module")
def rom_env():
    rom, raw = extract.load_rom()
    fmap = extract.walk_files(rom)
    return rom, fmap


def test_font_nftr_metrics_and_patch(rom_env):
    rom, fmap = rom_env
    orig = rom.files[fmap["_Data/font/font.NFTR"]]
    patched = font_nftr.patch_nftr(orig)
    assert len(patched) == len(orig)
    # Only ASCII glyphs 0..94 in CGLP and CWDH change; header & CMAP stay intact.
    assert patched[:0x3C] == orig[:0x3C]
    assert patched[0x22BDC:] == orig[0x22BDC:]
    widths = font_nftr.width_table()
    assert len(widths) == 95
    assert widths["i"] < widths["a"] < widths["M"]
    assert widths[" "] == 3


def test_arm9_hooks_and_autoload_block3(rom_env):
    rom, _ = rom_env
    orig_arm9 = bytes(rom.arm9)
    blob, syms = arm9_patch.assemble_hooks()
    assert len(blob) % 32 == 0
    # Disassemble the code portion (before .pool) with Capstone to confirm valid ARMv5TE
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    code_end = syms.get(".pool", syms["hook_end"]) - arm9_patch.BLOCK3_RAM
    insns = list(md.disasm(blob[:code_end], arm9_patch.BLOCK3_RAM))
    assert len(insns) == code_end // 4

    # Patch with a sample relocated string and verify Block #3 layout & arena-lo
    reloc = [(0x0215F078, [0x02021920], b"Yes")]
    new_arm9, meta = arm9_patch.patch_arm9(orig_arm9, reloc)
    assert meta["block3_ram"] == 0x0220E2A0
    assert meta["block3_len"] % 32 == 0
    assert meta["new_arena_lo"] == 0x0220E2A0 + meta["block3_len"]
    # moduleParams+0x10 (static_bss_end) MUST stay 0x0220E2A0 so crt0 BSS zeroing does not wipe Block #3
    al_start, al_end, al_data, bss_start, bss_end = struct.unpack_from("<5I", new_arm9, arm9_patch.MODULE_PARAMS_OFF)
    assert bss_end == 0x0220E2A0
    assert al_end - al_start == 36  # 3 autoload entries
    # OS_GetInitArenaLo(OS_ARENA_MAIN) bumped past Block #3
    assert struct.unpack_from("<I", new_arm9, arm9_patch.ARENA_LO_LIT_OFF)[0] == meta["new_arena_lo"]
    # Literal pool reference repointed into Block #3
    new_ptr = struct.unpack_from("<I", new_arm9, 0x02021920 - arm9_patch.BASE)[0]
    assert new_ptr == meta["repointed"][0x0215F078]
    off_in_arm9 = arm9_patch.ORIG_AL_TABLE_OFF + (new_ptr - arm9_patch.BLOCK3_RAM)
    assert new_arm9[off_in_arm9:off_in_arm9 + 4] == b"Yes\x00"
    assert meta["block3_len"] <= arm9_patch.MAX_BLOCK3_LEN
    assert meta["remaining_heap"] >= arm9_patch.MIN_MAIN_HEAP

    # Oversized Block #3 must fail before exhausting the main RAM heap
    oversized = [(0x0215F078, [0x02021920], b"A" * arm9_patch.MAX_BLOCK3_LEN)]
    with pytest.raises(ValueError, match="Autoload Block #3"):
        arm9_patch.patch_arm9(orig_arm9, oversized)


def test_repack_all_tables_and_sample_scripts_identity(rom_env):
    import json
    rom, fmap = rom_env
    # Every one of the 40 tables repacked with its own original bytes must be byte-identical
    table_files = sorted((ROOT / "script" / "tables").glob("*.json"))
    assert len(table_files) == 40
    for jpath in table_files:
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        path = doc["source"]
        data = rom.files[fmap[path]]
        repl = {e["offset"]: data[e["offset"]:e["offset"] + e["length"]] for e in doc["entries"]}
        repacked = insert.repack_table_file(path, data, repl)
        assert repacked == data, f"identity repack mismatch on {path}"

    # Repack sample regular scripts (incl. msg, custom_name, choice, novel, msg_ex) and all 11 PackScripts
    samples = [p for p in sorted(fmap) if p.startswith("_Data/Script/Trial/PackScript")]
    samples += [
        "_Data/Script/Logue/Chapter00/00_0_000.dat",
        "_Data/Script/ScriptCharaData/Chapter01/00/01_2_000.dat",
        "_Data/Script/ScriptCharaData/Chapter01/89/01_3_000.dat",
        "_Data/Script/ScriptCharaData/Chapter09/07/00_0_000.dat",
        "_Data/Script/ScriptCharaData/Chapter02/24/01_2_000.dat",
    ]
    for path in samples:
        data = rom.files[fmap[path]]
        spans = scriptfmt.parse_file(path, data)
        repl = {sp["offset"]: data[sp["offset"]:sp["offset"] + sp["length"]] for sp in spans}
        repacked = insert.repack_script_file(path, data, repl)
        assert repacked == data, f"identity repack mismatch on {path}"
