# Doki Majo Plus (NDS) Save File Layout (`.dsv` / 64 KiB Flash)

Verified against ARM9 (`0x02079038..0x0207A160`, `0x02040000..0x020419E0`) and live DeSmuME `.dsv` dumps (`work/saves/ch1_base.dsv`).

## File Structure
- Total `.dsv` size: `65,658` bytes = `65,536` bytes (`0x10000`) raw flash + `122`-byte DeSmuME footer (`|<--Snip above here...|-DESMUME SAVE-|`).
- Checksum function (`0x02079344`): unsigned 32-bit little-endian sum of every byte in the covered region: `sum(buf) & 0xFFFFFFFF`.
- Every section uses the same double-buffered header + bank format:
  - Header (`+0x00`, 16 bytes): `[u32 valid_flag (1), u32 sum(4B valid_flag), u32 active_bank (0 or 1), u32 sum(4B active_bank)]`
  - Bank `b` (`+0x10 + b * bank_size`): `[payload (N bytes), u32 bank_valid (1), u32 sum(N + 4 bytes)]`

## Flash Map

| Flash Offset | Size | Section | RAM Address | Payload Size | Bank Size |
|---|---:|---|---|---:|---:|
| `0x0000` | `0x000C` | Magic header (`DOKIMAJOPLUS`) | `0x021677C8` | 12 B | — |
| `0x000C` | `0x01D0` | Section A: Extra / Runtime (`0x0206bf88`) | `0x0217EE44` | `0x0D8` | `0x0E0` (×2) |
| `0x01DC` | `0x0030` | Section B: Options (`0x0206bf58`) | `0x0217E550` | `0x008` | `0x010` (×2) |
| `0x020C` | `0x09A0` | Section C: System Data (`0x0206bf64`) | `0x0217E558` | `0x4C0` | `0x4C8` (×2) |
| `0x0BAC + s*0x878` | `0x0878` | Section D: Save Slot `s` (`0..5`, `0x0206bf74`) | `0x0217EA18` | `0x42C` | `0x434` (×2) |

## Key System Data Offsets (relative to Section C payload, RAM `0x0217E558`)
- `+0x000 .. +0x12B` (`0x12C` B): Persisted Free-Sweet story flags
- `+0x17C .. +0x1A3` (`0x28` B): Persisted Free-Sweet room unlock flags (copied into `slot + 0x402` by `0x0206d83c`)
- `+0x1A4 .. +0x1DF` (`5 × 12` B): Survival top-5 ranking records
- `+0x1E0 .. +0x36F` (`10 × 0x28` B): Free Witch-Check high scores
- `+0x370 .. +0x383` (`10 × u16`): Sweet room high scores / affection
- `+0x3C0 .. +0x3C6` (7 B): Main Title Extra submenu unlock flags (Gallery, Extra Episode, Survival, Free Trial, Book, Star Radish, Free Sweet)
- `+0x3C7` (1 B): Gallery / Extra master flag
- `+0x3C8 .. +0x3E5` (30 B): Extra Episode unlock flags (18 episodes)
- `+0x3E6 .. +0x485` (160 B): Gallery CG unlock flags (130 CGs)
- `+0x486 .. +0x4BD` (56 B): Survival rank titles & bonus unlock flags

## Key Save Slot Offsets (relative to Slot `s` payload, RAM `0x0217EA18`)
- `+0x0D8 .. +0x203` (`0x12C` B): Story / event flags
- `+0x204 .. +0x267` (`0x64` B): Character / scene progress flags
- `+0x268 .. +0x2CB` (`0x64` B): Secondary progress flags
- `+0x2CC .. +0x2F3` (`0x28` B): Character flags
- `+0x2F4 .. +0x343` (`0x28 × s16`): Character affection / sweet gauge (init `100`)
- `+0x344 .. +0x3A7` (`0x64` B): Reverse Panda capture flags (100 slots)
- `+0x3A8 .. +0x3BB` (`0x14` B): Kimo capture flags (20 slots). Setting all 20 to 1 reveals the Kimo tab beside Reverse Panda and fills its grid.
- `+0x3D0 .. +0x3D7` (`u64`): Play time counter
- `+0x3D8 .. +0x3E6` (15 B): Inventory item IDs
- `+0x3E7` (u8): Inventory item count (`0..15`)
- `+0x3E8` (u8): Day (`0..N`)
- `+0x3E9` (u8): Time of day (`0=Morning`, `1=Afternoon`, `2=After School`)
- `+0x3EA` (u8): Chapter ID (`0..8` → Chapters 1–9)
- `+0x3EB` (u8): Logue mode (`0=Epilogue`, `1=Prologue`)
- `+0x3EC` (u8): Clear state flag
- `+0x3ED` (u8): Clear count (`0..99`)
- `+0x3EE` (u8): Boss battle ID (`0..17`)
- `+0x3EF .. +0x3F7` (9 B): Partner unlock flags (`0..8`)
- `+0x3F8 .. +0x400` (9 B): Partner active party flags (`0..8`)
- `+0x402 .. +0x429` (40 B): Free-Sweet room unlock flags
