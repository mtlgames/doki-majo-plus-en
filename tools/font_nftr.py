"""font_nftr.py: Build/apply the proportional English VWF font for `_Data/font/font.NFTR`.

Generates and reads `fonts/en_vwf.png` (16x6 grid of 12x11 cells for ASCII 0x20..0x7E)
plus proportional metrics, patches CGLP + CWDH in `_Data/font/font.NFTR`, and exports
the exact pixel width table (`char -> charW`) used by boxes.py and batches.py.

Font licence: MIT (drawn specifically for this project; see docs/fonts.md).
"""
import json
import struct
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FONTS_DIR = ROOT / "fonts"
PNG_PATH = FONTS_DIR / "en_vwf.png"
WIDTHS_PATH = FONTS_DIR / "en_vwf_widths.tsv"

CELL_W = 12
CELL_H = 11
CELL_LEN = 17  # ceil(12 * 11 / 8)
NFTR_CGLP_DATA = 0x2C + 16
NFTR_CWDH_DATA = 0x1D874 + 16

# Hand-tuned 1bpp proportional English pixel font (12x11 cell, baseline y=8,
# cap height 8px y=1..8, lowercase x-height 6px y=3..8, descenders y=9..10).
# Each entry is (rows, left_bearing, advance_width).
# If advance_width is None, advance = left_bearing + max_used_width + 1.
GLYPHS = {
    " ": ([], 0, 3),
    "!": ([
        "#",
        "#",
        "#",
        "#",
        "#",
        "#",
        " ",
        "#",
    ], 1, 3),
    '"': ([
        "# #",
        "# #",
        "# #",
    ], 1, 4),
    "#": ([
        " # # ",
        " # # ",
        "#####",
        " # # ",
        "#####",
        " # # ",
        " # # ",
    ], 1, 6),
    "$": ([
        "  #  ",
        " ####",
        "# #  ",
        " ### ",
        "  # #",
        "#### ",
        "  #  ",
    ], 1, 6),
    "%": ([
        "##  #",
        "## # ",
        "  #  ",
        "  #  ",
        " # ##",
        "#  ##",
    ], 1, 6),
    "&": ([
        " ##  ",
        "#  # ",
        "#  # ",
        " ##  ",
        "#  # ",
        "#  # ",
        "#  # ",
        " ## #",
    ], 1, 6),
    "'": ([
        "#",
        "#",
        "#",
    ], 1, 2),
    "(": ([
        "  #",
        " # ",
        "#  ",
        "#  ",
        "#  ",
        "#  ",
        " # ",
        "  #",
    ], 1, 4),
    ")": ([
        "#  ",
        " # ",
        "  #",
        "  #",
        "  #",
        "  #",
        " # ",
        "#  ",
    ], 1, 4),
    "*": ([
        "  #  ",
        "# # #",
        " ### ",
        "# # #",
        "  #  ",
    ], 1, 6),
    "+": ([
        "     ",
        "  #  ",
        "  #  ",
        "#####",
        "  #  ",
        "  #  ",
    ], 1, 6),
    ",": ([
        "  ",
        "  ",
        "  ",
        "  ",
        "  ",
        "  ",
        " #",
        " #",
        "# ",
    ], 1, 3),
    "-": ([
        "    ",
        "    ",
        "    ",
        "    ",
        "####",
    ], 1, 5),
    ".": ([
        " ",
        " ",
        " ",
        " ",
        " ",
        " ",
        " ",
        "#",
    ], 1, 2),
    "/": ([
        "    #",
        "   # ",
        "   # ",
        "  #  ",
        "  #  ",
        " #   ",
        " #   ",
        "#    ",
    ], 1, 6),
    "0": ([
        " ### ",
        "#   #",
        "#  ##",
        "# # #",
        "##  #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "1": ([
        "  #  ",
        " ##  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        " ### ",
    ], 1, 6),
    "2": ([
        " ### ",
        "#   #",
        "    #",
        "   # ",
        "  #  ",
        " #   ",
        "#    ",
        "#####",
    ], 1, 6),
    "3": ([
        " ### ",
        "#   #",
        "    #",
        "  ## ",
        "    #",
        "    #",
        "#   #",
        " ### ",
    ], 1, 6),
    "4": ([
        "   # ",
        "  ## ",
        " # # ",
        "#  # ",
        "#  # ",
        "#####",
        "   # ",
        "   # ",
    ], 1, 6),
    "5": ([
        "#####",
        "#    ",
        "#    ",
        "#### ",
        "    #",
        "    #",
        "#   #",
        " ### ",
    ], 1, 6),
    "6": ([
        " ### ",
        "#   #",
        "#    ",
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "7": ([
        "#####",
        "    #",
        "   # ",
        "   # ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ], 1, 6),
    "8": ([
        " ### ",
        "#   #",
        "#   #",
        " ### ",
        "#   #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "9": ([
        " ### ",
        "#   #",
        "#   #",
        "#   #",
        " ####",
        "    #",
        "#   #",
        " ### ",
    ], 1, 6),
    ":": ([
        " ",
        " ",
        "#",
        " ",
        " ",
        " ",
        " ",
        "#",
    ], 1, 3),
    ";": ([
        "  ",
        "  ",
        " #",
        "  ",
        "  ",
        "  ",
        " #",
        " #",
        "# ",
    ], 1, 3),
    "<": ([
        "   #",
        "  # ",
        " #  ",
        "#   ",
        " #  ",
        "  # ",
        "   #",
    ], 1, 5),
    "=": ([
        "    ",
        "    ",
        "####",
        "    ",
        "####",
    ], 1, 5),
    ">": ([
        "#   ",
        " #  ",
        "  # ",
        "   #",
        "  # ",
        " #  ",
        "#   ",
    ], 1, 5),
    "?": ([
        " ### ",
        "#   #",
        "    #",
        "   # ",
        "  #  ",
        "  #  ",
        "     ",
        "  #  ",
    ], 1, 6),
    "@": ([
        " #### ",
        "#    #",
        "# ### ",
        "# #  #",
        "# #  #",
        "# ####",
        "#     ",
        " #### ",
    ], 1, 7),
    "A": ([
        "  #  ",
        " # # ",
        "#   #",
        "#   #",
        "#####",
        "#   #",
        "#   #",
        "#   #",
    ], 1, 6),
    "B": ([
        "#### ",
        "#   #",
        "#   #",
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
    ], 1, 6),
    "C": ([
        " ### ",
        "#   #",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#   #",
        " ### ",
    ], 1, 6),
    "D": ([
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
    ], 1, 6),
    "E": ([
        "#####",
        "#    ",
        "#    ",
        "#### ",
        "#    ",
        "#    ",
        "#    ",
        "#####",
    ], 1, 6),
    "F": ([
        "#####",
        "#    ",
        "#    ",
        "#### ",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
    ], 1, 6),
    "G": ([
        " ### ",
        "#   #",
        "#    ",
        "#    ",
        "#  ##",
        "#   #",
        "#   #",
        " ####",
    ], 1, 6),
    "H": ([
        "#   #",
        "#   #",
        "#   #",
        "#####",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
    ], 1, 6),
    "I": ([
        "###",
        " # ",
        " # ",
        " # ",
        " # ",
        " # ",
        " # ",
        "###",
    ], 1, 4),
    "J": ([
        "  ###",
        "    #",
        "    #",
        "    #",
        "    #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "K": ([
        "#   #",
        "#  # ",
        "# #  ",
        "##   ",
        "# #  ",
        "#  # ",
        "#   #",
        "#   #",
    ], 1, 6),
    "L": ([
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#    ",
        "#####",
    ], 1, 6),
    "M": ([
        "#     #",
        "##   ##",
        "# # # #",
        "# # # #",
        "#  #  #",
        "#     #",
        "#     #",
        "#     #",
    ], 1, 8),
    "N": ([
        "#   #",
        "##  #",
        "##  #",
        "# # #",
        "# # #",
        "#  ##",
        "#  ##",
        "#   #",
    ], 1, 6),
    "O": ([
        " ### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "P": ([
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
        "#    ",
        "#    ",
        "#    ",
    ], 1, 6),
    "Q": ([
        " ### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "# # #",
        "#  # ",
        " ## #",
    ], 1, 6),
    "R": ([
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
        "#  # ",
        "#   #",
        "#   #",
    ], 1, 6),
    "S": ([
        " ### ",
        "#   #",
        "#    ",
        " ### ",
        "    #",
        "    #",
        "#   #",
        " ### ",
    ], 1, 6),
    "T": ([
        "#####",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ], 1, 6),
    "U": ([
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "V": ([
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " # # ",
        " # # ",
        "  #  ",
    ], 1, 6),
    "W": ([
        "#     #",
        "#     #",
        "#     #",
        "#  #  #",
        "# # # #",
        "# # # #",
        "##   ##",
        "#     #",
    ], 1, 8),
    "X": ([
        "#   #",
        "#   #",
        " # # ",
        "  #  ",
        "  #  ",
        " # # ",
        "#   #",
        "#   #",
    ], 1, 6),
    "Y": ([
        "#   #",
        "#   #",
        " # # ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
        "  #  ",
    ], 1, 6),
    "Z": ([
        "#####",
        "    #",
        "   # ",
        "  #  ",
        "  #  ",
        " #   ",
        "#    ",
        "#####",
    ], 1, 6),
    "[": ([
        "###",
        "#  ",
        "#  ",
        "#  ",
        "#  ",
        "#  ",
        "#  ",
        "###",
    ], 1, 4),
    "\\": ([
        "#    ",
        " #   ",
        " #   ",
        "  #  ",
        "  #  ",
        "   # ",
        "   # ",
        "    #",
    ], 1, 6),
    "]": ([
        "###",
        "  #",
        "  #",
        "  #",
        "  #",
        "  #",
        "  #",
        "###",
    ], 1, 4),
    "^": ([
        "  #  ",
        " # # ",
        "#   #",
    ], 1, 6),
    "_": ([
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        "     ",
        "#####",
    ], 1, 6),
    "`": ([
        "# ",
        " #",
    ], 1, 3),
    "a": ([
        "     ",
        "     ",
        " ### ",
        "    #",
        " ####",
        "#   #",
        "#   #",
        " ####",
    ], 1, 6),
    "b": ([
        "#    ",
        "#    ",
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
    ], 1, 6),
    "c": ([
        "    ",
        "    ",
        " ###",
        "#   ",
        "#   ",
        "#   ",
        "#   ",
        " ###",
    ], 1, 5),
    "d": ([
        "    #",
        "    #",
        " ####",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ####",
    ], 1, 6),
    "e": ([
        "     ",
        "     ",
        " ### ",
        "#   #",
        "#####",
        "#    ",
        "#   #",
        " ### ",
    ], 1, 6),
    "f": ([
        "  ##",
        " #  ",
        "####",
        " #  ",
        " #  ",
        " #  ",
        " #  ",
        " #  ",
    ], 1, 5),
    "g": ([
        "     ",
        "     ",
        " ####",
        "#   #",
        "#   #",
        "#   #",
        " ####",
        "    #",
        "#   #",
        " ### ",
    ], 1, 6),
    "h": ([
        "#   ",
        "#   ",
        "### ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
    ], 1, 5),
    "i": ([
        "#",
        " ",
        "#",
        "#",
        "#",
        "#",
        "#",
        "#",
    ], 1, 3),
    "j": ([
        "  #",
        "   ",
        "  #",
        "  #",
        "  #",
        "  #",
        "  #",
        "  #",
        "# #",
        " # ",
    ], 1, 4),
    "k": ([
        "#   ",
        "#   ",
        "#  #",
        "# # ",
        "##  ",
        "# # ",
        "#  #",
        "#  #",
    ], 1, 5),
    "l": ([
        "##",
        " #",
        " #",
        " #",
        " #",
        " #",
        " #",
        " #",
    ], 1, 3),
    "m": ([
        "       ",
        "       ",
        "### ## ",
        "#  #  #",
        "#  #  #",
        "#  #  #",
        "#  #  #",
        "#  #  #",
    ], 1, 8),
    "n": ([
        "    ",
        "    ",
        "### ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
    ], 1, 5),
    "o": ([
        "     ",
        "     ",
        " ### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ### ",
    ], 1, 6),
    "p": ([
        "     ",
        "     ",
        "#### ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#### ",
        "#    ",
        "#    ",
    ], 1, 6),
    "q": ([
        "     ",
        "     ",
        " ####",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ####",
        "    #",
        "    #",
    ], 1, 6),
    "r": ([
        "    ",
        "    ",
        "# ##",
        "##  ",
        "#   ",
        "#   ",
        "#   ",
        "#   ",
    ], 1, 5),
    "s": ([
        "    ",
        "    ",
        " ###",
        "#   ",
        " ## ",
        "   #",
        "   #",
        "### ",
    ], 1, 5),
    "t": ([
        " #  ",
        " #  ",
        "####",
        " #  ",
        " #  ",
        " #  ",
        " #  ",
        "  ##",
    ], 1, 5),
    "u": ([
        "    ",
        "    ",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        "#  #",
        " ###",
    ], 1, 5),
    "v": ([
        "     ",
        "     ",
        "#   #",
        "#   #",
        "#   #",
        " # # ",
        " # # ",
        "  #  ",
    ], 1, 6),
    "w": ([
        "       ",
        "       ",
        "#     #",
        "#     #",
        "#  #  #",
        "#  #  #",
        "#  #  #",
        " ## ## ",
    ], 1, 8),
    "x": ([
        "     ",
        "     ",
        "#   #",
        " # # ",
        "  #  ",
        "  #  ",
        " # # ",
        "#   #",
    ], 1, 6),
    "y": ([
        "     ",
        "     ",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        "#   #",
        " ####",
        "    #",
        " ### ",
    ], 1, 6),
    "z": ([
        "    ",
        "    ",
        "####",
        "   #",
        "  # ",
        " #  ",
        "#   ",
        "####",
    ], 1, 5),
    "{": ([
        "  ##",
        " #  ",
        " #  ",
        "#   ",
        " #  ",
        " #  ",
        " #  ",
        "  ##",
    ], 1, 5),
    "|": ([
        "#",
        "#",
        "#",
        "#",
        "#",
        "#",
        "#",
        "#",
    ], 1, 3),
    "}": ([
        "##  ",
        "  # ",
        "  # ",
        "   #",
        "  # ",
        "  # ",
        "  # ",
        "##  ",
    ], 1, 5),
    "~": ([
        "     ",
        "     ",
        " ## #",
        "#  # ",
    ], 1, 6),
}


def glyph_pixels(ch: str):
    """Return (grid_12x11, left, glyph_w, char_w) for ASCII character ch (0x20..0x7E)."""
    rows, left, char_w = GLYPHS[ch]
    grid = [[0] * CELL_W for _ in range(CELL_H)]
    max_x = -1
    # Top row y=0 is reserved for breathing room; rows start at y=1 (baseline at y=8, descenders y=9..10).
    for r_idx, row in enumerate(rows):
        y = r_idx + 1
        if y >= CELL_H:
            raise ValueError(f"glyph {ch!r} exceeds CELL_H={CELL_H}")
        for x, pix in enumerate(row):
            if pix == "#":
                if x >= CELL_W:
                    raise ValueError(f"glyph {ch!r} exceeds CELL_W={CELL_W}")
                grid[y][x] = 1
                if x > max_x:
                    max_x = x
    glyph_w = (max_x + 1) if max_x >= 0 else 0
    if char_w is None:
        char_w = left + glyph_w + 1
    assert 0 <= left <= 4 and 0 <= glyph_w <= CELL_W and 1 <= char_w <= CELL_W, (ch, left, glyph_w, char_w)
    # Ensure glyph pixels + 1px gap don't collide with next char's left bearing
    assert left + glyph_w <= char_w, f"glyph {ch!r} overlaps advance: left={left} gw={glyph_w} cw={char_w}"
    return grid, left, glyph_w, char_w


def encode_cell(grid) -> bytes:
    """Pack a 12x11 1bpp bitmap into 17 bytes (MSB-first continuous bitstream)."""
    bits = []
    for y in range(CELL_H):
        for x in range(CELL_W):
            bits.append(grid[y][x])
    while len(bits) < CELL_LEN * 8:
        bits.append(0)
    out = bytearray(CELL_LEN)
    for i in range(CELL_LEN):
        b = 0
        for j in range(8):
            b = (b << 1) | bits[i * 8 + j]
        out[i] = b
    return bytes(out)


def patch_nftr(nftr_bytes: bytes) -> bytes:
    """Return a patched copy of `_Data/font/font.NFTR` with proportional ASCII glyphs 0..94."""
    buf = bytearray(nftr_bytes)
    assert buf[:4] == b"RTFN", "not an NFTR file"
    assert buf[0x2C:0x30] == b"PLGC", "unexpected CGLP offset"
    assert buf[0x1D874:0x1D878] == b"HDWC", "unexpected CWDH offset"
    for code in range(0x20, 0x7F):
        ch = chr(code)
        g = code - 0x20
        grid, left, glyph_w, char_w = glyph_pixels(ch)
        cell = encode_cell(grid)
        buf[NFTR_CGLP_DATA + g * CELL_LEN : NFTR_CGLP_DATA + (g + 1) * CELL_LEN] = cell
        struct.pack_into("<bBB", buf, NFTR_CWDH_DATA + g * 3, left, glyph_w, char_w)
    return bytes(buf)


def width_table() -> dict[str, int]:
    """Return mapping of printable ASCII char -> pixel advance width (charW)."""
    return {chr(c): glyph_pixels(chr(c))[3] for c in range(0x20, 0x7F)}


def export_assets():
    """Write `fonts/en_vwf.png` (visual sheet) and `fonts/en_vwf_widths.tsv`."""
    FONTS_DIR.mkdir(exist_ok=True)
    # 16 columns x 6 rows of 12x11 cells (with 1px grid lines for human inspection in sheet, wait:
    # keep clean 12x11 cells with no gridlines so tools can read it back cleanly).
    cols, rows = 16, 6
    img = Image.new("1", (cols * CELL_W, rows * CELL_H), 0)
    px = img.load()
    widths = width_table()
    for code in range(0x20, 0x7F):
        g = code - 0x20
        gx = (g % cols) * CELL_W
        gy = (g // cols) * CELL_H
        grid, left, _, _ = glyph_pixels(chr(code))
        for y in range(CELL_H):
            for x in range(CELL_W):
                if grid[y][x]:
                    px[gx + x, gy + y] = 1
    img.save(PNG_PATH)
    with open(WIDTHS_PATH, "w", encoding="utf-8", newline="\n") as f:
        for code in range(0x20, 0x7F):
            ch = chr(code)
            f.write(f"{ch}\t{widths[ch]}\n")
    print(f"wrote {PNG_PATH.relative_to(ROOT)} and {WIDTHS_PATH.relative_to(ROOT)} (95 glyphs)")


if __name__ == "__main__":
    export_assets()
