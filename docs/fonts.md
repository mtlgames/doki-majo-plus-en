# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/en_vwf.png` | Drawn for this project (`tools/font_nftr.py`) | MIT (same as repo) | yes | Proportional English VWF (`0x20..0x7E`) in `_Data/font/font.NFTR` | 12×11 1bpp glyphs + `CWDH` metrics |
| `tools/gfx.py` (`compact_font`) | Drawn for this project | MIT (same as repo) | yes | Narrow clock, Options and Data labels | 3×5 and 5×5 capital letters with doubled rows |
