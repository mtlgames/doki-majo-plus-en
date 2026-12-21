"""arm9_patch.py: Assemble asm/hooks.asm and patch arm9.bin with Autoload Block #3 + hooks + relocated .rodata strings.

Memory layout (docs/re/rom_map.md):
  - Original arm9.bin: 0x02000000..0x0217C238 (len 0x17C238)
    - Autoload data (ITCM 0x1520 + DTCM 0x60): 0x0217ACA0..0x0217C220
    - Autoload table (2 entries x 12B):        0x0217C220..0x0217C238
    - Static BSS zeroed by crt0:               0x0217ACA0..0x0220E2A0 (moduleParams+0x0C..+0x10)
    - OS_GetInitArenaLo(OS_ARENA_MAIN):        literal at 0x02006030 = 0x0220E2A0
  - Patched arm9.bin:
    - Autoload Block #3 payload (hooks + relocated strings, 32-byte aligned) inserted at 0x0217C220,
      copied by crt0 do_autoload to Main RAM 0x0220E2A0 (bss=0), with I/D cache flushed.
    - 3-entry autoload table placed at 0x0217C220 + len(block3).
    - moduleParams+0x00/+0x04 updated to new table; moduleParams+0x10 KEPT at 0x0220E2A0 so crt0
      static-BSS zeroing stops right before Block #3.
    - [0x02006030] bumped to 0x0220E2A0 + len(block3) to reserve Block #3 from the Main RAM heap.
"""
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMIPS = ROOT / "tools" / "armips" / "armips.exe"
HOOKS_ASM = ROOT / "asm" / "hooks.asm"

BASE = 0x02000000
BLOCK3_RAM = 0x0220E2A0
ORIG_ARM9_LEN = 0x17C238
ORIG_AL_TABLE_OFF = 0x17C220
MODULE_PARAMS_OFF = 0x0BA0
ARENA_LO_LIT_OFF = 0x006030
ARENA_HI_LIT_OFF = 0x005F84
ARENA_HI_MAIN = 0x023E0000
# Original main arena is 0x0220E2A0..0x023E0000 (0x1D1D60 B ≈ 1.82 MiB), handed whole to
# NNS_FndCreateExpHeap at 0x0207B3AC for FS tables, audio streams, and runtime scene assets.
# Cap Block #3 at 64 KiB so at least 1.75 MiB (>= 96.5% of the original heap) remains free.
MIN_MAIN_HEAP = 0x1C0000
MAX_BLOCK3_LEN = 0x10000


def _arm_b(src: int, dst: int, link: bool = False) -> bytes:
    """Encode unconditional ARM B or BL from src to dst."""
    delta = dst - (src + 8)
    assert delta % 4 == 0, f"unaligned branch {src:#x} -> {dst:#x}"
    imm = delta >> 2
    assert -(1 << 23) <= imm < (1 << 23), f"branch out of range: {src:#x} -> {dst:#x}"
    op = 0xEB000000 if link else 0xEA000000
    return struct.pack("<I", op | (imm & 0x00FFFFFF))


NOP = struct.pack("<I", 0xE1A00000)  # mov r0, r0


def assemble_hooks() -> tuple[bytes, dict[str, int]]:
    """Assemble asm/hooks.asm via armips and return (binary_bytes, symbol_map)."""
    if not ARMIPS.is_file():
        raise FileNotFoundError(f"missing armips at {ARMIPS}")
    with tempfile.TemporaryDirectory(prefix="dokimajo_asm_") as td:
        td_path = Path(td)
        out_bin = td_path / "hooks.bin"
        sym_file = td_path / "hooks.sym"
        cmd = [
            str(ARMIPS),
            "-erroronwarning",
            "-strequ", "OUT_BIN", str(out_bin),
            "-sym", str(sym_file),
            str(HOOKS_ASM),
        ]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(f"armips failed:\n{r.stdout}\n{r.stderr}")
        blob = out_bin.read_bytes()
        syms = {}
        for line in sym_file.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split()
            if len(parts) == 2 and not parts[1].startswith("@@"):
                syms[parts[1].lower()] = int(parts[0], 16)
        return blob, syms


