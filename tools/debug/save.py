"""Doki Majo Plus (NDS) save editor (.dsv / raw 64 KiB flash).

Always starts from a real game-written base save (never zeros), edits System and/or Slot fields,
and updates every 32-bit byte-sum checksum (0x02079344). See tools/debug/save_layout.md.

Examples:
    python -X utf8 tools/debug/save.py work/saves/ch1_base.dsv --verify
    python -X utf8 tools/debug/save.py work/saves/ch1_base.dsv -o work/saves/ch5_midgame.dsv --slot 0 --chapter 4 --day 2 --time 1 --items 1,2,3,4,5,6,7,8,9,10 --all-partners
    python -X utf8 tools/debug/save.py work/saves/ch1_base.dsv -o work/saves/ch9_complete.dsv --slot 0 --chapter 8 --day 3 --time 2 --unlock-all --all-items --all-pandas --all-partners --clear-count 99 --copy-to-slots 1,2
"""
import argparse
import struct
import sys
from pathlib import Path

RAW_SIZE = 0x10000
MAGIC = b"DOKIMAJOPLUS"

# (section_base, payload_size, bank_size)
SEC_A = (0x000C, 0x0D8, 0x0E0)
SEC_B = (0x01DC, 0x008, 0x010)
SEC_C = (0x020C, 0x4C0, 0x4C8)
SLOT_BASE = 0x0BAC
SLOT_STRIDE = 0x0878
SLOT_PAYLOAD = 0x42C
SLOT_BANK = 0x434
NUM_SLOTS = 6


def csum(data: bytes | bytearray) -> int:
    return sum(data) & 0xFFFFFFFF


def slot_spec(slot: int) -> tuple[int, int, int]:
    if not (0 <= slot < NUM_SLOTS):
        raise ValueError(f"slot must be 0..{NUM_SLOTS - 1}, got {slot}")
    return (SLOT_BASE + slot * SLOT_STRIDE, SLOT_PAYLOAD, SLOT_BANK)


def read_section(buf: bytearray, spec: tuple[int, int, int]) -> tuple[bool, int, bytearray]:
    base, plen, bsize = spec
    valid, vsum, bank, bsum = struct.unpack_from("<4I", buf, base)
    if valid != 1 or vsum != csum(buf[base:base + 4]) or bsum != csum(buf[base + 8:base + 12]) or bank not in (0, 1):
        return False, 0, bytearray(plen)
    boff = base + 0x10 + bank * bsize
    bvalid, psum = struct.unpack_from("<2I", buf, boff + plen)
    if bvalid != 1 or psum != csum(buf[boff:boff + plen + 4]):
        return False, bank, bytearray(buf[boff:boff + plen])
    return True, bank, bytearray(buf[boff:boff + plen])


def write_section(buf: bytearray, spec: tuple[int, int, int], payload: bytes | bytearray, bank: int = 0) -> None:
    base, plen, bsize = spec
    if len(payload) != plen:
        raise ValueError(f"payload length {len(payload)} != expected {plen}")
    if bank not in (0, 1):
        raise ValueError(f"bank must be 0 or 1, got {bank}")
    # Header: valid=1 + sum, bank + sum
    valid_bytes = struct.pack("<I", 1)
    bank_bytes = struct.pack("<I", bank)
    struct.pack_into("<4I", buf, base, 1, csum(valid_bytes), bank, csum(bank_bytes))
    # Active bank: payload + valid=1 + sum(payload + valid)
    boff = base + 0x10 + bank * bsize
    buf[boff:boff + plen] = payload
    struct.pack_into("<I", buf, boff + plen, 1)
    total_sum = csum(buf[boff:boff + plen + 4])
    struct.pack_into("<I", buf, boff + plen + 4, total_sum)


