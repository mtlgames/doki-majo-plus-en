"""Reassemble the map's 1D 4bpp sprites from NCER objects and put the tiles back."""
import struct
from collections import Counter

from PIL import Image


SIZES = (
    ((8, 8), (16, 16), (32, 32), (64, 64)),
    ((16, 8), (32, 8), (32, 16), (64, 32)),
    ((8, 16), (8, 32), (16, 32), (32, 64)),
)


def cells(data):
    """Yield (palette, [(x, y, tile), ...]) for unflipped map cells."""
    if data[:4] != b"RECN" or data[16:20] != b"KBEC":
        raise ValueError("expected an NCER cell bank")
    count, flags, offset, mapping = struct.unpack_from("<HHII", data, 24)
    table = 24 + offset
    stride = 16 if flags & 1 else 8
    for i in range(count):
        n, _, rel = struct.unpack_from("<HHI", data, table + stride * i)
        start = table + stride * count + rel
        tiles = []
        palettes = set()
        for j in range(n):
            a, b, c = struct.unpack_from("<HHH", data, start + j * 6)
            if a & 0x2100 or b & 0x3000:
                raise ValueError(f"unsupported affine, 8bpp or flipped object in cell {i}")
            palettes.add(c >> 12)
            x, y = ((b + 256) % 512) - 256, ((a + 128) % 256) - 128
            w, h = SIZES[a >> 14][b >> 14]
            tile = (c & 1023) << mapping
            for dy in range(0, h, 8):
                for dx in range(0, w, 8):
                    tiles.append((x + dx, y + dy, tile))
                    tile += 1
        if len(palettes) != 1:
            raise ValueError(f"expected one palette in cell {i}")
        left = min(x for x, _, _ in tiles)
        top = min(y for _, y, _ in tiles)
        yield palettes.pop(), [(x - left, y - top, t) for x, y, t in tiles]


class Bank:
    def __init__(self, atlas, palette, ncer):
        self.atlas = atlas
        self.palette = palette
        self.cells = list(cells(ncer))
        self.refs = Counter(t for _, tiles in self.cells for _, _, t in tiles)

    def coords(self, t):
        row, col = divmod(t, self.atlas.width // 8)
        if row * 8 >= self.atlas.height:
            raise ValueError(f"tile {t} outside atlas")
        return col * 8, row * 8

    def extract(self, i):
        pal, tiles = self.cells[i]
        width = max(x for x, _, _ in tiles) + 8
        height = max(y for _, y, _ in tiles) + 8
        im = Image.new("P", (width, height))
        im.putpalette([v for rgb in self.palette[16 * pal:16 * pal + 16] for v in rgb])
        for x, y, t in tiles:
            u, v = self.coords(t)
            im.paste(self.atlas.crop((u, v, u + 8, v + 8)), (x, y))
        return im

    def insert(self, i, im):
        _, tiles = self.cells[i]
        if len({(x, y) for x, y, _ in tiles}) != len(tiles) or len(tiles) * 64 != im.width * im.height:
            raise ValueError(f"cell {i} is not a solid rectangle")
        for x, y, t in tiles:
            if x % 8 or y % 8 or x + 8 > im.width or y + 8 > im.height:
                raise ValueError(f"cell {i} is not tile aligned")
            if self.refs[t] != 1:
                raise ValueError(f"tile {t} is shared")
        for x, y, t in tiles:
            self.atlas.paste(im.crop((x, y, x + 8, y + 8)), self.coords(t))
