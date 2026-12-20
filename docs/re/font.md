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

## Required Engine Patches for English (Phase 5 Plan)
1. **Dialogue typewriter 1-byte ASCII fix (`0x02053FA0..0x02053FE8`) — Verified needed:**
   - Currently copies unconditionally `2` bytes (`mov r2, #2`) and advances both `line_buf_pos` (`[sl+0x8c8]`) and `src_pos` (`[sl+0x668]`) by `2`.
   - Patch via a small hook in the Phase 5 resident autoload block (`0x0220E2A0+`): inspect lead byte `b = src[src_pos]`; if `(0x81 <= b <= 0x9F) || (0xE0 <= b <= 0xFC)`, copy/advance `2` bytes; else copy/advance `1` byte.
2. **Check cursor / line-end indicator X calculation (`0x02054540..0x02054584`) — Verified suspect:**
   - `0x0205455C` computes `x = char_count * 12 + x_offset` (`mov r0, #0xc; smlabb`). Verify in Phase 5 whether this places a blinking wait arrow or caret; if so, compute pixel width using the font's `CWDH` table (or `NNS_G2dTextCanvasGetTextWidth`).
3. **Check backlog / novel text path (`0x020526B0..0x02053200`) — Verify in Phase 5:**
   - `0x0205305C` is the sibling `TagProcessor` for backlog/novel display; verify whether its copy/wrap loop assumes 2-byte characters or handles 1-byte ASCII cleanly.
4. **Proportional ASCII glyph tuning in `font.NFTR`:**
   - Tune `0x0020..0x007E` bitmaps and `CWDH` (`left`, `glyphW`, `charW`) in `_Data/font/font.NFTR` using an open-licence pixel font (recorded in `docs/fonts.md`) so proportional English is crisp at 11 px line height with 1 px drop shadow.
   - Because `font.NFTR` uses 1-byte ASCII natively, English saves ~45–50% of byte length relative to 2-byte Shift-JIS, easily staying under `CScriptMsg`'s 255-byte `u8` limit and `0x38`-byte line buffer limit.
