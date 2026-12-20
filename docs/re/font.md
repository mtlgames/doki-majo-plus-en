# Font and Text Rendering Engine

Addresses are for `rom/Doki Majo Plus (Japan).nds` (SHA-1 in `rom.sha1`).

## Font Asset (`_Data/font/font.NFTR`)
- **Verified (NFTR binary parse + live DeSmuME exec hook on `0x0207AC24`):**
  - Single font file used across the entire game (`/_Data/font/font.NFTR` referenced at 18 ARM9 sites: `0x020221EC`, `0x020269C0`, `0x02028144`, `0x0202D508`, `0x0202EE24`, `0x02030CA0`, `0x0203601C`, `0x02036094`, `0x02036120`, `0x0203AF3C`, `0x0204F380`, `0x020685D0`, `0x020BA628`, `0x020F35EC`, `0x0211682C`, `0x02118984`, `0x02129AFC`, `0x021520A0`).
  - Header: `RTFN` (magic), BOM `0xFEFF`, version `0x0100`, size `150,100` bytes (`0x24A54`), `77` blocks (`1 FINF + 1 CGLP + 1 CWDH + 74 CMAP`).
  - `FINF` (`@ 0x10`): `type=0`, `linefeed=11`, `alt_glyph=0`, default width `(left=0, glyphW=12, charW=12)`, **`encoding=2` (Shift-JIS)**.
  - `CGLP` (`@ 0x2C`): cell size **12×11 px**, `cellLen=17` bytes, `baseline=10`, `maxW=12`, **1 bpp**, `rot=0`, **`7,111` glyphs**.
  - `CWDH` (`@ 0x1D874`): covers glyphs `0..7110` (`7,111` entries of `(int8 left, uint8 glyphW, uint8 charW)`).
    - **Native halfwidth ASCII already present:** CMAP #0 (`@ 0x22BDC`, type 0 direct) maps `0x0020..0x007E` → glyphs `0..94`, with `charW=6` (e.g. `(0,0,6), (3,1,6), (1,5,6)`).
    - Because `NNS_G2dTextCanvas` uses `CWDH` per glyph natively, editing `CGLP` + `CWDH` for `0x0020..0x007E` gives true **proportional VWF** with no custom tile-blitter rewrite needed!

## Rendering Pipeline
- **Verified (ARM9 disassembly + DeSmuME exec hook on `0x0207AC24` & `0x0205FA48`):**
  - `0x0207AC24`: Shared `DrawText(x, y, str, color, screen, tag_callback, userdata)` wrapper for both Main (`screen=1`) and Sub (`screen=2`) screens.
    - Verified live in `work/re_tour/log.txt`:
      - Speaker name drawn at `(x=38, y=105, col=10)` (`西村アクジ`, `安倍マリア`).
      - Dialogue text drawn at `(x=19, y=125, col=10)` (character-by-character typewriter progression).
    - Calls `0x020D1EA8` (**`NNS_G2dTextCanvasDrawTaggedText`**) at `0x0207AD30` (main) and `0x0207AE34` (sub).
  - `0x020D22B4`: **`NNS_G2dGetCharCodeFromSJIS`** — standard NitroSystem Shift-JIS decoder (`cmp r3, #0x81`, `cmp r3, #0xE0`), natively supporting 1-byte ASCII (`< 0x80`) and 2-byte Shift-JIS.
  - `0x02054118`: Dialogue draw routine (draws 1 px drop shadow at `(x+1, y+1, col=4)` when `[r7+0x674] != 0`, then main text at `(x, y)` using `TagProcessor = 0x020542A4`).
  - `0x020541CC`: Line-by-line dialogue draw loop iterating `0 .. [sl+0x8c7]-1` over the `0x38`-byte line buffers at `[sl+0x697]`.

