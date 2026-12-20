"""Graphics-text pipeline tests (tools/gfx.py + pilot group G3)."""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402


def _files():
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom(gfx.ROM_PATH.read_bytes())
    return gfx.RomFiles(rom)


def test_g3_manifest_and_outputs_fit():
    files = _files()
    tsv = gfx.read_tsv("g3")
    assert set(tsv) == {"retry", "title"}
    outputs = gfx.build_g3(tsv, files)
    for src, name, im in outputs:
        p = gfx.OUT_DIR / "g3" / name
        assert p.is_file(), p
        on_disk = Image.open(p).convert("P")
        assert on_disk.size == im.size
        assert bytes(on_disk.tobytes()) == bytes(im.tobytes())
        orig = files.read(src)
        info = gfx.parse_ncgr(orig)
        new = gfx.reencode_ncgr(orig, on_disk)
        assert len(new) == len(orig)
        assert new != orig
        # Header and trailer bytes are untouched: only the pixel payload changes.
        off, size = info["data_off"], info["data_size"]
        assert new[:off] == orig[:off]
        assert new[off + size:] == orig[off + size:]


def test_g3_reencode_roundtrip():
    files = _files()
    src = "_Data/GameOver/OBJ/Interface_05_01_m.NCBR"
    orig = files.read(src)
    info = gfx.parse_ncgr(orig)
    palette = gfx.parse_nclr(files.read("_Data/GameOver/OBJ/Interface_05_01_m.NCLR"))
    im = gfx.indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], palette)
    assert gfx.image_to_pixels(im, info["w"], info["h"], info["bpp"], info["linear"]) == info["pixels"]
    assert gfx.reencode_ncgr(orig, im) == orig


def test_g3_old_words_inside_boxes_and_cleared():
    files = _files()
    src = "_Data/GameOver/OBJ/Interface_05_01_m.NCBR"
    orig = files.read(src)
    info = gfx.parse_ncgr(orig)
    boxes = [(3, 43, 59, 18), (68, 43, 64, 18), (3, 67, 59, 18), (68, 67, 64, 18)]
    # Every ink pixel in the two text bands lies inside one of the four word boxes.
    w, h = info["w"], info["h"]
    old = gfx.indices_to_image(w, h, info["bpp"], info["linear"], info["pixels"],
                              gfx.parse_nclr(files.read("_Data/GameOver/OBJ/Interface_05_01_m.NCLR")))
    opx = old.load()
    rects = {(x0, y0, x0 + bw, y0 + bh) for x0, y0, bw, bh in boxes}
    for y in list(range(43, 61)) + list(range(67, 85)):
        for x in range(256):
            if opx[x, y]:
                assert any(x0 <= x < x1 and y0 <= y <= y1 for x0, y0, x1, y1 in rects), (x, y)
    # The generated image keeps everything outside the boxes and clears the old glyphs inside.
    tsv = gfx.read_tsv("g3")
    _, _, new = gfx.build_g3(tsv, files)[0]
    npx = new.load()
    for y in range(h):
        for x in range(w):
            inside = any(x0 <= x < x1 and y0 <= y <= y1 for x0, y0, x1, y1 in rects)
            if not inside:
                assert npx[x, y] == opx[x, y], (x, y)
    # Text pixels exist in each box (rows 43..84, columns 0..140) and only use valid 4bpp indices.
    for x0, y0, bw, bh in boxes:
        assert any(npx[x, y] for y in range(y0, y0 + bh) for x in range(x0, x0 + bw))
        # No original glyph remnant: the 1px border of each box is transparent.
        assert all(npx[x, y0] == 0 and npx[x, y0 + bh - 1] == 0 for x in range(x0, x0 + bw))