def _patch_at(arm9: bytearray, orig: bytes, addr: int, expected_hex: str, new_bytes: bytes, label: str, writes: list):
    off = addr - BASE
    exp = bytes.fromhex(expected_hex)
    assert len(exp) == len(new_bytes), f"{label}: length mismatch {len(exp)} != {len(new_bytes)}"
    actual = orig[off:off + len(exp)]
    assert actual == exp, f"{label} @ {addr:#010x}: expected {expected_hex}, got {actual.hex()}"
    arm9[off:off + len(new_bytes)] = new_bytes
    writes.append((off, actual, new_bytes, label))


def format_writes(writes: list[tuple[int, bytes, bytes, str]]) -> str:
    """Format ARM9 write log lines for `tools/romdiff.py --writes`."""
    return "".join(f"{off:X} {orig.hex()} {new.hex()} {label}\n" for off, orig, new, label in writes)


def patch_arm9(
    orig_arm9: bytes,
    relocated_strings: list[tuple[int, list[int], bytes]],
    *,
    dot_step: int = 4,
) -> tuple[bytes, dict]:
    """Patch arm9.bin with hooks + relocated .rodata strings in Autoload Block #3.

    relocated_strings: list of (orig_addr, [ref_addrs...], encoded_bytes_without_nul)
    Returns (new_arm9_bytes, metadata_dict).
    """
    assert len(orig_arm9) == ORIG_ARM9_LEN, f"unexpected arm9 len {len(orig_arm9):#x}"
    al_start, al_end, al_data, bss_start, bss_end = struct.unpack_from("<5I", orig_arm9, MODULE_PARAMS_OFF)
    assert (al_start, al_end, bss_end) == (0x0217C220, 0x0217C238, BLOCK3_RAM), \
        f"unexpected moduleParams: {al_start:#x} {al_end:#x} {bss_end:#x}"
    assert struct.unpack_from("<I", orig_arm9, ARENA_LO_LIT_OFF)[0] == BLOCK3_RAM
    assert struct.unpack_from("<I", orig_arm9, ARENA_HI_LIT_OFF)[0] == ARENA_HI_MAIN

    hooks_blob, syms = assemble_hooks()
    required_syms = [
        "hook_typewriter_char",
        "hook_half_pixel_width",
        "hook_sl_from_r0_r2",
        "hook_init_dots_sb",
        "hook_xoff_center",
        "hook_end",
    ]
    for s in required_syms:
        assert s in syms, f"missing symbol {s} in asm/hooks.asm"
    assert len(hooks_blob) == syms["hook_end"] - BLOCK3_RAM

    # Build Autoload Block #3: [hooks_blob][relocated strings, 4-byte aligned]
    block3 = bytearray(hooks_blob)
    while len(block3) % 4:
        block3.append(0)

    arm9 = bytearray(orig_arm9[:ORIG_AL_TABLE_OFF])  # strip old 2-entry table; re-append 3-entry table at end
    writes = []
    repointed = {}
    for orig_addr, refs, payload in relocated_strings:
        assert b"\x00" not in payload, f"embedded NUL in relocated string for {orig_addr:#010x}"
        if 0x02162B7C <= orig_addr <= 0x02162BA0:
            assert len(payload) == 1, f"var digit {orig_addr:#010x} must be 1-byte ASCII, got {payload!r}"
        new_addr = BLOCK3_RAM + len(block3)
        block3.extend(payload)
        block3.append(0)
        while len(block3) % 4:
            block3.append(0)
        new_ptr_bytes = struct.pack("<I", new_addr)
        for ref_addr in refs:
            ref_off = ref_addr - BASE
            cur_bytes = orig_arm9[ref_off:ref_off + 4]
            cur_val = struct.unpack_from("<I", cur_bytes, 0)[0]
            assert cur_val == orig_addr, \
                f"ref {ref_addr:#010x} expected {orig_addr:#010x}, got {cur_val:#010x}"
            arm9[ref_off:ref_off + 4] = new_ptr_bytes
            writes.append((ref_off, cur_bytes, new_ptr_bytes, f"reloc_{orig_addr:08x}"))
        repointed[orig_addr] = new_addr

    # 32-byte align Block #3 for ARM9 cache line flushes and enforce main-RAM arena cap
    while len(block3) % 32:
        block3.append(0)
    new_arena_lo = BLOCK3_RAM + len(block3)
    remaining_heap = ARENA_HI_MAIN - new_arena_lo
    if len(block3) > MAX_BLOCK3_LEN or remaining_heap < MIN_MAIN_HEAP:
        raise ValueError(
            f"Autoload Block #3 ({len(block3):#x}B) exceeds safe limit {MAX_BLOCK3_LEN:#x}B "
            f"(arena {new_arena_lo:#010x}..{ARENA_HI_MAIN:#010x}, remaining heap {remaining_heap:#x}B < {MIN_MAIN_HEAP:#x}B)"
        )

    # Apply code hooks (asserting exact original bytes before patching)
    # First save-slot row, relative to r6. Allow Final Chapter, Day 99,
    # After School and a clear star on the same line.
    hook_spans = []
    def patch_hook(addr, old_hex, new_bytes, label):
        _patch_at(arm9, orig_arm9, addr, old_hex, new_bytes, label, writes)
        hook_spans.append((label, addr, addr + len(new_bytes)))

    for addr, old, new, label in (
        (0x020250B0, "0b0086e2", "070086e2", "chapter"),
        (0x020250D4, "3b0086e2", "4b0086e2", "day"),
        (0x020250F8, "771086e2", "6f1086e2", "time"),
        (0x0202512C, "9c0086e2", "ae0086e2", "star"),
    ):
        patch_hook(addr, old, bytes.fromhex(new), "save_slot_" + label)

    # 1. Dialogue typewriter 1-byte ASCII + pixel-width accumulator (0x02053FA0)
    #    Plus inline-icon +12px (0x02053EB8/0x02053EC4) and x1 scale in incremental draw (0x0205422C)
    #    and Novel wait-arrow X (0x02054558) since [sl+0x8CA/8CE/8D2] now hold exact pixel X!
    patch_hook(0x02053FA0, "c728dae5",
               _arm_b(0x02053FA0, syms["hook_typewriter_char"], link=False),
               "typewriter")
    patch_hook(0x02053EB8, "010081e2",
               struct.pack("<I", 0xE281000C), "icon_px_d2")  # add r0, r1, #12
    patch_hook(0x02053EC4, "010080e2",
               struct.pack("<I", 0xE280000C), "icon_px_ce")  # add r0, r0, #12
    patch_hook(0x0205422C, "0c00a0e3",
               struct.pack("<I", 0xE3A00001), "novel_incr_x_scale")  # mov r0, #1
    patch_hook(0x02054558, "0c00a0e3",
               struct.pack("<I", 0xE3A00001), "novel_cursor_x_scale")  # mov r0, #1
    # 2. {var:XXXX} decimal expansion at 0x02054594: relocated digits 0x02162B7C..0x02162BA0 are
    #    1-byte ASCII, so copy & advance by the exact digit/byte count (r0) instead of r0 << 1.
    patch_hook(0x02054654, "8060a0e1",
               struct.pack("<I", 0xE1A06000), "var_expand_byte_len")  # mov r6, r0

    # 3. Centered popup box half-width (0x02027E30..0x02027E38, 0x02027E44)
    #    add r0, r4, #0x2c; bl hook_half_pixel_width; mov r1, r0
    popup_patch = (
        struct.pack("<I", 0xE284002C)  # add r0, r4, #0x2c
        + _arm_b(0x02027E34, syms["hook_half_pixel_width"], link=True)
        + struct.pack("<I", 0xE1A01000)  # mov r1, r0
    )
    patch_hook(0x02027E30, "6c1094e50c00a0e3910002e0", popup_patch, "popup_center_1")
    patch_hook(0x02027E44, "2211a0e1", NOP, "popup_center_2")

    # 4. Free Sweet reset prompt half-width + animated dot step (0x02153828..0x02153834, 0x0215393C)
    sweet_patch = (
        struct.pack("<I", 0xE28D0008)  # add r0, sp, #8
        + _arm_b(0x0215382C, syms["hook_half_pixel_width"], link=True)
        + struct.pack("<I", 0xE1A05000)  # mov r5, r0
        + NOP
    )
    patch_hook(0x02153828, "a50f85e0c010a0e10600a0e3910005e0",
               sweet_patch, "sweet_reset_center")
    patch_hook(0x0215393C, "0ca08ae2",
               struct.pack("<I", 0xE28AA000 | (dot_step & 0xFF)), "sweet_reset_dots_step")

    # 5. Load / Save / Backup-Init animated dots X & step
    patch_hook(0x0202338C, "92a0a0e3",
               _arm_b(0x0202338C, syms["hook_sl_from_r0_r2"], link=True), "load_dots_x")
    patch_hook(0x020233D8, "0ca08ae2",
               struct.pack("<I", 0xE28AA000 | (dot_step & 0xFF)), "load_dots_step")
    patch_hook(0x0202362C, "92a0a0e3",
               _arm_b(0x0202362C, syms["hook_sl_from_r0_r2"], link=True), "save_dots_x")
    patch_hook(0x02023678, "0ca08ae2",
               struct.pack("<I", 0xE28AA000 | (dot_step & 0xFF)), "save_dots_step")
    patch_hook(0x020284BC, "ce90a0e3",
               _arm_b(0x020284BC, syms["hook_init_dots_sb"], link=True), "init_dots_x")
    patch_hook(0x02028500, "0c9089e2",
               struct.pack("<I", 0xE2899000 | (dot_step & 0xFF)), "init_dots_step")

    # 6. FreeBattleMember list left margin (x=125 -> 118, shadow x=126 -> 119) for +7px width (90px total)
    patch_hook(0x02085414, "7e00a0e3",
               struct.pack("<I", 0xE3A00077), "fb_list_shadow_x")
    patch_hook(0x02085430, "7d00a0e3",
               struct.pack("<I", 0xE3A00076), "fb_list_text_x")

    # 7. Speaker nameplate pixel-width centering (custom @ 0x0205F538, CharaName.dat @ 0x0205F584)
    #    Replaces Shift-JIS (strlen * 12) >> 2 with hook_half_pixel_width around nameplate center x=0x44.
    patch_hook(
        0x0205F538,
        "41ccfeeb0c10a0e3900101e02101a0e1",
        _arm_b(0x0205F538, syms["hook_half_pixel_width"], link=True) + NOP * 3,
        "nameplate_custom_center",
    )
    patch_hook(
        0x0205F584,
        "0c00a0e3",
        struct.pack("<I", 0xE5940000),  # ldr r0, [r4] (chara name string ptr)
        "nameplate_tbl_ptr",
    )
    patch_hook(
        0x0205F58C,
        "0430d4e5",
        _arm_b(0x0205F58C, syms["hook_half_pixel_width"], link=True),
        "nameplate_tbl_center",
    )
    patch_hook(
        0x0205F598,
        "830060e12001a0e1",
        NOP * 2,
        "nameplate_tbl_nop",
    )

    # 8. Center Free Sweet Reset Yes/No pills (0x02153884..0x02153888, 0x021538AC..0x021538B0)
    #    and Save/Load confirm/done prompts using NNS_G2D_HORIZONTALORIGIN_CENTER (0x211 = r + 0x210).
    patch_hook(
        0x02153884,
        "826f80e23e00a0e3",
        struct.pack("<2I", 0xE2806F84, 0xE3A0004A),  # add r6, r0, #0x210; mov r0, #0x4A
        "sweet_reset_yes_center",
    )
    patch_hook(
        0x021538AC,
        "826f80e2a400a0e3",
        struct.pack("<2I", 0xE2806F84, 0xE3A000B6),  # add r6, r0, #0x210; mov r0, #0xB6
        "sweet_reset_no_center",
    )
    for addr, old_hex, label in (
        (0x020231A8, "82cf83e22c00a0e3", "save_prompt1_center"),
        (0x02023320, "82cf83e22c00a0e3", "load_prompt_center"),
        (0x0202340C, "82cf83e24400a0e3", "load_done_center"),
        (0x020235C0, "82cf83e22c00a0e3", "save_prompt2_center"),
        (0x020236AC, "82cf83e24400a0e3", "save_done_center"),
    ):
        patch_hook(
            addr,
            old_hex,
            struct.pack("<2I", 0xE283CF84, 0xE3A00080),  # add ip, r3, #0x210; mov r0, #0x80
            label,
        )

    # 9. Center Extra Mode Lulu speech bubble text (0x02069834, 0x02069874, 0x020698A0) around x=0xA2 (162)
    patch_hook(0x02069834, "5d0089e2", struct.pack("<I", 0xE28900A1), "extra_bubble_outline_x")
    patch_hook(0x02069874, "5e00a0e3", struct.pack("<I", 0xE3A000A2), "extra_bubble_fill_x")
    patch_hook(0x020698A0, "09020000", struct.pack("<I", 0x00000211), "extra_bubble_center_flag")

    # 10. DayInfo banners:
    #     - 0x0202B754: keep is_after_school=0 so After School draws 2 sprites ("After" + "School") and skips slot 3.
    #     - 0x0215ACF4: move Slot 2 ("Day") X from 94 -> 107 (exact center of JP 日目 = (94+121)/2).
    #     - 0x0215ACE0: swap AM/PM cell order [20,21,0, 20,24,0] -> [21,20,0, 24,20,0] so A/P draw in Slot 4
    #       and shared M draws in Slot 5, centering AM/PM on the JP 午前/午後 midpoint (185.5).
    patch_hook(0x0202B754, "0100a003", struct.pack("<I", 0xE3A00000), "dayinfo_after_school_2cell")
    patch_hook(0x0215ACF4, "5e000000", struct.pack("<I", 107), "dayinfo_day_x")
    patch_hook(0x0215ACE0, "141500141800", bytes.fromhex("151400181400"), "dayinfo_ampm_order")

    # 11. VWF centering for {xoff:XX} lines in Novel & Dialogue modes (0x020542F0 -> hook_xoff_center)
    patch_hook(0x020542F0, "0b0040e2",
               _arm_b(0x020542F0, syms["hook_xoff_center"], link=False),
               "xoff_vwf_center")

    # Append Block #3 payload, then the updated 3-entry autoload table
    new_table_off = ORIG_AL_TABLE_OFF + len(block3)
    orig_entries = orig_arm9[ORIG_AL_TABLE_OFF:ORIG_AL_TABLE_OFF + 24]
    entry3 = struct.pack("<3I", BLOCK3_RAM, len(block3), 0)
    tail = bytes(block3) + orig_entries + entry3
    arm9.extend(tail)
    orig_tail = orig_arm9[ORIG_AL_TABLE_OFF:].ljust(len(tail), b"\xff")
    writes.append((ORIG_AL_TABLE_OFF, orig_tail, tail, "autoload_block3_and_table"))

    # Update moduleParams autoload_list_start/end (keep bss_end = BLOCK3_RAM!)
    new_mp = struct.pack("<2I", BASE + new_table_off, BASE + new_table_off + 36)
    writes.append((MODULE_PARAMS_OFF, orig_arm9[MODULE_PARAMS_OFF:MODULE_PARAMS_OFF + 8], new_mp, "module_params_autoload"))
    arm9[MODULE_PARAMS_OFF:MODULE_PARAMS_OFF + 8] = new_mp
    # Bump OS_GetInitArenaLo(OS_ARENA_MAIN) literal past Block #3
    new_arena_bytes = struct.pack("<I", new_arena_lo)
    writes.append((ARENA_LO_LIT_OFF, orig_arm9[ARENA_LO_LIT_OFF:ARENA_LO_LIT_OFF + 4], new_arena_bytes, "arena_lo_lit"))
    arm9[ARENA_LO_LIT_OFF:ARENA_LO_LIT_OFF + 4] = new_arena_bytes

    meta = {
        "hooks_len": len(hooks_blob),
        "block3_ram": BLOCK3_RAM,
        "block3_len": len(block3),
        "new_arena_lo": new_arena_lo,
        "remaining_heap": remaining_heap,
        "repointed": repointed,
        "syms": syms,
        "writes": writes,
        "hook_spans": hook_spans,
    }
    return bytes(arm9), meta
