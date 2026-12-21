"""gfx.py: redraw graphics text (NCBR/NCGR textures) from `gfx/<group>.tsv` into English PNGs.

Usage:
  python -X utf8 tools/gfx.py build [GROUP ...]   regenerate gfx/out/<group>/ (PNG + manifest.tsv)
  python -X utf8 tools/gfx.py check [GROUP ...]   validate tsv, outputs, boxes and re-encode roundtrip
  python -X utf8 tools/gfx.py sources             list groups and source files

Each group has a translation table `gfx/<group>.tsv` with header `id<TAB>jp<TAB>en`.
The generator in this file knows each group's layout (source NitroFS path, palette, word boxes, style).
Output PNGs are indexed images using the source palette; `tools/insert.py` re-encodes any PNG listed in
`gfx/out/*/manifest.tsv` back into its NitroFS file during the build.
"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ndspy.rom  # noqa: E402
from gfx_oam import Bank  # noqa: E402

ROM_PATH = ROOT / "rom" / "Doki Majo Plus (Japan).nds"
GFX_DIR = ROOT / "gfx"
OUT_DIR = GFX_DIR / "out"
FONT_PNG = ROOT / "fonts" / "en_vwf.png"
FONT_WIDTHS = ROOT / "fonts" / "en_vwf_widths.tsv"

# Pixel font cell size in fonts/en_vwf.png (16 columns x 6 rows of 12x11 cells, ASCII 0x20..0x7E).
CELL_W, CELL_H, COLS = 12, 11, 16


# ---------------------------------------------------------------- Nitro 2D formats

def _u16(data, off):
    return struct.unpack_from("<H", data, off)[0]


def _u32(data, off):
    return struct.unpack_from("<I", data, off)[0]


def parse_nclr(data: bytes):
    """Return list of (r, g, b) 8-bit palette colors from an NCLR (RLCN/TTLP) file."""
    assert data[:4] == b"RLCN", "not an NCLR"
    pos = _u16(data, 12)
    nblocks = _u16(data, 14)
    for _ in range(nblocks):
        magic = data[pos:pos + 4]
        bsz = _u32(data, pos + 4)
        if magic == b"TTLP":
            pal_sz = _u32(data, pos + 16)
            pal_off = _u32(data, pos + 20)
            raw = data[pos + 8 + pal_off:pos + 8 + pal_off + pal_sz]
            cols = []
            for i in range(0, len(raw) - 1, 2):
                c = _u16(raw, i)
                cols.append(tuple(round(((c >> sh) & 31) * 255 / 31) for sh in (0, 5, 10)))
            return cols
        pos += bsz
    raise ValueError("NCLR: no TTLP block")


def parse_ncgr(data: bytes):
    """Return dict(w, h, bpp, linear, data_off, data_size, pixels) for an NCGR/NCBR (RGCN/RAHC)."""
    assert data[:4] == b"RGCN", "not an NCGR/NCBR"
    pos = _u16(data, 12)
    nblocks = _u16(data, 14)
    for _ in range(nblocks):
        magic = data[pos:pos + 4]
        bsz = _u32(data, pos + 4)
        if magic == b"RAHC":
            # Nitro RAHC stores the tile row count before the column count.
            th, tw, fmt, mapping, flags = struct.unpack_from("<HHIII", data, pos + 8)
            char_sz = _u32(data, pos + 24)
            char_off = _u32(data, pos + 28)
            bpp = 4 if fmt == 3 else 8
            # Linear flag is bit 0 of flags (NCBR variants); 0 = 2D 8x8 tiled.
            linear = (flags & 1) != 0
            if not linear and tw == th == 0xFFFF:
                # 1D sprite banks have no intrinsic row length. Choose a
                # rectangular grid of whole tiles without padding the payload.
                tiles, leftover = divmod(char_sz, 8 * bpp)
                if leftover or not tiles:
                    raise ValueError("invalid 1D sprite tile count")
                tw = max(n for n in range(1, 33) if tiles % n == 0)
                th = tiles // tw
            if tw == 0 or tw == 0xFFFF:
                tw = 1
            if th == 0 or th == 0xFFFF:
                th = 1
            w, h = tw * 8, th * 8
            if linear and (w * h * bpp // 8) != char_sz:
                # Fallback for textures with collapsed dimensions.
                h = max(8, (char_sz * 8 // bpp + w - 1) // w)
            data_off = pos + 8 + char_off
            return {
                "w": w, "h": h, "bpp": bpp, "linear": linear,
                "data_off": data_off, "data_size": char_sz,
                "pixels": data[data_off:data_off + char_sz],
            }
        pos += bsz
    raise ValueError("NCGR: no RAHC block")


def indices_to_image(w, h, bpp, linear, pixels, palette):
    """Decode NCGR pixel data into an indexed (P mode) PIL image using `palette` (RGB list)."""
    idx = Image.new("P", (w, h))
    put = idx.load()
    ntiles_x = w // 8
    tile_bytes = 32 if bpp == 4 else 64
    for y in range(h):
        for x in range(w):
            if linear:
                if bpp == 4:
                    bi = (y * w + x) >> 1
                    if bi >= len(pixels):
                        ci = 0
                    else:
                        b = pixels[bi]
                        ci = (b & 0xF) if ((y * w + x) & 1) == 0 else (b >> 4)
                else:
                    bi = y * w + x
                    ci = pixels[bi] if bi < len(pixels) else 0
            else:
                ti = (y // 8) * ntiles_x + (x // 8)
                tb = ti * tile_bytes
                ty, tx = y % 8, x % 8
                if bpp == 4:
                    bi = tb + ty * 4 + (tx >> 1)
                    if bi >= len(pixels):
                        ci = 0
                    else:
                        b = pixels[bi]
                        ci = (b & 0xF) if (tx & 1) == 0 else (b >> 4)
                else:
                    bi = tb + ty * 8 + tx
                    ci = pixels[bi] if bi < len(pixels) else 0
            put[x, y] = ci & 0xFF
    flat = []
    for c in palette:
        flat.extend(c)
    flat.extend([0, 0, 0] * (256 - len(palette)))
    idx.putpalette(flat[:768])
    return idx


def image_to_pixels(img: Image.Image, w: int, h: int, bpp: int, linear: bool) -> bytes:
    """Encode an indexed PNG back into NCGR/NCBR pixel data (nibble/byte layout)."""
    img = img.convert("P")
    if img.size != (w, h):
        raise ValueError(f"image size {img.size} != source {(w, h)}")
    px = img.load()
    maxv = 15 if bpp == 4 else 255
    if bpp == 4:
        out = bytearray((w * h) // 2)
        if linear:
            for y in range(h):
                for x in range(w):
                    v = px[x, y]
                    if v > maxv:
                        raise ValueError(f"palette index {v} > 15 at {(x, y)}")
                    bi = (y * w + x) >> 1
                    if ((y * w + x) & 1) == 0:
                        out[bi] = (out[bi] & 0xF0) | v
                    else:
                        out[bi] = (out[bi] & 0x0F) | (v << 4)
        else:
            ntiles_x = w // 8
            for ti in range((w // 8) * (h // 8)):
                tx0, ty0 = (ti % ntiles_x) * 8, (ti // ntiles_x) * 8
                tb = ti * 32
                for ty in range(8):
                    for tx in range(8):
                        v = px[tx0 + tx, ty0 + ty]
                        if v > maxv:
                            raise ValueError(f"palette index {v} > 15 at {(tx0 + tx, ty0 + ty)}")
                        bi = tb + ty * 4 + (tx >> 1)
                        if (tx & 1) == 0:
                            out[bi] = (out[bi] & 0xF0) | v
                        else:
                            out[bi] = (out[bi] & 0x0F) | (v << 4)
        return bytes(out)
    out = bytearray(w * h)
    if linear:
        for y in range(h):
            for x in range(w):
                out[y * w + x] = px[x, y]
    else:
        ntiles_x = w // 8
        for ti in range((w // 8) * (h // 8)):
            tx0, ty0 = (ti % ntiles_x) * 8, (ti // ntiles_x) * 8
            tb = ti * 64
            for ty in range(8):
                for tx in range(8):
                    out[tb + ty * 8 + tx] = px[tx0 + tx, ty0 + ty]
    return bytes(out)


def reencode_ncgr(orig: bytes, img: Image.Image) -> bytes:
    """Return `orig` with its pixel data replaced by `img` (same dimensions/format)."""
    info = parse_ncgr(orig)
    new_px = image_to_pixels(img, info["w"], info["h"], info["bpp"], info["linear"])
    assert len(new_px) == info["data_size"], (len(new_px), info["data_size"])
    off = info["data_off"]
    out = bytearray(orig)
    out[off:off + info["data_size"]] = new_px
    return bytes(out)


class RomFiles:
    """Tiny NitroFS path -> file id mapper on an ndspy ROM."""

    def __init__(self, rom):
        self.rom = rom
        self.fmap = {}
        self._walk(rom.filenames)

    def _walk(self, folder, prefix=""):
        for i, name in enumerate(folder.files):
            self.fmap[prefix + name] = folder.firstID + i
        for subname, subfolder in folder.folders:
            self._walk(subfolder, prefix + subname + "/")

    def read(self, path: str) -> bytes:
        return bytes(self.rom.files[self.fmap[path]])


# ---------------------------------------------------------------- pixel font

def load_font():
    img = Image.open(FONT_PNG).convert("1")
    px = img.load()
    widths = {}
    # The table has no header. Its first glyph is the ASCII space.
    for line in FONT_WIDTHS.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        ch, w = line.split("\t")
        widths[ch] = int(w)
    glyphs = {}
    for code in range(0x20, 0x7F):
        ch = chr(code)
        idx = code - 0x20
        cx, cy = (idx % COLS) * CELL_W, (idx // COLS) * CELL_H
        pts = []
        for y in range(CELL_H):
            for x in range(CELL_W):
                if px[cx + x, cy + y]:
                    pts.append((x, y))
        glyphs[ch] = (pts, widths[ch])
    return glyphs


def text_mask(text: str, font: dict, tracking: int = 1, scale_x: float = 1.0, scale_y: float = 1.0, bold: bool = False):
    """Return set of (x,y) pixels for `text`, cropped to its ink bounding box."""
    pts = []
    cursor = 0
    for ch in text:
        if ch not in font:
            raise ValueError(f"unsupported character {ch!r}")
        gpts, adv = font[ch]
        for gx, gy in gpts:
            pts.append((cursor + gx, gy))
        cursor += adv + tracking
    if not pts:
        return set(), 0, 0
    pset = set(pts)
    minx = min(p[0] for p in pts)
    miny = min(p[1] for p in pts)
    maxx = max(p[0] for p in pts)
    maxy = max(p[1] for p in pts)
    src_w, src_h = maxx - minx + 1, maxy - miny + 1
    out_w = max(1, round(src_w * scale_x))
    out_h = max(1, round(src_h * scale_y))
    mask = set()
    for oy in range(out_h):
        sy = miny + min(src_h - 1, int(oy / scale_y))
        for ox in range(out_w):
            sx = minx + min(src_w - 1, int(ox / scale_x))
            if (sx, sy) in pset:
                mask.add((ox, oy))
    if bold:
        mask |= {(x + 1, y) for x, y in mask}
    xs = [p[0] for p in mask]
    ys = [p[1] for p in mask]
    minx, miny = min(xs), min(ys)
    mask = {(x - minx, y - miny) for x, y in mask}
    out_w = max(xs) - minx + 1
    out_h = max(ys) - miny + 1
    return mask, out_w, out_h


def dilate(mask: set, radius: int = 1) -> set:
    out = set()
    for x, y in mask:
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if dx * dx + dy * dy <= radius * radius + 1:
                    out.add((x + dx, y + dy))
    return out


def draw_word(im: Image.Image, text: str, box: tuple, style: dict, font: dict):
    """Draw `text` centered in box=(x,y,w,h) with outline + gradient fill from `style`."""
    x0, y0, bw, bh = box
    sx = style.get("scale_x", 1.0)
    sy = style.get("scale_y", 1.0)
    tracking = style.get("tracking", 1)
    mask, mw, mh = text_mask(text, font, tracking=tracking, scale_x=sx, scale_y=sy, bold=style.get("bold", False))
    ol = style.get("outline", 1)
    total_w = mw + 2 * ol
    total_h = mh + 2 * ol
    if total_w > bw or total_h > bh:
        raise ValueError(f"text {text!r} ({total_w}x{total_h}) does not fit box {bw}x{bh}")
    ox = x0 + (bw - total_w) // 2 + ol
    oy = y0 + (bh - total_h) // 2 + ol
    # Map mask to image coordinates.
    body = {(ox + x, oy + y) for x, y in mask}
    outline = dilate(body, radius=ol) if ol else set()
    px = im.load()
    # Clear the box first, then paint outline, then body with optional bevel.
    im.paste(style.get("background_idx", 0), (x0, y0, x0 + bw, y0 + bh))
    for x, y in outline:
        px[x, y] = style["outline_idx"]
    fill = style["fill_idx"]
    hi = style.get("highlight_idx", fill)
    lo = style.get("shade_idx", fill)
    grad = style.get("gradient_idx")
    for x, y in body:
        if grad is not None:
            t = (y - oy) / max(1, mh - 1)
            v = int(round(t * (len(grad) - 1)))
            px[x, y] = grad[v]
        else:
            # Simple bevel: top/left edge pixels lighter, bottom/right edge darker.
            up = (x, y - 1) in body
            left = (x - 1, y) in body
            down = (x, y + 1) in body
            right = (x + 1, y) in body
            if hi != fill and (not up or not left):
                px[x, y] = hi
            elif lo != fill and (not down or not right):
                px[x, y] = lo
            else:
                px[x, y] = fill


# ---------------------------------------------------------------- group definitions

def build_g3(tsv: dict, files: RomFiles):
    """G3: Game Over buttons (`Interface_05_01_m.NCBR`, linear 4bpp 256x256).

    Atlas rows 43..60 and 67..84 hold [cursor] + two words at x 17..61 (retry) and 68..131 (title);
    row 1 uses palette 1's white outline/blue fill indices, row 2 its dark outline/cyan fill indices.
    """
    src = "_Data/GameOver/OBJ/Interface_05_01_m.NCBR"
    pal_path = "_Data/GameOver/OBJ/Interface_05_01_m.NCLR"
    orig = files.read(src)
    palette = parse_nclr(files.read(pal_path))
    info = parse_ncgr(orig)
    im = indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], palette)
    font = load_font()
    words = {
        "retry": tsv["retry"],
        "title": tsv["title"],
    }
    boxes = [
        # (id, box x,y,w,h, style)
        ("retry", (3, 43, 59, 18), {"outline": 1, "outline_idx": 15, "fill_idx": 2, "highlight_idx": 6, "shade_idx": 2, "scale_x": 1.0, "scale_y": 1.0, "bold": True}),
        ("title", (68, 43, 64, 18), {"outline": 1, "outline_idx": 15, "fill_idx": 2, "highlight_idx": 6, "shade_idx": 2, "scale_x": 1.0, "scale_y": 1.0, "bold": True}),
        ("retry", (3, 67, 59, 18), {"outline": 1, "outline_idx": 1, "fill_idx": 11, "highlight_idx": 11, "shade_idx": 9, "scale_x": 1.0, "scale_y": 1.0, "bold": True}),
        ("title", (68, 67, 64, 18), {"outline": 1, "outline_idx": 1, "fill_idx": 11, "highlight_idx": 11, "shade_idx": 9, "scale_x": 1.0, "scale_y": 1.0, "bold": True}),
    ]
    for wid, box, style in boxes:
        draw_word(im, words[wid], box, style, font)
    return [(src, "Interface_05_01_m.png", im)]


def draw_atlas(src, tsv, files, labels, clear=()):
    """Draw a linear texture. Boxes use x, y, width, height in source pixels."""
    info = parse_ncgr(files.read(src))
    palette = parse_nclr(files.read(src[:-4] + "NCLR"))
    im = indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], palette)
    font = load_font()
    for x, y, w, h in clear:
        im.paste(0, (x, y, x + w, y + h))
    for key, box, style in labels:
        draw_word(im, tsv[key], box, style, font)
    return [(src, Path(src).stem + ".png", im)]


def build_g1(tsv, files):
    src = "_Data/MainTitle/OBJData/MainTitle01_01.NCBR"
    # Two columns of five cells and a separate Free Sweet button at the bottom.
    keys = ("new_game", "continue", "extra", "gallery", "extra_episode",
            "survival", "free_witch_check", "options", "encyclopedia", "star_radish")
    style = dict(outline_idx=15, fill_idx=2, scale_y=1.75, bold=True,
                 gradient_idx=[14, 12, 10, 8, 6, 4, 2, 2])
    labels = []
    for i, key in enumerate(keys):
        box = (128 * (i // 5), 24 * (i % 5), 128, 24)
        face = dict(style, tracking=0, bold=False) if key == "encyclopedia" else style
        labels.append((key, box, face))
    # The last button samples x=0..87 only (MainTitle01_01.dat, cells 20/21).
    labels.append(("free_sweet", (0, 232, 88, 24), style))
    return draw_atlas(src, tsv, files, labels)


def build_g4(tsv, files):
    src = "_Data/AdvMove/DayInfo/Interface_00_04_m.NCBR"
    # 午前 and 午後 share 午. Put the clock labels on 前 and 後 instead.
    # 放課後 also draws 後, so PM doubles as a badge after After School.
    after, school = tsv["after_school"].split(" ", 1)
    style = dict(outline_idx=1, fill_idx=11, scale_y=2, gradient_idx=[3, 5, 7, 9, 10, 11])
    labels = [
        ("am", (216, 128, 32, 32), dict(style, scale_x=1.25)),
        ("pm", (184, 192, 32, 32), dict(style, scale_x=1.25)),
        ("after", (184, 160, 28, 32), dict(style, tracking=0)),
        ("school", (216, 160, 32, 32), dict(style, tracking=0)),
        ("day_suffix", (221, 192, 27, 32), style),
    ]
    clear = [(184, 128, 32, 32), (184, 160, 32, 32), (216, 192, 32, 32), (184, 224, 32, 32)]
    return draw_atlas(src, dict(tsv, after=after, school=school), files, labels, clear)


def build_g5(tsv, files):
    """Map wings. The 48px clock needs narrower letters than the menu."""
    src = "_Data/AdvMove/MenuIcon/Interface_00_00_m.NCBR"
    style = dict(outline_idx=10, fill_idx=15, background_idx=14, scale_y=1.25)
    labels = [(key, (2, 6 + i * 32, 66, 15), style)
              for i, key in enumerate(("menu", "items", "data", "options"))]
    outputs = draw_atlas(src, tsv, files, labels)
    im = outputs[0][2]
    clock = compact_font()
    for i, key in enumerate(("am", "pm", "after_school", "midnight")):
        draw_word(im, tsv[key].upper(), (122, 6 + i * 32, 48, 15), dict(style, scale_y=2), clock)
    return outputs


def compact_font():
    # Compact clock capitals, doubled vertically. Each integer encodes
    # one row, most significant bit on the left. Only M and N need 5 columns.
    rows = {
        "A": (2, 5, 7, 5, 5), "C": (7, 4, 4, 4, 7), "D": (6, 5, 5, 5, 6),
        "E": (7, 4, 6, 4, 7), "F": (7, 4, 6, 4, 4), "G": (7, 4, 5, 5, 7),
        "H": (5, 5, 7, 5, 5), "I": (7, 2, 2, 2, 7), "L": (4, 4, 4, 4, 7),
        "M": (17, 27, 21, 17, 17), "N": (17, 25, 21, 19, 17), "O": (7, 5, 5, 5, 7),
        "P": (7, 5, 7, 4, 4), "R": (6, 5, 6, 5, 5), "S": (7, 4, 7, 1, 7),
        "T": (7, 2, 2, 2, 2),
        "B": (6, 5, 6, 5, 6), "K": (5, 5, 6, 5, 5), "U": (5, 5, 5, 5, 7),
        "V": (5, 5, 5, 5, 2), "W": (17, 17, 21, 27, 17), "Y": (5, 5, 2, 2, 2),
    }
    clock = {" ": ([], 1)}
    for c, bits in rows.items():
        width = max(bits).bit_length()
        clock[c] = ([(x, y) for y, row in enumerate(bits) for x in range(width)
                     if row & (1 << (width - 1 - x))], width)
    return clock


def map_bank(files, number):
    base = f"_Data/AdvMove/MenuIcon/Interface_00_{number:02d}_m."
    src = base + "NCGR"
    palette = parse_nclr(files.read(base + "NCLR"))
    info = parse_ncgr(files.read(src))
    atlas = indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], palette)
    return src, Bank(atlas, palette, files.read(base + "NCER"))


def map_labels(tsv, files, number, labels):
    src, bank = map_bank(files, number)
    normal, compact = load_font(), compact_font()
    for i, key, selected, narrow in labels:
        im = bank.extract(i)
        style = dict(outline_idx=15 if selected else 1, fill_idx=1 if selected else 15,
                     tracking=1 if narrow else 0, scale_y=2 if narrow else 1.25)
        text = tsv[key].upper() if narrow else tsv[key]
        draw_word(im, text, (0, 0, *im.size), style, compact if narrow else normal)
        bank.insert(i, im)
    return [(src, Path(src).stem + ".png", bank.atlas)]


def build_g6(tsv, files):
    """Option tabs, buttons in both states, and labels. Leave BGM/SE/VOICE intact."""
    buttons = ("system", "sound", "single", "double", "slow", "normal",
               "fast", "easy", "normal", "hard", "split", "linked")
    labels = [(2 * i + state, key, bool(state), i >= 4)
              for i, key in enumerate(buttons) for state in (0, 1)]
    labels.extend((i, key, False, False) for i, key in
                  [(24, "mode"), (25, "speed"), (26, "difficulty"), (27, "display"), (31, "message")])
    return map_labels(tsv, files, 2, labels)


def build_g7(tsv, files):
    """Data screen tabs. Cells 0-14 contain the collectible animations."""
    labels = [(i, "panda" if i < 17 else "kimo", i % 2 == 0, True) for i in range(15, 19)]
    return map_labels(tsv, files, 3, labels)



def build_g8(tsv, files):
    """AdvMap area names baked into the winged upper-screen backdrops."""
    outputs = []
    font = load_font()
    for area, text in tsv.items():
        name = f"AreaBg{area}_00_s"
        path = "_Data/AdvMove/MainBack/" + name
        # These 8bpp maps have no flipped or shared tiles.
        screen = files.read(path + ".NSCR")
        if struct.unpack_from("<768H", screen, 36) != tuple(range(768)):
            raise ValueError(f"{name}: expected a direct 32x24 tile map")
        info = parse_ncgr(files.read(path + ".NCGR"))
        palette = parse_nclr(files.read(path + ".NCLR"))
        im = indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], palette)

        def color(r, g, b):
            # Each painting has its own quantized palette. Skip transparent index 0.
            return min(range(1, len(palette)), key=lambda i: sum(
                (a - v) ** 2 for a, v in zip(palette[i], (r, g, b))))

        dev = area == "00_06"
        mask, w, h = text_mask(text, font, tracking=0, scale_x=2, scale_y=2)
        if w > 168 or h > 22:
            raise ValueError(f"{name}: {text!r} too large ({w}x{h})")
        # A pointed enamel plate covers the baked-in characters and their glow.
        # The development placeholder has a full-width caption and no wings.
        cy = 94 if dev else 90
        radius = 144 if dev else max(81, w // 2 + 17)
        draw = ImageDraw.Draw(im)
        navy, blue = color(24, 8, 72), color(40, 49, 143)
        cyan, white = color(66, 231, 255), color(255, 255, 255)
        for inset, ink in enumerate((navy, cyan, white, blue, navy)):
            x, y = radius - inset, 19 - inset
            for dy in range(-y, y + 1):
                span = x - abs(dy) // 2
                draw.line((128 - span, cy + dy, 127 + span, cy + dy), ink)
        for x in (128 - radius + 10, 127 + radius - 10):
            draw.polygon([(x, cy - 6), (x + 3, cy), (x, cy + 6), (x - 3, cy)], cyan)
            draw.line((x - 3, cy, x + 3, cy), white)
            draw.line((x, cy - 3, x, cy + 3), white)
        pixels = im.load()
        for ink, dx, dy in [(color(255, 99, 247), 1, 2), (white, 0, 0)]:
            for x, y in mask:
                pixels[128 - w // 2 + x + dx, cy - 1 - h // 2 + y + dy] = ink
        outputs.append((path + ".NCGR", name + ".png", im))
    return outputs


def build_g9(tsv, files):
    src = "_Data/BackUp/OBJData/Interface_06_01_m.NCBR"
    style = dict(outline_idx=4, fill_idx=15, background_idx=14, scale_y=1.5)
    return draw_atlas(src, tsv, files, [
        ("save", (7, 190, 44, 15), style),
        ("load", (7, 222, 44, 15), style),
    ])


def sprite_bank(files, stem, palette_stem=None):
    src = stem + ".NCGR"
    palette = parse_nclr(files.read((palette_stem or stem) + ".NCLR"))
    info = parse_ncgr(files.read(src))
    atlas = indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], palette)
    return src, Bank(atlas, palette, files.read(stem + ".NCER"), bpp=info["bpp"])


def search_bank(files, number):
    # The action buttons share the nameplates' extended palette, using bank 1.
    base = "_Data/Search/Interface_02_"
    return sprite_bank(files, f"{base}{number:02d}_s", base + "00_s")


def build_g11(tsv, files):
    font = load_font()
    names = ("akuji", "lulu", "maho", "maria", "renge", "ayame", "yuma", "merry", "eve", "noel")
    actions = ("examine", "take", "log", "stroke")
    outputs = []
    for number, start, keys, box, paper, outline, ink in (
        (0, 25, names, (2, 7, 77, 13), 201, 1, 255),
        (3, 0, actions, (46, 9, 44, 13), 252, 241, 254),
    ):
        src, bank = search_bank(files, number)
        style = dict(background_idx=paper, outline_idx=outline, fill_idx=ink, tracking=0)
        for i, key in enumerate(keys, start):
            im = bank.extract(i)
            draw_word(im, tsv[key], box, style, font)
            bank.insert(i, im)
        outputs.append((src, Path(src).stem + ".png", bank.atlas))
    return outputs


def build_g12(tsv, files):
    src = "_Data/Talk/Interface_00_00_00_m.NCBR"
    style = dict(outline_idx=2, fill_idx=154, scale_y=1.5)
    return draw_atlas(src, tsv, files, [
        ("reverse_panda", (0, 147, 85, 14), dict(style, tracking=0)),
        ("data", (3, 183, 39, 15), dict(style, background_idx=34)),
    ])


def dictionary_labels(bank, tsv, word, dictionary, box):
    narrow = box[2] < 49
    font = compact_font() if narrow else load_font()
    style = dict(fill_idx=1, outline=0, scale_y=2 if narrow else 1, tracking=1 if narrow else 0)
    for i, key in ((word, "word"), (dictionary, "dictionary")):
        im = bank.extract(i)
        text = tsv[key].upper() if narrow else tsv[key]
        draw_word(im, text, box, style, font)
        bank.insert(i, im)


def build_g13(tsv, files):
    base = "_Data/Talk/Interface_"
    src, book = sprite_bank(files, base + "11_01_s")
    im = book.extract(0)
    draw_word(im, tsv["heartbeat"], (2, 5, 114, 13),
              dict(background_idx=9, outline_idx=2, fill_idx=11, scale_y=1.25), load_font())
    book.insert(0, im)
    dictionary_labels(book, tsv, 14, 13, (0, 0, 44, 10))
    battle_src, battle = sprite_bank(files, base + "13_02_00_s", base + "13_02_s")
    im = battle.extract(0)
    draw_word(im, tsv["battle"], (2, 7, 77, 13),
              dict(background_idx=246, outline_idx=223, fill_idx=255, scale_y=1.25), load_font())
    battle.insert(0, im)
    # The live dictionary uses a second copy with wider labels in reverse order.
    dic_src, dic = sprite_bank(files, "_Data/Sweet/DicImg/Interface_11_02_01_s")
    dictionary_labels(dic, tsv, 12, 13, (0, 4, 50, 12))
    return [(path, Path(path).stem + ".png", bank.atlas)
            for path, bank in ((src, book), (battle_src, battle), (dic_src, dic))]


def build_g14(tsv, files):
    src = "_Data/Talk/SweetSelect/Interface_10_00_m.NCBR"
    labels = []
    for y, ink, edge in ((80, 1, 15), (96, 15, 1)):
        style = dict(fill_idx=ink, outline_idx=edge, scale_y=1.25)
        labels.extend([("yes", (152, y, 28, 14), style), ("no", (184, y, 41, 14), style)])
    outputs = draw_atlas(src, tsv, files, labels)
    # Keep the X icon on the left and the capsule's round right end.
    draw_word(outputs[0][2], tsv["reset"].upper(), (174, 240, 46, 13),
              dict(background_idx=11, fill_idx=15, outline=0, scale_y=2), compact_font())
    return outputs


def build_g15(tsv, files):
    font = load_font()
    outputs = []
    rooms = ("maho", "maria", "renge", "ayame", "yuma", "eve", "merry", "librarian", "kiara", "lulu")
    edges = (204, 49, 197, 1, 1, 70, 73, 98, 233, 52)
    for i, (key, edge) in enumerate(zip(rooms, edges)):
        base = f"_Data/Talk/SweetSelect/Interface_10_{i:02d}_s."
        # All ten NSCRs address the atlas once, in scan order.
        if files.read(base + "NSCR")[36:] != struct.pack("<768H", *range(768)):
            raise ValueError(f"unexpected tilemap for {key}")
        output, = draw_atlas(base + "NCGR", {}, files, [])
        im = output[2]
        # The original lettering is baked into the background. Cover its
        # halo too, using each character's own outline colour as the ribbon.
        left = 22 if key == "lulu" else 60
        box = (left, 146, 246 - left, 34)
        style = dict(background_idx=edge, fill_idx=255, outline=0, tracking=1,
                     bold=True, scale_x=1.25, scale_y=2)
        draw_word(im, tsv[key], box, style, font)
        for y in (148, 177):
            im.paste(255, (left + 2, y, 244, y + 1))
        outputs.append(output)
    return outputs


def build_g16(tsv, files):
    src, bank = sprite_bank(files, "_Data/FreeSweetSelect/Interface_17_00_s")
    for i, key in enumerate(("visits", "love")):
        im = bank.extract(i)
        draw_word(im, tsv[key], (0, 0, 78, 21),
                  dict(fill_idx=255, outline_idx=202, outline=2, scale_x=2, scale_y=2), load_font())
        bank.insert(i, im)
    # Visits already gives the unit, so the trailing Japanese counter 回
    # becomes transparent. The three digit sprites remain untouched.
    im = bank.extract(13)
    im.paste(0, (0, 0, *im.size))
    bank.insert(13, im)
    return [(src, Path(src).stem + ".png", bank.atlas)]


def build_g18(tsv, files):
    return draw_atlas("_Data/Trial/TrialItem/Interface_01_00_m.NCBR", tsv, files, [
        ("items", (42, 6, 56, 16), dict(background_idx=109, outline_idx=13,
                                        fill_idx=144, scale_x=1.5, scale_y=1.5)),
    ])


def build_g19(tsv, files):
    base = "_Data/FreeTrial/OBJData/Interface_14_"
    src, bank = sprite_bank(files, base + "03_s", base + "01_s")
    font = load_font()
    names = ("maho", "maria", "renge", "ayame", "yuma", "eve", "merry", "noel", "kiara")
    for i, key in enumerate(names):
        im = bank.extract(i)
        draw_word(im, tsv[key], (1, 6, 79, 15),
                  dict(background_idx=252, outline_idx=240, fill_idx=255, tracking=0, scale_y=1.25), font)
        bank.insert(i, im)
    return [(src, Path(src).stem + ".png", bank.atlas)]


def build_g20(tsv, files):
    font = load_font()
    base = "_Data/ExtraMode/OBJData/Interface_09_02_"
    keys = ("header", "maho", "maria", "renge", "ayame", "yuma", "eve", "merry", "noel", "kiara")
    edges = (241, 211, 93, 168, 3, 2, 113, 150, 158, 228)
    outputs = []
    for i, (key, edge) in enumerate(zip(keys, edges)):
        src, bank = sprite_bank(files, base + f"{i:02d}_s", base + "00_s")
        im = bank.extract(0)
        if i == 0:
            draw_word(im, tsv[key], (2, 6, 125, 15),
                      dict(background_idx=253, outline_idx=edge, fill_idx=255, scale_x=1.5, scale_y=1.25), font)
        else:
            # The portraits use the header palette, including a different
            # white index on Kiara's card. Preserve the corner ornaments.
            draw_word(im, tsv[key], (16, 74, 89, 21),
                      dict(background_idx=edge, fill_idx=254 if key == "kiara" else 255,
                           outline=0, tracking=0, scale_y=1.5), font)
        bank.insert(0, im)
        outputs.append((src, Path(src).stem + ".png", bank.atlas))
    return outputs


def linear_cell(files, stem, regions, bpp=8):
    """Read the first cell of an NCBR, one linear rectangle per object."""
    from gfx_oam import cells
    src = stem + ".NCBR"
    info = parse_ncgr(files.read(src))
    first, *rest = cells(files.read(stem + ".NCER"), bpp)
    if not info["linear"] or info["bpp"] != bpp or info["w"] != 8:
        raise ValueError(f"unexpected label texture {src}")
    # Assert that each strip owns a contiguous, unshared run of pixels.
    tiles = []
    for x, y, width, height in regions:
        for dy in range(y, y + height, 8):
            for dx in range(x, x + width, 8):
                tiles.append((dx, dy, len(tiles), 0))
    if first != (0, tiles) or any(t < len(tiles) for _, row in rest for _, _, t, _ in row):
        raise ValueError(f"unexpected label layout {src}")
    atlas = draw_atlas(src, {}, files, [])[0][2]
    im = Image.new("P", (max(x+w for x,y,w,h in regions), max(y+h for x,y,w,h in regions)))
    im.putpalette(atlas.getpalette())
    cursor = 0
    for x, y, w, h in regions:
        end = cursor + w*h//8
        pixels = atlas.crop((0, cursor, 8, end)).tobytes()
        im.paste(Image.frombytes("P", (w, h), pixels), (x, y))
        cursor = end
    return src, atlas, im


def pack_cell(src, atlas, im, regions):
    cursor = 0
    for x, y, w, h in regions:
        raw = im.crop((x, y, x + w, y + h)).tobytes()
        atlas.paste(Image.frombytes("P", (8, w*h//8), raw), (0, cursor))
        cursor += w*h//8
    return src, Path(src).stem + ".png", atlas


def build_g21(tsv, files):
    base = "_Data/Book/Sub/Interface_16_"
    font = load_font()
    if files.read(base + "00_s.NSCR")[36:] != struct.pack("<768H", *range(768)):
        raise ValueError("unexpected Book tilemap")
    bg = draw_atlas(base + "00_s.NCGR", tsv, files, [
        ("touch", (162, 67, 88, 41), dict(background_idx=196, outline=0, fill_idx=255, scale_y=1.5)),
    ])
    src, bank = sprite_bank(files, base + "01_s")
    im = bank.extract(0)
    title, noun = tsv["title"].rsplit(" ", 1)
    for y, line in ((2, title), (14, noun)):
        draw_word(im, line, (0, y, 80, 12), dict(background_idx=13, fill_idx=3, outline=0), font)
    bank.insert(0, im)
    for i, key, box in ((17, "touch", (0, 0, 80, 40)), (18, "exit", (4, 0, 248, 16)),
                        (19, "yes", (9, 4, 54, 16)), (20, "no", (9, 4, 54, 16))):
        im = bank.extract(i)
        style = (dict(outline_idx=14, fill_idx=3, scale_y=1.5) if i == 17 else
                 dict(background_idx=11, fill_idx=15, outline=0, scale_y=1.25))
        draw_word(im, tsv[key], box, style, font)
        bank.insert(i, im)
    return bg + [(src, Path(src).stem + ".png", bank.atlas)]


BOOK_ORDER = ("akuji", "lulu", "maho", "maria", "renge", "ayame", "yuma", "merry", "eve",
              "noel", "kiara", "chiyo", "yukari", "erika", "omina", "minami", "clerk",
              "teacher", "shino", "genta", "masaru", "kuro")


def build_g22(tsv, files):
    regions = ((0, 0, 64, 32), (64, 0, 32, 32), (96, 0, 16, 32))
    font = load_font()
    # Keep the full surname even on Omina's plate.
    font[" "] = ([], 2)
    outputs = []
    for i, key in enumerate(BOOK_ORDER):
        stem = f"_Data/Book/Main/Interface_16_01_{i:02d}_m"
        src, atlas, im = linear_cell(files, stem, regions)
        # Each portrait has its own palette. Match the ribbon's ink by RGB.
        ink = im.palette.colors[(0, 132, 255)]
        paper = im.getpixel((0, 10))
        style = dict(background_idx=paper, outline=0, fill_idx=ink, tracking=0, scale_y=1.25)
        draw_word(im, tsv[key], (0, 6, 81, 15), style, font)
        outputs.append(pack_cell(src, atlas, im, regions))
    return outputs


PROFILE_REGIONS = [(x, y + dy, w, h) for y in (0, 64, 128) for x, dy, w, h in (
    (0, 0, 64, 64), (64, 0, 64, 64), (128, 0, 8, 32), (128, 32, 8, 32))]


def draw_profile(im, rows):
    font = load_font()
    font[" "] = ([], 2)
    im.paste(15, (5, 21, 128, 178))
    y = 22
    for label, value in rows:
        lines = [""]
        for word in value.split():
            line = (lines[-1] + " " + word).strip()
            if text_mask(line, font, tracking=0)[1] > 81:
                lines.append(word)
            else:
                lines[-1] = line
        if y + len(lines)*13 > 178:
            raise ValueError(f"profile overflow at {value}")
        for x, width, text in [(6, 38, label)] + [(46, 81, line) for line in lines]:
            if text:
                mask, w, h = text_mask(text, font, tracking=0)
                if w > width or h > 11:
                    raise ValueError(f"profile field too large: {text}")
                for u, v in mask:
                    im.putpixel((x + u, y + v + (12-h)//2), 1)
            if x == 46:
                y += 13
        im.paste(2, (6, y-1, 127, y))


def build_g23(tsv, files):
    names = read_tsv("g22")
    outputs = []
    jobs = {"eve", "noel", "kiara", "teacher", "shino", "genta"}
    for i, key in enumerate(BOOK_ORDER):
        stem = f"_Data/Book/Main/Interface_16_02_{i:02d}_m"
        src, atlas, im = linear_cell(files, stem, PROFILE_REGIONS, 4)
        fields = ["born", "height", "weight", "blood", "job" if key in jobs else "club", "likes", "hates"]
        if key == "lulu":
            fields[3:5] = ["hobby", "skill"]
        rows = [(tsv["name"], names[key])]
        if key == "kuro":
            # The original is a single placeholder line.
            rows = [("", tsv[key])]
        else:
            rows.extend((tsv[field], value) for field, value in zip(fields, tsv[key].split("|"), strict=True))
        draw_profile(im, rows)
        outputs.append(pack_cell(src, atlas, im, PROFILE_REGIONS))
    return outputs


def build_g32(tsv, files):
    regions = ((0, 0, 64, 32), (64, 0, 64, 32), (128, 0, 16, 32))
    src, atlas, im = linear_cell(files, "_Data/CharaBustUp/TalkChara_98_05", regions)
    draw_word(im, tsv["academy"], (8, 5, 128, 20),
              dict(background_idx=64, fill_idx=255, outline=0, tracking=0, scale_y=1.5), load_font())
    return [pack_cell(src, atlas, im, regions)]


GROUPS = {
    "g1": {"title": "G1 Title menu", "build": build_g1},
    "g3": {"title": "G3 Game Over buttons", "build": build_g3},
    "g4": {"title": "G4 Day and time", "build": build_g4},
    "g5": {"title": "G5 Map menu and clock", "build": build_g5},
    "g6": {"title": "G6 Options", "build": build_g6},
    "g7": {"title": "G7 Collectible tabs", "build": build_g7},
    "g8": {"title": "G8 Map area names", "build": build_g8},
    "g9": {"title": "G9 Save and Load", "build": build_g9},
    "g11": {"title": "G11 Search names and actions", "build": build_g11},
    "g12": {"title": "G12 Reverse Panda and Data", "build": build_g12},
    "g13": {"title": "G13 Talk headers and dictionary selectors", "build": build_g13},
    "g14": {"title": "G14 Sweet confirmation and reset", "build": build_g14},
    "g15": {"title": "G15 Sweet room cards", "build": build_g15},
    "g16": {"title": "G16 Sweet visit and love counters", "build": build_g16},
    "g18": {"title": "G18 Witch Check item header", "build": build_g18},
    "g19": {"title": "G19 Free Witch Check nameplates", "build": build_g19},
    "g20": {"title": "G20 Extra Episode header and portraits", "build": build_g20},
    "g21": {"title": "G21 Encyclopedia controls", "build": build_g21},
    "g22": {"title": "G22 Encyclopedia nameplates", "build": build_g22},
    "g23": {"title": "G23 Encyclopedia profiles", "build": build_g23},
    "g32": {"title": "G32 Academy sign", "build": build_g32},
}


# ---------------------------------------------------------------- driver

def read_tsv(group: str) -> dict:
    path = GFX_DIR / f"{group}.tsv"
    rows = {}
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].split("\t")[:3] != ["id", "jp", "en"]:
        raise ValueError(f"{path}: header must be id<TAB>jp<TAB>en")
    for ln, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        cols = line.split("\t")
        if len(cols) < 3:
            raise ValueError(f"{path}:{ln}: expected 3 columns, got {len(cols)}")
        gid, jp, en = cols[0], cols[1], cols[2]
        if gid in rows:
            raise ValueError(f"{path}:{ln}: duplicate id {gid}")
        if not en.strip():
            raise ValueError(f"{path}:{ln}: empty English for {gid}")
        if not all(32 <= ord(c) < 127 for c in en):
            raise ValueError(f"{path}:{ln}: non-ASCII English for {gid}")
        rows[gid] = en
    return rows


def apply_outputs(rom, fmap) -> int:
    """Write every `gfx/out/<group>/manifest.tsv` PNG back into its NitroFS source file."""
    written = 0
    out_root = OUT_DIR
    if not out_root.is_dir():
        return 0
    for man in sorted(out_root.glob("*/manifest.tsv")):
        for ln, line in enumerate(man.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            parts = line.split("\t")
            if len(parts) != 2:
                raise ValueError(f"{man}:{ln}: expected target<TAB>png")
            src, name = parts
            if src not in fmap:
                raise ValueError(f"{man}:{ln}: unknown NitroFS path {src}")
            png = man.parent / name
            if not png.is_file():
                raise FileNotFoundError(f"{man}:{ln}: missing {png}")
            orig = bytes(rom.files[fmap[src]])
            new = reencode_ncgr(orig, Image.open(png))
            rom.files[fmap[src]] = new
            written += 1
    return written


def cmd_build(groups):
    rom = ndspy.rom.NintendoDSRom(ROM_PATH.read_bytes())
    files = RomFiles(rom)
    for g in groups:
        spec = GROUPS[g]
        tsv = read_tsv(g)
        outputs = spec["build"](tsv, files)
        outdir = OUT_DIR / g
        outdir.mkdir(parents=True, exist_ok=True)
        manifest = []
        for src, name, im in outputs:
            p = outdir / name
            im.save(p)
            manifest.append(f"{src}\t{name}")
        (outdir / "manifest.tsv").write_text("\n".join(manifest) + "\n", encoding="utf-8", newline="\n")
        print(f"{g}: wrote {len(outputs)} image(s) to {outdir.relative_to(ROOT)}")


def cmd_check(groups):
    rom = ndspy.rom.NintendoDSRom(ROM_PATH.read_bytes())
    files = RomFiles(rom)
    errors = 0
    for g in groups:
        spec = GROUPS[g]
        try:
            tsv = read_tsv(g)
            outputs = spec["build"](tsv, files)
        except Exception as e:  # noqa: BLE001
            print(f"{g}: FAIL {e}")
            errors += 1
            continue
        outdir = OUT_DIR / g
        man = outdir / "manifest.tsv"
        if not man.is_file():
            print(f"{g}: FAIL missing {man.relative_to(ROOT)}")
            errors += 1
            continue
        listed = {}
        for line in man.read_text(encoding="utf-8").splitlines():
            if line.strip():
                src, name = line.split("\t")
                listed[src] = name
        for src, name, im in outputs:
            p = outdir / name
            if listed.get(src) != name:
                print(f"{g}: FAIL manifest missing {src} -> {name}")
                errors += 1
                continue
            if not p.is_file():
                print(f"{g}: FAIL missing output {p.relative_to(ROOT)}")
                errors += 1
                continue
            gen = Image.open(p).convert("P")
            if bytes(gen.tobytes()) != bytes(im.tobytes()):
                print(f"{g}: FAIL {p.relative_to(ROOT)} is stale (re-run gfx.py build {g})")
                errors += 1
                continue
            new_rom_bytes = reencode_ncgr(files.read(src), gen)
            if len(new_rom_bytes) != len(files.read(src)):
                print(f"{g}: FAIL re-encode size mismatch for {src}")
                errors += 1
        print(f"{g}: {'OK' if errors == 0 else 'problems'}")
    sys.exit(1 if errors else 0)


def cmd_sources():
    for g in sorted(GROUPS):
        print(f"{g}\t{GROUPS[g]['title']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "check", "sources"])
    ap.add_argument("groups", nargs="*")
    args = ap.parse_args(argv)
    groups = args.groups or sorted(GROUPS)
    for g in groups:
        if g not in GROUPS:
            raise SystemExit(f"unknown group {g} (known: {', '.join(sorted(GROUPS))})")
    if args.cmd == "sources":
        cmd_sources()
    elif args.cmd == "build":
        cmd_build(groups)
    else:
        cmd_check(groups)


if __name__ == "__main__":
    main()