## Engine Patches Implemented for English (Phase 5, Verified In-Game)
Assembled via `asm/hooks.asm` (`tools/armips/armips.exe`) and installed by `tools/arm9_patch.py` into **resident Autoload Block #3** at `0x0220E2A0` (`bss=0`, 32-byte aligned):
- **Autoload / BSS ordering (Verified in `crt0` `0x020008A4..0x020008E8`):** `crt0` runs `do_autoload` (`0x02000A1C`) **before** zeroing `[moduleParams+0x0C .. moduleParams+0x10)` (`0x0217ACA0 .. 0x0220E2A0`). Therefore `moduleParams+0x10` MUST remain `0x0220E2A0`, while only `OS_GetInitArenaLo(OS_ARENA_MAIN)` literal `[0x02006030]` is bumped to `0x0220E2A0 + block3_len` to reserve Block #3 from the OS heap.
1. **Dialogue typewriter 1-byte ASCII + proportional pixel-width accumulator (`0x02053FA0`, `hook_typewriter_char`):**
   - Inspects unsigned lead byte: 2 bytes for Shift-JIS (`0x81..0x9F`, `0xE0..0xFC`), else 1 byte (advancing 2 consecutive printable ASCII `0x20..0x7E` bytes per tick so English types at Japanese visual speed and never gets cut off by timed cutscenes).
   - Guards the `0x38`-byte per-line buffer (`[sl+0x8C8] + step <= 0x37`).
   - Accumulates exact live `NNS_G2dFont` pixel width (`charW + hSpace` via `0x020D0A40`/`0x020D0A88`, plus `+12` for inline icons at `0x02053EB8`/`0x02053EC4`) into `[sl+0x8CE]` and `[sl+0x8D2]`.
2. **Novel incremental draw & blinking wait-arrow X (`0x0205422C`, `0x02054558`):**
   - Both originally multiplied `[sl+0x8CA]` / `[sl+0x8D2]` by `12` (`mov r0, #0xc`). Patched to `mov r0, #1` because those fields now accumulate exact pixel width, making both incremental Novel rendering (`talk_novel`) and the Novel blinking wait-arrow pixel-accurate.
3. **Centered popup box (`0x02027E30`, `0x02027E44`) & Free Sweet reset prompt (`0x02153828`, `0x0215393C`):**
   - Replaced hardcoded `(len * 12) / 4` and `(len / 2) * 6` centering math with `hook_half_pixel_width` calling `NNS_G2dFontCalcStringWidth` (`0x020D0AD4`) on the live main-screen font (`g_MainTextCanvas = 0x021802DC`).
4. **Save / Load / Backup-Init animated dots (`0x0202338C`, `0x0202362C`, `0x020284BC` + step `0x0C -> 0x04`):**
   - Computes dynamic dot start X from `x_start + pixel_width(str) + 1` (`hook_sl_from_r0_r2`, `hook_init_dots_sb`, preserving `cmp r8, #0` Z flag at `0x020284BC`).
5. **Free Battle opponent list margin (`0x02085414`, `0x02085430`):**
   - Shifted text X from `125` (`0x7D`) to `118` (`0x76`) inside the highlight pill (`x=115..208`), expanding usable width from 80 px to **90 px** so full opponent names + `+` fit without abbreviation.
6. **Proportional ASCII VWF in `_Data/font/font.NFTR` (`tools/font_nftr.py`, `fonts/en_vwf.png`, `fonts/en_vwf_widths.tsv`):**
   - Custom MIT-licensed 12×11 1bpp proportional pixel font (baseline `y=8`, 8 px cap height, 6 px x-height, 2 px descenders, `left=1`, `charW = glyphW + 1` for 1 px inter-letter gap + drop shadow) patched into glyphs `0..94` (`0x20..0x7E`), verified via full 95-glyph torture sheet (`work/qa/torture/viewer_sheet.png`).
7. **Backlog / choice / buffer limits (Verified in Phase 5):**
   - Backlog speaker name buffer (`0x02052604`) is **`0x20` bytes** (`max 31 B + NUL`); Backlog text buffer (`0x02052614`) is `0x230` bytes.
   - All 31 measured visual text-box budgets are recorded in `docs/boxes.tsv` with zoomed cold-boot proof shots in `work/qa/shots/boxes/` and enforced by `tools/check_boxes.py`.