def verify_buf(buf: bytearray) -> list[str]:
    errs = []
    if buf[:len(MAGIC)] != MAGIC:
        errs.append(f"bad magic: {bytes(buf[:12])!r}")
    for name, spec in [("SecA", SEC_A), ("SecB", SEC_B), ("SecC(System)", SEC_C)]:
        base, plen, bsize = spec
        valid = struct.unpack_from("<I", buf, base)[0]
        if valid == 1:
            ok, bank, _ = read_section(buf, spec)
            if not ok:
                errs.append(f"{name}: checksum mismatch")
    for s in range(NUM_SLOTS):
        spec = slot_spec(s)
        valid = struct.unpack_from("<I", buf, spec[0])[0]
        if valid == 1:
            ok, bank, _ = read_section(buf, spec)
            if not ok:
                errs.append(f"Slot {s}: checksum mismatch")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="game-written base .dsv (or 64 KiB raw save)")
    ap.add_argument("-o", "--out", help="output .dsv path (required unless --verify)")
    ap.add_argument("--verify", action="store_true", help="verify headers & checksums and print summary")
    ap.add_argument("--slot", type=int, default=0, help="slot to edit (0..5, default 0)")
    ap.add_argument("--chapter", type=int, help="chapter ID (0..8 -> Ch. 1..9)")
    ap.add_argument("--day", type=int, help="day number (0..9)")
    ap.add_argument("--time", type=int, help="time of day (0=Morning, 1=Afternoon, 2=After School)")
    ap.add_argument("--items", help="comma-separated item IDs (up to 15), e.g. 1,2,3")
    ap.add_argument("--all-items", action="store_true", help="fill 15 item slots with IDs 1..15")
    ap.add_argument("--all-partners", action="store_true", help="unlock all 9 partners (first 3 active)")
    ap.add_argument("--all-pandas", action="store_true", help="mark all 100 Reverse Pandas captured")
    ap.add_argument("--clear-count", type=int, help="set clear count (0..99)")
    ap.add_argument("--clear-flag", action="store_true", help="mark slot as Clear Data (loads into New Game+ Logue instead of AdvMapMove)")
    ap.add_argument("--play-time", type=int, help="set raw u64 play-time counter at +0x3D0")
    ap.add_argument("--unlock-all", action="store_true", help="unlock all Title Extras, Gallery CGs, Episodes, Sweet rooms, Survival titles")
    ap.add_argument("--copy-to-slots", help="comma-separated target slot indices (0..5) to copy the edited slot into")
    a = ap.parse_args(argv)

    raw = Path(a.src).read_bytes()
    if len(raw) < RAW_SIZE:
        sys.exit(f"{a.src}: too small ({len(raw)} < {RAW_SIZE})")
    buf = bytearray(raw[:RAW_SIZE])
    footer = raw[RAW_SIZE:]

    errs = verify_buf(buf)
    if errs:
        print("VERIFY FAIL:", "; ".join(errs))
        return 1

    if a.verify and not a.out:
        ok_c, bank_c, sys_p = read_section(buf, SEC_C)
        print(f"OK {a.src} ({len(raw)} B, footer {len(footer)} B) System={ok_c}(bank {bank_c})")
        for s in range(NUM_SLOTS):
            ok_s, bank_s, sp = read_section(buf, slot_spec(s))
            if ok_s:
                pt = struct.unpack_from("<Q", sp, 0x3D0)[0]
                print(f"  Slot {s} (bank {bank_s}): ch={sp[0x3EA]+1} day={sp[0x3E8]+1} time={sp[0x3E9]} "
                      f"items={sp[0x3E7]} clear={sp[0x3ED]} playtime_raw={pt}")
        return 0

    if not a.out:
        sys.exit("specify -o OUT or --verify")

    # Edit System Data (Section C)
    ok_c, bank_c, sys_p = read_section(buf, SEC_C)
    if a.unlock_all:
        # Persisted Free-Sweet room unlocks (+0x17C..+0x1A3)
        for i in range(0x17C, 0x1A4):
            sys_p[i] = 1
        # Title Extras + Episodes + Gallery CGs + Survival Titles (+0x3C0..+0x4BF)
        for i in range(0x3C0, 0x4C0):
            sys_p[i] = 1
        write_section(buf, SEC_C, sys_p, bank_c if ok_c else 0)

    # Edit target slot (Section D)
    ok_s, bank_s, sp = read_section(buf, slot_spec(a.slot))
    if not ok_s:
        # Fall back to Slot 0 as a valid template if editing an empty slot
        ok0, _, sp0 = read_section(buf, slot_spec(0))
        if not ok0:
            sys.exit(f"{a.src}: neither slot {a.slot} nor slot 0 is valid (start from a game-written save)")
        sp = bytearray(sp0)
        bank_s = 0

    if a.chapter is not None:
        sp[0x3EA] = a.chapter & 0xFF
    if a.day is not None:
        sp[0x3E8] = a.day & 0xFF
    if a.time is not None:
        sp[0x3E9] = a.time & 0xFF
    if a.all_items:
        for i in range(15):
            sp[0x3D8 + i] = i + 1
        sp[0x3E7] = 15
    elif a.items is not None:
        ids = [int(x) for x in a.items.split(",") if x.strip()]
        if len(ids) > 15:
            sys.exit("max 15 items")
        for i in range(15):
            sp[0x3D8 + i] = ids[i] if i < len(ids) else 0
        sp[0x3E7] = len(ids)
    if a.all_partners:
        for i in range(9):
            sp[0x3EF + i] = 1
            sp[0x3F8 + i] = 1 if i < 3 else 0
    if a.all_pandas:
        for i in range(100):
            sp[0x344 + i] = 1
    if a.unlock_all:
        for i in range(40):
            sp[0x402 + i] = 1
    if a.clear_count is not None:
        sp[0x3ED] = min(99, max(0, a.clear_count))
    if a.clear_flag:
        sp[0x3EC] = 1
    if a.play_time is not None:
        struct.pack_into("<Q", sp, 0x3D0, a.play_time)

    write_section(buf, slot_spec(a.slot), sp, bank_s)

    if a.copy_to_slots:
        for t in (int(x) for x in a.copy_to_slots.split(",") if x.strip()):
            write_section(buf, slot_spec(t), sp, 0)

    errs = verify_buf(buf)
    if errs:
        sys.exit("INTERNAL ERROR: " + "; ".join(errs))

    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(buf) + footer)
    print(f"Wrote {out_path} ({len(buf) + len(footer)} B, verified ok)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
