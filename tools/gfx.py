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
        sy = miny + (oy * src_h) // out_h
        for ox in range(out_w):
            sx = minx + (ox * src_w) // out_w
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

def linear_objects(data, cell, count_expected, palette):
    """Read 4bpp NCBR objects. Offsets are rows of the 8-pixel-wide atlas."""
    from gfx_oam import SIZES
    count, flags, offset, mapping = struct.unpack_from("<HHII", data, 24)
    if data[:4] != b"RECN" or count != count_expected:
        raise ValueError("unexpected linear cell bank")
    stride = 16 if flags & 1 else 8
    table = 24 + offset
    n, _, rel = struct.unpack_from("<HHI", data, table + stride * cell)
    pos = table + stride * count + rel
    for a, b, c in struct.iter_unpack("<HHH", data[pos:pos + 6*n]):
        if a & 0x2100 or b & 0x3000 or c >> 12 != palette:
            raise ValueError("unexpected linear object mode")
        yield ((b + 256) % 512 - 256, (a + 128) % 256 - 128,
               *SIZES[a >> 14][b >> 14], ((c & 1023) << mapping) * 8)


def chapter_lettering(label, width, height, outline, font, heading):
    im = Image.new("P", (width, height))
    lines = label.split("|")
    step = height // len(lines)
    for i, text in enumerate(lines):
        # Keep a white keyline outside the original bright pink border.
        size = text_mask(text, font, tracking=1)[1]
        sx = min(2 if heading else 2.5, (width - 9) / size)
        mask, w, h = text_mask(text, font, tracking=1, scale_x=sx, scale_y=2.75, bold=True)
        if w + 6 > width or h + 6 > step or sx < 1.15:
            raise ValueError(f"chapter title overflow: {text}")
        x0 = (width - w) // 2
        y0 = i * step + (step - h) // 2
        for radius, color in ((3, 15), (2, outline), (0, 15)):
            for x, y in dilate(mask, radius) if radius else mask:
                im.putpixel((x0 + x, y0 + y), color)
    return im


