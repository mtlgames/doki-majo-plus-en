"""Reassemble 1D 4bpp and 8bpp sprites from NCER objects and put the tiles back."""
import struct
from collections import Counter

from PIL import Image


SIZES = (
    ((8, 8), (16, 16), (32, 32), (64, 64)),
    ((16, 8), (32, 8), (32, 16), (64, 32)),
    ((8, 16), (8, 32), (16, 32), (32, 64)),
)


def cells(data, bpp=4):
    """Yield (palette, [(x, y, tile, flip), ...]) in display order per object."""
    if data[:4] != b"RECN" or data[16:20] != b"KBEC":
        raise ValueError("expected an NCER cell bank")
    count, flags, offset, mapping = struct.unpack_from("<HHII", data, 24)
    table = 24 + offset
    stride = 16 if flags & 1 else 8
    for i in range(count):
        n, _, rel = struct.unpack_from("<HHI", data, table + stride * i)
        if not n:
            # A blank animation frame has a cell ID but owns no tiles.
            yield 0, []
            continue
        start = table + stride * count + rel
        tiles = []
        palettes = set()
        for j in range(n):
            a, b, c = struct.unpack_from("<HHH", data, start + j * 6)
            if a & 0x0100:
                raise ValueError(f"unsupported affine object in cell {i}")
            if bpp != (8 if a & 0x2000 else 4):
                raise ValueError(f"color depth mismatch in cell {i}")
            palettes.add(c >> 12)
            x, y = ((b + 256) % 512) - 256, ((a + 128) % 256) - 128
            w, h = SIZES[a >> 14][b >> 14]
            # NCER base offsets count 32-byte units even for 64-byte 8bpp tiles.
            tile, remainder = divmod((c & 1023) << mapping, bpp // 4)
            if remainder:
                raise ValueError(f"unaligned tile in cell {i}")
            for dy in range(0, h, 8):
                for dx in range(0, w, 8):
                    col = w - 8 - dx if b & 0x1000 else dx
                    row = h - 8 - dy if b & 0x2000 else dy
                    tiles.append((x + col, y + row, tile, b & 0x3000))
                    tile += 1
        if len(palettes) != 1:
            raise ValueError(f"expected one palette in cell {i}")
        left = min(x for x, _, _, _ in tiles)
        top = min(y for _, y, _, _ in tiles)
        yield palettes.pop(), [(x - left, y - top, t, flip) for x, y, t, flip in tiles]


def orient(tile, flip):
    if flip & 0x1000:
        tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if flip & 0x2000:
        tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return tile


class Bank:
    def __init__(self, atlas, palette, ncer, bpp=4):
        self.atlas = atlas
        self.palette = palette
        self.colors = 1 << bpp
        self.cells = list(cells(ncer, bpp))
        self.refs = Counter(t for _, tiles in self.cells for _, _, t, _ in tiles)

    def coords(self, t):
        row, col = divmod(t, self.atlas.width // 8)
        if row * 8 >= self.atlas.height:
            raise ValueError(f"tile {t} outside atlas")
        return col * 8, row * 8

    def extract(self, i):
        pal, tiles = self.cells[i]
        if not tiles:
            raise ValueError(f"empty cell {i}")
        width = max(x for x, _, _, _ in tiles) + 8
        height = max(y for _, y, _, _ in tiles) + 8
        im = Image.new("P", (width, height))
        start = self.colors * pal
        colors = self.palette[start:start + self.colors]
        if len(colors) != self.colors:
            raise ValueError(f"missing palette {pal} for cell {i}")
        im.putpalette([v for rgb in colors for v in rgb])
        for x, y, t, flip in tiles:
            u, v = self.coords(t)
            im.paste(orient(self.atlas.crop((u, v, u + 8, v + 8)), flip), (x, y))
        return im

    def insert(self, i, im):
        _, tiles = self.cells[i]
        if len({(x, y) for x, y, _, _ in tiles}) != len(tiles) or len(tiles) * 64 != im.width * im.height:
            raise ValueError(f"cell {i} is not a solid rectangle")
        for x, y, t, _ in tiles:
            if x % 8 or y % 8 or x + 8 > im.width or y + 8 > im.height:
                raise ValueError(f"cell {i} is not tile aligned")
            if self.refs[t] != 1:
                raise ValueError(f"tile {t} is shared")
        for x, y, t, flip in tiles:
            self.atlas.paste(orient(im.crop((x, y, x + 8, y + 8)), flip), self.coords(t))