def build_g2(tsv, files):
    font = load_font()
    outputs = []
    for i in range(9):
        base = f"_Data/ChapterTitle/ChapterTitleObject_01_{i:02d}."
        data = files.read(base + "NCER")
        palette = parse_nclr(files.read(base + "NCLR"))
        entry = draw_atlas(base + "NCBR", tsv, files, [])[0]
        atlas = entry[2]
        heading = tsv["final"] if i == 8 else f"{tsv['chapter']} {i + 1}"
        for cell, text in ((0, heading), (2, tsv[f"{i:02d}"])):
            # The flash omits the extra non-letter sprites attached to
            # the first name card. Use only objects common to both cells.
            objects = list(linear_objects(data, cell + 1, 4, 1))
            normal = list(linear_objects(data, cell, 4, 0))
            if objects != normal[:len(objects)]:
                raise ValueError("chapter animation uses different graphics")
            width = -2 * min(obj[0] for obj in objects)
            height = -2 * min(obj[1] for obj in objects)
            if sum(w*h for x, y, w, h, row in objects) != width * height:
                raise ValueError("irregular chapter label")
            im = chapter_lettering(text, width, height, palette.index((255, 90, 222)), font, cell == 0)
            for x, y, w, h, row in objects:
                left, top = x + width // 2, y + height // 2
                raw = im.crop((left, top, left+w, top+h)).tobytes()
                atlas.paste(Image.frombytes("P", (8, w*h//8), raw), (0, row))
        outputs.append(entry)
    return outputs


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


def narrow_font(base_font: dict) -> dict:
    """Create a 1px-narrower mixed-case variant of `base_font` without dropping stems."""
    out = {}
    for ch, (pts, adv) in base_font.items():
        if ch == " ":
            out[ch] = ([], 2)
            continue
        if not pts:
            out[ch] = ([], max(1, adv - 1))
            continue
        minx = min(x for x, _ in pts)
        maxx = max(x for x, _ in pts)
        gw = maxx - minx + 1
        if gw == 1 and adv > 2:
            out[ch] = ([(x - minx, y) for x, y in pts], 2)
        elif gw >= 5:
            drop = minx + gw // 2
            npts = []
            for x, y in pts:
                if x < drop:
                    npts.append((x, y))
                elif x > drop:
                    npts.append((x - 1, y))
                elif (x - 1, y) not in pts and (x + 1, y) not in pts:
                    npts.append((x - 1, y))
            out[ch] = (list(set(npts)), max(2, adv - 1))
        elif ch in ("r", "t", "c", "n", "h"):
            drop = minx + 3 if ch == "r" else minx + 2
            npts = []
            for x, y in pts:
                if x < drop:
                    npts.append((x, y))
                elif x > drop:
                    npts.append((x - 1, y))
                elif (x - 1, y) not in pts and (x + 1, y) not in pts:
                    npts.append((x - 1, y))
            out[ch] = (list(set(npts)), max(2, adv - 1))
        else:
            out[ch] = (pts, adv)
    return out


def build_g4(tsv, files):
    src = "_Data/AdvMove/DayInfo/Interface_00_04_m.NCBR"
    # ARM9 dayinfo_ampm_order swaps Slot 4/5 to [21, 20] (AM) and [24, 20] (PM) so
    # A (cell 21) / P (cell 24) draw at x=172 and shared M (cell 20) draws at x=199,
    # centering AM/PM on the original 午前/午後 midpoint (185.5). ARM9 dayinfo_day_x
    # moves Slot 2 from x=94 to x=107 to center Day on the original 日目 midpoint.
    after, school = tsv["after_school"].split(" ", 1)
    am_a, am_m = tsv["am"][0], tsv["am"][1:]
    pm_p = tsv["pm"][0]
    style = dict(outline_idx=1, fill_idx=11, scale_y=2, gradient_idx=[3, 5, 7, 9, 10, 11])
    clear = [
        (184, 128, 32, 32), (216, 128, 32, 32),
        (184, 160, 32, 32), (216, 160, 32, 32),
        (184, 192, 32, 32), (216, 192, 32, 32),
        (184, 224, 32, 32),
    ]
    labels = [
        ("am_a", (234, 128, 12, 32), dict(style, scale_x=1.25)),
        ("pm_p", (202, 192, 12, 32), dict(style, scale_x=1.25)),
        ("am_m", (184, 128, 13, 32), dict(style, scale_x=1.25)),
        ("day_suffix", (216, 192, 32, 32), style),
    ]
    outputs = draw_atlas(src, dict(tsv, am_a=am_a, pm_p=pm_p, am_m=am_m), files, labels, clear)
    im = outputs[0][2]
    nfont = narrow_font(load_font())
    draw_word(im, after, (186, 160, 26, 32), dict(style, tracking=0), nfont)
    draw_word(im, school, (219, 160, 29, 32), dict(style, tracking=0), nfont)
    return outputs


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
    clock = {" ": ([], 1), "'": ([(0, 0), (0, 1)], 1)}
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


def build_g17(tsv, files):
    import sweet_ecg
    src, bank = sprite_bank(files, "_Data/Sweet/ECGImg/Interface_11_01_01_s")
    if {i for i, (_, tiles) in enumerate(bank.cells) if not tiles} != sweet_ecg.EMPTY:
        raise ValueError("unexpected empty ECG cells")
    if sorted(" " + "".join(tsv.values())) != sorted(sweet_ecg.EN_IDS):
        raise ValueError("the ECG font must cover printable ASCII")
    font = load_font()
    bank.atlas.paste(0, (0, 0, *bank.atlas.size))
    for ch, i in sweet_ecg.EN_IDS.items():
        if ch == " ":
            continue
        im = bank.extract(i)
        # A common baseline keeps apostrophes high and periods low.
        mask, width, height = text_mask(ch, font, scale_x=1.5, scale_y=1.25)
        x0 = (16 - width) // 2
        y0 = 1 + round(min(y for x, y in font[ch][0]) * 1.25)
        if x0 < 1 or y0 + height > 15:
            raise ValueError(f"ECG glyph overflow: {ch}")
        for points, ink in ((dilate(mask, 1), 7), (mask, 15)):
            for x, y in points:
                im.putpixel((x0 + x, y0 + y), ink)
        bank.insert(i, im)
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
    bg_src = base + "00_s.NCGR"
    bg = draw_atlas(bg_src, {}, files, [])
    bg_im = bg[0][2]
    pal = parse_nclr(files.read(base + "00_s.NCLR"))
    # Erase the Japanese white-outlined pink text + splash inside (162, 67, 88, 41) back to the
    # underlying gingham checkerboard (sampled 48px below, matching the 32px checkerboard period)
    # while keeping the dark envelope/shadow pixels along the top edge intact.
    px = bg_im.load()
    for y in range(67, 108):
        for x in range(162, 250):
            r, g, b = pal[px[x, y]]
            if b >= 170 or (r >= 240 and g >= 240 and b >= 240):
                sy = y + 48 if y + 48 < 192 else y - 32
                px[x, y] = px[x, sy]
    overlay = Image.new("P", (88, 41))
    draw_word(overlay, tsv["touch"], (0, 0, 88, 41),
              dict(outline_idx=255, fill_idx=199, scale_y=1.5), font)
    opx = overlay.load()
    for dy in range(41):
        for dx in range(88):
            v = opx[dx, dy]
            if v:
                px[162 + dx, 67 + dy] = v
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


def _balanced_profile_wrap(value, font, max_w):
    words = value.split()
    if not words:
        return [""]
    n = len(words)
    dp = [(0, 0, n)] * (n + 1)
    for i in range(n - 1, -1, -1):
        best = None
        for j in range(i + 1, n + 1):
            line = " ".join(words[i:j])
            w = text_mask(line, font, tracking=0)[1]
            if w > max_w and j > i + 1:
                break
            nl, nc, _ = dp[j]
            slack = max(0, max_w - w)
            orphan = 400 if (j == n and j - i == 1 and i > 0 and w < max_w * 0.5) else 0
            cand = (nl + 1, nc + slack * slack + orphan, j)
            if best is None or cand < best:
                best = cand
        dp[i] = best
    out = []
    i = 0
    while i < n:
        j = dp[i][2]
        out.append(" ".join(words[i:j]))
        i = j
    return out


def draw_profile(im, rows):
    font = load_font()
    font[" "] = ([], 2)
    im.paste(15, (5, 21, 128, 178))
    y = 22
    for label, value in rows:
        lines = _balanced_profile_wrap(value, font, 83)
        if y + len(lines)*13 > 178:
            raise ValueError(f"profile overflow at {value}")
        for x, width, text in [(6, 36, label)] + [(44, 83, line) for line in lines]:
            if text:
                mask, w, h = text_mask(text, font, tracking=0)
                if w > width or h > 11:
                    raise ValueError(f"profile field too large: {text}")
                for u, v in mask:
                    im.putpixel((x + u, y + v + (12-h)//2), 1)
            if x == 44:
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


def rank_badge(im, label, box, fill, outline, font):
    x, y, width, height = box
    lines = label.split("|")
    step = height // len(lines)
    tight = dict(font)
    tight[" "] = ([], 2)
    nfont = narrow_font(font)
    compact = None
    for i, line in enumerate(lines):
        if text_mask(line, font, tracking=0)[1] + 2 <= width:
            draw_word(im, line, (x, y + i * step, width, step),
                      dict(fill_idx=fill, outline_idx=outline, tracking=0), font)
        elif text_mask(line, tight, tracking=0)[1] + 2 <= width:
            draw_word(im, line, (x, y + i * step, width, step),
                      dict(fill_idx=fill, outline_idx=outline, tracking=0), tight)
        elif text_mask(line, nfont, tracking=0)[1] + 2 <= width:
            draw_word(im, line, (x, y + i * step, width, step),
                      dict(fill_idx=fill, outline_idx=outline, tracking=0), nfont)
        else:
            compact = compact or compact_font()
            draw_word(im, line.upper(), (x, y + i * step, width, step),
                      dict(fill_idx=fill, outline_idx=outline, tracking=1, scale_y=1.5), compact)


def title_list(files, text, font):
    """Only the header tiles are unique. Leave the repeated rows and NSCR intact."""
    stem = "_Data/SurvivalRank/Sub/Interface_07_00_01_s."
    src = stem + "NCGR"
    info = parse_ncgr(files.read(src))
    palette = parse_nclr(files.read(stem + "NCLR"))
    atlas = indices_to_image(info["w"], info["h"], 8, False, info["pixels"], palette)
    tilemap = struct.unpack_from("<768H", files.read(stem + "NSCR"), 36)
    # Reconstruct the gingham paper under the glyphs, including five
    # antialiased pixels which extend into the fourth tile row.
    label = Image.new("P", (64, 20))
    draw_word(label, text, (0, 0, 64, 20),
              dict(fill_idx=255, outline_idx=170, tracking=1, scale_y=1.5), font)
    for y in range(6, 25):
        for x in range(96, 160):
            if y == 24 and x not in (119, 120, 121, 122, 143):
                continue
            t = tilemap[32 * (y // 8) + x // 8]
            if t >= 1024 or sum((entry & 1023) == t for entry in tilemap) != 1:
                raise ValueError("expected a private, unflipped title tile")
            paper = 253 if (x < 128) == (y < 16) else 251
            color = label.getpixel((x - 96, y - 5)) or paper
            atlas.putpixel((t % 32 * 8 + x % 8, t // 32 * 8 + y % 8), color)
    return src, Path(src).stem + ".png", atlas


def build_g24(tsv, files):
    font = load_font()
    outputs = draw_atlas("_Data/SurvivalRank/Main/Interface_07_03_00_m.NCBR", tsv, files, [
        ("survival", (4, 6, 64, 15), dict(background_idx=14, fill_idx=15, outline_idx=4, scale_y=1.5)),
    ])
    outputs.append(title_list(files, tsv["list"], font))
    base = "_Data/SurvivalRank/Sub/Interface_07_01_00_s"
    src, bank = sprite_bank(files, base)
    for i in (15, 18, 30, 31, 32, 33, 34):
        im = bank.extract(i)
        if i < 30:
            rank_badge(im, tsv["wins" if i == 15 else "title"], (0, 0, *im.size),
                       255, 163 if i == 15 else 162, font)
        else:
            # The five scores have different background colours.
            draw_word(im, tsv["wins"], (132, 5, 15, 16),
                      dict(background_idx=im.getpixel((130, 6)), fill_idx=255,
                           outline_idx=163, tracking=0), font)
        bank.insert(i, im)
    outputs.append((src, Path(src).stem + ".png", bank.atlas))

    src, bank = sprite_bank(files, "_Data/SurvivalRank/Sub/Interface_07_01_01_s", base)
    tight = dict(font)
    tight[" "] = ([], 2)
    nfont = narrow_font(font)
    narrow = compact_font()
    for i in range(25):
        im = bank.extract(i)
        im.paste(0, (0, 0, *im.size))
        # NCER origins are (-44,-8), except the two-line badge (-36,-13).
        # Center on the origin even where the blank outer tiles were omitted.
        label = tsv[f"{i:02d}"]
        lines = label.split("|")
        cap = min(im.width, 80)
        width = max(text_mask(ln, font, tracking=0)[1] for ln in lines) + 2
        if width > cap:
            width = max(text_mask(ln, tight, tracking=0)[1] for ln in lines) + 2
        if width > cap:
            width = max(text_mask(ln, nfont, tracking=0)[1] for ln in lines) + 2
        if width > cap:
            width = max(text_mask(ln.upper(), narrow, tracking=1, scale_y=1.5)[1] for ln in lines) + 2
        if width > cap:
            raise ValueError(f"Survival badge too wide: {label}")
        cx, cy = (36, 13) if i == 3 else (44, 8)
        height = 24 if len(lines) > 1 else 16
        x = max(0, min(cx - width // 2, im.width - width))
        y = max(0, min(cy - height // 2, im.height - height))
        rank_badge(im, label, (x, y, width, height), 255, 162, font)
        bank.insert(i, im)
    outputs.append((src, Path(src).stem + ".png", bank.atlas))
    return outputs


def build_g25(tsv, files):
    outputs = []
    font = load_font()
    for i in range(18):
        # Draw across the seam once, then encode each half in its own
        # palette. The white flash is a separate 4bpp silhouette.
        label = Image.new("P", (256, 32))
        draw_word(label, "VS " + tsv[f"{i:02d}"], (0, 0, 256, 32),
                  dict(fill_idx=2, outline_idx=1, outline=2, tracking=0,
                       scale_x=2, scale_y=2.5, bold=True), font)
        line = (132, 115, 255) if 8 <= i < 16 else (239, 82, 197)
        for j in range(3):
            src = f"_Data/Boss/BattleDirectMsg/BossVs_01_{i:02d}_{j:02d}_m.NCBR"
            info = parse_ncgr(files.read(src))
            palette = parse_nclr(files.read(src[:-4] + "NCLR"))
            im = indices_to_image(info["w"], info["h"], info["bpp"], True, info["pixels"], palette)
            if j == 2:
                white = palette.index((255, 255, 255))
                part = label.point([0, white, white] + [0] * 253)
            else:
                part = label.crop((128 * j, 0, 128 * (j + 1), 32))
                part = part.point([0, palette.index(line), 255] + [0] * 253)
            im.paste(part, (0, 192, im.width, 224))
            outputs.append((src, Path(src).stem + ".png", im))
    return outputs


def build_g26(tsv, files):
    base = "_Data/Boss/BossDirect/Interface_04_01_"
    outputs = draw_atlas(base + "00_m.NCBR", tsv, files, [
        ("wins", (184, 0, 48, 16), dict(fill_idx=15, outline_idx=1, scale_x=2, scale_y=1.25)),
    ])
    font = load_font()
    for n, start, count, terms in ((1, 0, 25, read_tsv("g24")), (2, 25, 8, tsv)):
        src = base + f"{n:02d}_m.NCBR"
        _, name, im = draw_atlas(src, terms, files, [])[0]
        cells = files.read(src[:-4] + "dat")
        if cells[0] != count:
            raise ValueError(f"unexpected number of rank cells in {src}")
        for i in range(count):
            x, y, right, bottom = struct.unpack_from("4B", cells, 1 + 5 * i)
            rank_badge(im, terms[f"{start+i:02d}"], (x, y, right-x+1, bottom-y+1), 15, n, font)
        outputs.append((src, name, im))
    return outputs


def build_g27(tsv, files):
    base = "_Data/Boss/BossEffect/BossCommonEffect00_"
    style = dict(fill_idx=15, outline=0, tracking=0)
    outputs = draw_atlas(base + "00.NCBR", tsv, files, [
        ("yes", (0, 200, 24, 12), style), ("no", (24, 200, 36, 12), style),
        ("quit", (60, 200, 156, 12), style),
    ])
    for i in range(9):
        src = base + f"01_{i:02d}.NCBR"
        palette = parse_nclr(files.read(src[:-4] + "NCLR"))
        style = dict(fill_idx=255, outline_idx=palette.index((132, 115, 255)),
                     tracking=1, scale_x=1.25, scale_y=2)
        outputs.extend(draw_atlas(src, tsv, files, [(f"{i:02d}", (0, 192, 128, 24), style)]))
    return outputs


def graphic_parts(src):
    """Boss skill guides have a single NCGR header across two NitroFS files."""
    if src.startswith("_Data/Boss/BossSubBg/") and src.endswith("_s0.NCGR"):
        return src, src[:-6] + "1.NCGR"
    return (src,)


def encode_graphic(read, src, image):
    parts = [(path, read(path)) for path in graphic_parts(src)]
    data = b"".join(raw for _, raw in parts)
    encoded = reencode_ncgr(data, image)
    if len(encoded) != len(data):
        raise ValueError(f"re-encode size mismatch for {src}")
    pos = 0
    for path, raw in parts:
        yield path, encoded[pos:pos + len(raw)]
        pos += len(raw)


def battle_panel(files, stem, bank):
    src = "_Data/Boss/" + stem + ".NCGR"
    raw = b"".join(files.read(path) for path in graphic_parts(src))
    info = parse_ncgr(raw)
    palette = parse_nclr(files.read("_Data/Boss/SubHint/Interface_04_00_s.NCLR"))
    im = indices_to_image(info["w"], info["h"], 8, False, info["pixels"],
                          palette[bank * 256:(bank + 1) * 256])
    return src, Path(src).stem + ".png", im


def panel_text(im, rows, x, y, width, font, inks):
    # White is reserved for letters inside each ribbon. Restore their
    # background from the nearest non-letter pixel in the same column,
    # retaining the portrait and the checkerboard between glyphs.
    pixels = im.load()
    height = 13 * len(rows)
    for u in range(x, x + width):
        paper = [v for v in range(y, y + height) if pixels[u, v] not in inks]
        for v in range(y, y + height):
            if pixels[u, v] in inks:
                nearest = min(paper, key=lambda t: abs(t - v))
                pixels[u, v] = pixels[u, nearest]
    for i, line in enumerate(rows):
        mask, w, h = text_mask(line, font, tracking=0)
        if w > width or h > 12:
            raise ValueError(f"battle panel overflow: {line!r} ({w}x{h})")
        for dx, dy in mask:
            pixels[x + dx, y + i * 13 + 1 + dy] = inks[0]


def build_g28(tsv, files):
    font = load_font()
    outputs = []
    for i in range(9):
        panel = battle_panel(files, f"BossSubBg/Interface_04_03_{i:02d}_s0", 2)
        starts = (41, 76, 111) if i in (2, 8) else (51, 101)
        for letter, y in zip("abc", starts):
            title, desc = tsv[f"{i:02d}{letter}"].split("|")
            panel_text(panel[2], [title, desc], 59, y, 183, font, (226, 255))
        outputs.append(panel)
    return outputs


def build_g29(tsv, files):
    font = load_font()
    outputs = []
    for series, bosses in ((1, (*range(9), 10, 11, 16, 17)), (2, (0, 1, 10))):
        for i in bosses:
            key = f"{series:02d}_{i:02d}"
            panel = battle_panel(files, f"SubHint/Interface_04_{key}_s", 1)
            # These are two stacked 256x56 strips. The map places them
            # side by side in the two 256px DS background screen blocks.
            for side, y in (("a", 13), ("b", 69)):
                rows = tsv[key + side].split("|")
                if len(rows) > 3:
                    raise ValueError(f"too many lines for {key}{side}")
                panel_text(panel[2], rows + [""] * (3 - len(rows)), 58, y, 192, font, (255,))
            outputs.append(panel)
    return outputs


def build_g30(tsv, files):
    font = load_font()
    outputs = []
    for i in range(9):
        panel = battle_panel(files, f"SubTag/Interface_04_05_{i:02d}_s", 0)
        draw_word(panel[2], tsv[f"{i:02d}"], (2, 8, 80, 15),
                  dict(background_idx=187, fill_idx=255, outline_idx=1,
                       tracking=0, scale_y=1.25), font)
        outputs.append(panel)
    return outputs

def build_g31(tsv, files):
    base = "_Data/Bg/Talk/Event/Sub/TalkBg_10_"
    font = load_font()
    outputs = []
    for n in (1, 2, 7, 8, 9, 10):
        src = base + f"{n:02d}_s.NCGR"
        if struct.unpack_from("<768H", files.read(src[:-4] + "NSCR"), 36) != tuple(range(768)):
            raise ValueError(f"expected flat tutorial map: {src}")
        entry = draw_atlas(src, tsv, files, [])[0]
        im = entry[2]
        if n == 1:
            # Restore the shading of the page fold from the row above.
            for y in range(27, 40):
                im.paste(im.crop((74, 25, 182, 26)), (74, y))
            for key, x, y, w, color in [("book", 74, 27, 108, 255), ("support", 20, 50, 84, 255),
                                       ("cook", 20, 67, 96, 255), ("word", 43, 155, 56, 16),
                                       ("dictionary", 184, 155, 56, 16)]:
                if key != "book":
                    im.paste(48, (x, y, x + w, y + 14))
                mask, width, _ = text_mask(tsv[key], font, tracking=0)
                if width > w:
                    raise ValueError(f"book label too long: {key}")
                for dx, dy in mask:
                    im.putpixel((x + dx + ((w - width) // 2 if key == "book" else 1), y + 2 + dy), color)
        elif n == 2:
            # The English thought fragments float over the clean heart
            # backdrop from the preceding screen, in this screen's palette.
            clean = draw_atlas(base + "00_s.NCGR", tsv, files, [])[0][2]
            old = parse_nclr(files.read(base + "00_s.NCLR"))
            new = parse_nclr(files.read(src[:-4] + "NCLR"))
            lut = [min(range(1, len(new)), key=lambda i: sum((u-v)**2 for u, v in zip(rgb, new[i])))
                   for rgb in old]
            im.paste(clean.point(lut))
            for key, x, y, scale in (("thought", 9, 20, 2), ("me", 12, 72, 2),
                                     ("fragment", 109, 94, 2), ("aside", 148, 145, 1)):
                mask, w, h = text_mask(tsv[key], font, scale_x=scale, scale_y=scale)
                if x + w + scale > im.width:
                    raise ValueError(f"thought fragment too wide: {key}")
                for ink, points in ((100, dilate(mask, scale)), (182, mask)):
                    for dx, dy in points:
                        im.putpixel((x + dx, y + dy), ink)
        elif n == 7:
            # Widen the Awakening Gauge pill symmetrically over the open ground
            # (x=133..219, y=142..161) while keeping Reload (<=130) and Lulu's wing (>=217 at y>=159) untouched.
            insets = (8, 5, 3, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 3, 5, 8)
            for dy, inset in enumerate(insets):
                im.paste(76, (133 + inset, 142 + dy, 220 - inset, 143 + dy))
            for key, x, y, w in (("switch", 4, 33, 110), ("target", 144, 24, 107),
                                  ("servant", 5, 117, 87), ("reload", 50, 138, 79),
                                  ("awake", 135, 144, 84), ("mp", 193, 123, 59)):
                draw_word(im, tsv[key], (x, y, w, 16),
                          dict(fill_idx=255, outline_idx=45, background_idx=76, tracking=0), font)
        else:
            # Keep the diagonal callouts clear of the HUD labels.
            key, x, y, w, slope, color = {
                8: ("slide", 36, 125, 77, 0.52, 5),
                9: ("charge", 22, 83, 92, 0.26, 4),
                10: ("lulu", 33, 62, 137, 0.216, 2),
            }[n]
            ribbon = Image.new("P", (w, 24))
            draw_word(ribbon, tsv[key], (0, 0, w, 24),
                      dict(background_idx=color, fill_idx=255, outline=0, tracking=0,
                           scale_x=1.75, scale_y=1.75), font)
            for dx in range(w):
                top = y - 12 - round(dx * slope)
                im.paste(ribbon.crop((dx, 0, dx + 1, 24)), (x + dx, top))
        outputs.append(entry)
    return outputs


def build_g33(tsv, files):
    base = "_Data/Scene/Object/ItemObj_"
    small = compact_font()
    small["!"] = ([(0, y) for y in (0, 1, 2, 4)], 1)
    poster = draw_atlas(base + "01_05.NCBR", tsv, files, [])[0]
    for y, text in zip((3, 29), tsv["poster"].split("|"), strict=True):
        draw_word(poster[2], text, (98, y, 27, 7),
                  dict(background_idx=255, fill_idx=69, outline=0), small)
    school = draw_atlas(base + "02_07.NCBR", tsv, files, [])[0]
    strip = Image.new("P", (66, 6))
    draw_word(strip, tsv["school"], (0, 0, 66, 6),
              dict(background_idx=255, fill_idx=2, outline=0), small)
    school[2].paste(strip.transpose(Image.Transpose.ROTATE_90), (4, 43))
    welcome = draw_atlas(base + "02_11.NCBR", tsv, files, [])[0]
    banner = Image.new("P", (78, 27), 248)
    for i, line in enumerate(tsv["welcome"].split("|")):
        draw_word(banner, line, (0, (0, 8, 17)[i], 78, (8, 9, 10)[i]),
                  dict(background_idx=248, fill_idx=58, tracking=0, outline=0), load_font())
    welcome[2].paste(banner.transpose(Image.Transpose.ROTATE_90), (11, 4))
    return [poster, school, welcome]


def build_g32(tsv, files):
    regions = ((0, 0, 64, 32), (64, 0, 64, 32), (128, 0, 16, 32))
    src, atlas, im = linear_cell(files, "_Data/CharaBustUp/TalkChara_98_05", regions)
    draw_word(im, tsv["academy"], (8, 5, 128, 20),
              dict(background_idx=64, fill_idx=255, outline=0, tracking=0, scale_y=1.5), load_font())
    return [pack_cell(src, atlas, im, regions)]


ITEM_REGIONS = tuple((x, y, 64, 64) for y in (0, 64) for x in (0, 64))


def build_g34(tsv, files):
    font = compact_font()
    font["Z"] = ([(0, 0), (1, 0), (2, 0), (2, 1), (1, 2), (0, 3), (0, 4), (1, 4), (2, 4)], 3)
    font["8"] = ([(x, y) for x in range(3) for y in range(5) if x != 1 or y % 2 == 0], 3)
    font["!"] = ([(0, y) for y in (0, 1, 2, 4)], 1)

    def label(im, key, x, y, w, h, ink, paper, slope):
        rows = tsv[key].split("|")
        strip = Image.new("P", (w, h), paper)
        for i, text in enumerate(rows):
            draw_word(strip, text, (0, i * (h // len(rows)), w, h // len(rows)),
                      dict(fill_idx=ink, background_idx=paper, outline=0), font)
        for dx in range(w):
            im.paste(strip.crop((dx, 0, dx + 1, h)), (x + dx, y + round(dx * slope)))

    outputs = []
    for i in (7, 10, 14, 15):
        base = f"_Data/CharaBustUp/TalkChara_99_{i:02d}"
        src, atlas, im = linear_cell(files, base, ITEM_REGIONS)
        if i == 7:
            # The Nuu logo is printed on both the cover and the spine.
            cover = Image.new("P", (45, 20))
            draw_word(cover, tsv["magazine"], (0, 0, 45, 20),
                      dict(background_idx=182, fill_idx=49, outline_idx=255,
                           scale_x=3, scale_y=3), font)
            for y in range(20):
                im.paste(cover.crop((0, y, 45, y+1)), (39 + y//2, 19+y))
            ImageDraw.Draw(im).polygon([(18, 38), (29, 26), (45, 63), (33, 72)], fill=26)
            for n, ch in enumerate(tsv["magazine"]):
                mask, _, _ = text_mask(ch, font, scale_x=2, scale_y=1.6)
                for points, ink in ((dilate(mask, 1), 255), (mask, 60)):
                    for x, y in points:
                        im.putpixel((23 + 4*n + x + y//3, 33 + 11*n + y - x//2), ink)
        elif i == 10:
            label(im, "book", 48, 22, 46, 18, 1, 255, 0.18)
        elif i == 14:
            label(im, "article", 56, 42, 48, 8, 80, 249, -0.21)
        else:
            label(im, "handbook", 22, 58, 37, 12, 4, 160, 0.1)
        outputs.append(pack_cell(src, atlas, im, ITEM_REGIONS))
    return outputs


WITCH_STEM = "_Data/WitchCheck/Select/Interface_13_02_m"


def witch_buttons(files, atlas, labels=None):
    """Read all six confirmation cells, optionally replacing the four pixel runs."""
    data = files.read(WITCH_STEM + ".NCER")
    colors = parse_nclr(files.read(WITCH_STEM + ".NCLR"))
    runs = {}
    for cell, pal, key, width in ((8, 1, "yes", 32), (9, 2, "yes", 32),
                                  (10, 1, "no", 48), (11, 2, "no", 48),
                                  (15, 8, "yes", 32), (16, 8, "no", 48)):
        objects = list(linear_objects(data, cell, 18, pal))
        im = Image.new("P", (width, 16))
        im.putpalette([v for rgb in colors[16*pal:16*pal+16] for v in rgb])
        if pal == 8 and objects != runs[key]:
            raise ValueError("white flash no longer shares the normal pixels")
        if pal == 1:
            runs[key] = objects
        write = labels is not None and pal != 8
        if write:
            # The selected palette swaps the two endpoints of the gradient.
            ink, edge = (15, 1) if pal == 1 else (1, 15)
            draw_word(im, labels[key], (0, 0, width, 16),
                      dict(fill_idx=ink, outline_idx=edge, bold=True, scale_y=1.5), load_font())
        for x, y, w, h, offset in objects:
            x += width // 2
            if y != -8 or h != 16 or x < 0 or x + w > width:
                raise ValueError("unexpected confirmation object bounds")
            rect = (0, offset, 8, offset + w*h//8)
            if write:
                pixels = im.crop((x, 0, x+w, h)).tobytes()
                atlas.paste(Image.frombytes("P", (8, w*h//8), pixels), rect)
            else:
                im.paste(Image.frombytes("P", (w, h), atlas.crop(rect).tobytes()), (x, 0))
        yield cell, im


def build_g35(tsv, files):
    result = draw_atlas(WITCH_STEM + ".NCBR", {}, files, [])
    list(witch_buttons(files, result[0][2], tsv))
    return result


def charm_labels(im, tsv):
    # The two sheets quantize the same art with different palettes. Select
    # the nearest original paper and ink colours separately for each copy.
    palette = im.getpalette()

    def color(rgb):
        return min(range(1, 256), key=lambda i: sum(
            (palette[i*3+j] - c)**2 for j, c in enumerate(rgb)))

    def label(key, rect, paper, ink, vertical=False, slope=0, polygon=None):
        bg, fg = color(paper), color(ink)
        x0, y0, x1, y1 = rect
        # Keep the irregular silhouette and transparent gaps of each paper.
        mask = Image.new("1", im.size)
        if polygon:
            ImageDraw.Draw(mask).polygon(polygon, fill=1)
        else:
            mask.paste(1, rect)
        # Trace the original cut edge with a muted keyline.
        edge = color(tuple((2*p+i)//3 for p, i in zip(paper, ink)))
        shape = {(x, y) for y in range(y0, y1) for x in range(x0, x1)
                 if im.getpixel((x, y)) and mask.getpixel((x, y))}
        for x, y in shape:
            border = any(p not in shape for p in ((x-1,y), (x+1,y), (x,y-1), (x,y+1)))
            im.putpixel((x, y), edge if border else bg)
        pts, w, h = text_mask(tsv[key], compact_font(), scale_y=2)
        for u, v in pts:
            a, b = u - w//2, v - h//2 + round((u-w//2)*slope)
            dx, dy = (-b, a) if vertical else (a, b)
            p = ((x0+x1)//2 + dx, (y0+y1)//2 + dy)
            if p not in shape:
                raise ValueError(f"lettering outside {key} talisman")
            im.putpixel(p, fg)

    # Overlapping front tags of the bundle, followed by individual .dat UVs.
    label("warts", (54, 50, 74, 98), (222,165,132), (107,58,33), True)
    label("victory", (68, 24, 127, 59), (255,189,132), (173,41,33), slope=-0.36,
          polygon=[(68,37), (116,24), (126,39), (78,58)])
    label("road", (0,110,60,140), (189,222,222), (82,74,107))
    label("shop", (60,110,124,136), (189,41,41), (247,222,74))
    label("birth", (0,140,82,192), (132,58,66), (247,247,189), slope=-0.56)
    label("luck", (0,192,26,254), (230,197,156), (165,58,25), True, 0.07)
    label("paradise", (26,192,58,254), (82,66,99), (239,239,247), True, -0.21)
    label("evil", (58,192,126,256), (255,230,173), (90,66,49), True, 0.73)


def build_g36(tsv, files):
    src = "_Data/Bg/Talk/Normal/Main/TalkBg_02_07_m0.NCBR"
    info = parse_ncgr(files.read(src))
    colors = parse_nclr(files.read(src[:-6] + ".NCLR"))
    gate = indices_to_image(128, 256, 8, True, info["pixels"], colors)
    # The game rotates the background clockwise. Read along the tall pillar.
    gate.paste(1, (43, 59, 109, 74))
    ImageDraw.Draw(gate).rectangle((44, 60, 107, 72), outline=15)
    for y, line in zip((61, 67), tsv["school"].split("|"), strict=True):
        draw_word(gate, line, (45, y, 61, 5),
                  dict(fill_idx=255, background_idx=1, outline=0), compact_font())
    results = [(src, Path(src).stem + ".png", gate)]
    for suffix in ("01a", "02"):
        obj = draw_atlas(f"_Data/Scene/Object/EventObj_04_{suffix}.NCBR", {}, files, [])[0]
        charm_labels(obj[2], tsv)
        results.append(obj)
    return results


def build_g37(tsv, files):
    src = "_Data/Bg/Field/Field01.NCGR"
    if files.read(src[:-4] + "NSCR")[36:] != struct.pack("<768H", *range(768)):
        raise ValueError("unexpected field map")
    result = draw_atlas(src, {}, files, [])
    im = result[0][2]
    im.paste(4, (16, 43, 240, 149))
    im.paste(6, (18, 45, 238, 147))
    for y, line in zip((49, 97), tsv["room"].split("|"), strict=True):
        draw_word(im, line, (20, y, 216, 45), dict(
            fill_idx=64, background_idx=6, scale_x=4, scale_y=4, outline=0), load_font())
    return result


GROUPS = {
    "g1": {"title": "G1 Title menu", "build": build_g1},
    "g2": {"title": "G2 Chapter title cards", "build": build_g2},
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
    "g17": {"title": "G17 Sweet ECG thought glyphs", "build": build_g17},
    "g18": {"title": "G18 Witch Check item header", "build": build_g18},
    "g19": {"title": "G19 Free Witch Check nameplates", "build": build_g19},
    "g20": {"title": "G20 Extra Episode header and portraits", "build": build_g20},
    "g21": {"title": "G21 Encyclopedia controls", "build": build_g21},
    "g22": {"title": "G22 Encyclopedia nameplates", "build": build_g22},
    "g23": {"title": "G23 Encyclopedia profiles", "build": build_g23},
    "g24": {"title": "G24 Survival rankings and title list", "build": build_g24},
    "g25": {"title": "G25 Battle VS banners and flash masks", "build": build_g25},
    "g26": {"title": "G26 Battle results and titles", "build": build_g26},
    "g27": {"title": "G27 Battle pause and partner names", "build": build_g27},
    "g28": {"title": "G28 Skill guides", "build": build_g28},
    "g29": {"title": "G29 Combat hints", "build": build_g29},
    "g30": {"title": "G30 Partner tabs", "build": build_g30},
    "g31": {"title": "G31 Sweet and battle tutorials", "build": build_g31},
    "g32": {"title": "G32 Academy sign", "build": build_g32},
    "g33": {"title": "G33 Posters and banners", "build": build_g33},
    "g34": {"title": "G34 Evidence close-ups", "build": build_g34},
    "g35": {"title": "G35 Witch Check confirmation", "build": build_g35},
    "g36": {"title": "G36 Gate and paper talismans", "build": build_g36},
    "g37": {"title": "G37 Nurse's Office field", "build": build_g37},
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


def apply_outputs(rom, fmap, *, english_ecg=False) -> int:
    """Write every `gfx/out/<group>/manifest.tsv` PNG back into its NitroFS source file."""
    written = 0
    out_root = OUT_DIR
    if not out_root.is_dir():
        return 0
    def read(path):
        return bytes(rom.files[fmap[path]])

    for man in sorted(out_root.glob("*/manifest.tsv")):
        if man.parent.name == "g17" and not english_ecg:
            continue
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
            with Image.open(png) as image:
                for path, new in encode_graphic(read, src, image):
                    rom.files[fmap[path]] = new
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
            for path, encoded in encode_graphic(files.read, src, gen):
                if len(encoded) != len(files.read(path)):
                    print(f"{g}: FAIL re-encode size mismatch for {path}")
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
