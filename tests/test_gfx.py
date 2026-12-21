"""Graphics-text pipeline tests for the indexed NitroFS atlases."""
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import gfx  # noqa: E402


def _files():
    import ndspy.rom
    rom = ndspy.rom.NintendoDSRom(gfx.ROM_PATH.read_bytes())
    return gfx.RomFiles(rom)


def test_graphics_use_the_space_advance_from_the_first_font_row():
    font = gfx.load_font()
    assert font[" "][1] == 3
    assert gfx.text_mask("Doki Majo Encyclopedia", font, tracking=0)[1] <= 126


def test_rectangular_atlases_keep_row_order():
    files = _files()
    for src in (
        "_Data/BackUp/OBJData/Interface_06_01_m.NCBR",
        "_Data/Talk/Interface_00_00_00_m.NCBR",
    ):
        orig = files.read(src)
        info = gfx.parse_ncgr(orig)
        assert (info["w"], info["h"]) == (128, 256)
        palette = gfx.parse_nclr(files.read(src[:-4] + "NCLR"))
        im = gfx.indices_to_image(128, 256, info["bpp"], info["linear"], info["pixels"], palette)
        assert gfx.reencode_ncgr(orig, im) == orig


def test_registered_redraws_match_build_inputs():
    files = _files()
    targets = set()
    for group, spec in gfx.GROUPS.items():
        directory = gfx.OUT_DIR / group
        outputs = spec["build"](gfx.read_tsv(group), files)
        expected = []
        for src, name, image in outputs:
            assert src not in targets
            targets.add(src)
            expected.append(f"{src}\t{name}")
            with Image.open(directory / name) as saved:
                assert saved.mode == "P"
                assert saved.size == image.size
                assert saved.tobytes() == image.tobytes()
                for path, encoded in gfx.encode_graphic(files.read, src, saved):
                    if path != src:
                        assert path not in targets
                        targets.add(path)
                    orig = files.read(path)
                    assert len(encoded) == len(orig)
                    assert encoded != orig
        assert (directory / "manifest.tsv").read_text(encoding="utf8").splitlines() == expected


def test_battle_intro_masks_match_the_two_halves():
    files = _files()
    outputs = gfx.build_g25(gfx.read_tsv("g25"), files)
    assert len(outputs) == 54
    for i in range(0, len(outputs), 3):
        joined = Image.new("P", (256, 32))
        for j, (src, _, im) in enumerate(outputs[i:i + 3]):
            original = files.read(src)
            encoded = gfx.reencode_ncgr(original, im)
            info = gfx.parse_ncgr(original)
            row = im.width * info["bpp"] // 8
            lo = info["data_off"] + 192 * row
            hi = lo + 32 * row
            assert encoded[:lo] == original[:lo]
            assert encoded[hi:] == original[hi:]
            band = im.crop((0, 192, im.width, 224))
            if j < 2:
                joined.paste(band, (128 * j, 0))
            else:
                assert band.getbbox()
                assert list(map(bool, joined.tobytes())) == list(map(bool, band.tobytes()))


def test_skill_guide_split_inside_a_tile_roundtrips():
    files = _files()
    for i in range(9):
        src = f"_Data/Boss/BossSubBg/Interface_04_03_{i:02d}_s0.NCGR"
        paths = gfx.graphic_parts(src)
        assert len(paths) == 2
        raw = b"".join(files.read(path) for path in paths)
        info = gfx.parse_ncgr(raw)
        assert (len(files.read(src)) - info["data_off"]) % 64 == 48
        image = gfx.indices_to_image(256, 192, 8, False, info["pixels"], [(0, 0, 0)] * 256)
        assert list(gfx.encode_graphic(files.read, src, image)) == [(p, files.read(p)) for p in paths]


def test_free_sweet_fits_both_title_button_states():
    files = _files()
    src, _, im = gfx.build_g1(gfx.read_tsv("g1"), files)[0]
    cells = files.read(src[:-4] + "dat")
    ink = im.crop((0, 232, im.width, 256)).getbbox()
    assert ink
    for cell in (20, 21):
        start = 1 + 5 * cell
        x0, y0, x1, y1 = cells[start:start + 4]
        assert x0 < ink[0] and ink[2] <= x1
        assert y0 < 232 + ink[1] and 232 + ink[3] <= y1


def test_day_banner_time_slots_are_distinct():
    files = _files()
    src, _, im = gfx.build_g4(gfx.read_tsv("g4"), files)[0]
    cells = files.read(src[:-4] + "dat")

    def glyph(i):
        start = 1 + 5 * i
        x0, y0, x1, y1 = cells[start:start + 4]
        return im.crop((x0, y0, x1 + 1, y1 + 1))

    # ARM9 dayinfo_ampm_order pairs cell 21 ('A') / cell 24 ('P') with shared cell 20 ('M')
    # to center AM/PM on the original 午前/午後 midpoint.
    assert glyph(20).getbbox()  # shared 'M'
    assert glyph(21).getbbox() and glyph(24).getbbox()
    assert glyph(21).tobytes() != glyph(24).tobytes()  # 'A' vs 'P'
    assert glyph(22).getbbox() and glyph(23).getbbox()  # 'After' + 'School'
    assert glyph(25).getbbox() and not glyph(26).getbbox()  # 'Day' (slot 2), blank slot 3


def test_text_mask_fractional_scale_preserves_right_edge():
    font = gfx.load_font()
    mask, w, h = gfx.text_mask("Ayame Mido", font, tracking=1, scale_x=1.25, scale_y=2)
    # Rightmost column of 'o' must remain a closed vertical stroke, not open like 'c'.
    right_col_ys = sorted(y for x, y in mask if x == w - 1)
    assert len(right_col_ys) >= 6, f"right stroke of 'o' clipped: {right_col_ys}"


def test_map_label_rectangles_leave_wings_intact():
    files = _files()
    src, _, image = gfx.build_g5(gfx.read_tsv("g5"), files)[0]
    info = gfx.parse_ncgr(files.read(src))
    before = gfx.indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"],
                                  gfx.parse_nclr(files.read(src[:-4] + "NCLR")))
    for y in range(6, 128, 32):
        for x, width in ((2, 66), (122, 48)):
            box = (x, y, x + width, y + 15)
            assert before.crop(box).tobytes() != image.crop(box).tobytes()
            before.paste(image.crop(box), (x, y))
    assert before.tobytes() == image.tobytes()


def test_map_cells_round_trip_and_keep_nontext_objects():
    files = _files()
    for number, group, changed in [(2, "g6", set(range(28)) | {31}), (3, "g7", set(range(15, 19)))]:
        src, bank = gfx.map_bank(files, number)
        raw = files.read(src)
        labels = {i: bank.extract(i) for i in changed}
        for i, image in labels.items():
            bank.insert(i, image)
        assert gfx.reencode_ncgr(raw, bank.atlas) == raw
        _, _, edited = gfx.GROUPS[group]["build"](gfx.read_tsv(group), files)[0]
        bank.atlas = edited
        for i, original in labels.items():
            assert bank.extract(i).tobytes() != original.tobytes()
            bank.insert(i, original)
        # Undoing only the labels restores every byte, including unused tiles.
        assert gfx.reencode_ncgr(raw, bank.atlas) == raw
        tile = bank.cells[i][1][0][2]
        bank.refs[tile] += 1
        with pytest.raises(ValueError, match="shared"):
            bank.insert(i, original)


def test_area_banners_preserve_backdrops_and_cover_japanese():
    files = _files()
    outputs = gfx.build_g8(gfx.read_tsv("g8"), files)
    assert len(outputs) == 9
    for src, name, edited in outputs:
        info = gfx.parse_ncgr(files.read(src))
        palette = gfx.parse_nclr(files.read(src[:-4] + "NCLR"))
        original = gfx.indices_to_image(256, 192, 8, False, info["pixels"], palette)
        assert original.getpalette() == edited.getpalette()
        placeholder = name == "AreaBg00_06_00_s.png"
        box = (0, 70, 256, 118) if placeholder else (28, 70, 228, 111)
        restored = edited.copy()
        restored.paste(original.crop(box), box)
        assert restored.tobytes() == original.tobytes()
        if not placeholder:
            # The original pink outlines are unique to the Japanese lettering.
            pink = {i for i, (r, g, b) in enumerate(palette) if r >= 240 and g < 190 and b > 200}
            points = [i for i, c in enumerate(original.tobytes()) if c in pink]
            assert points
            assert all(abs(i % 256 - 127.5) + abs(i // 256 - 90) // 2 < 81 for i in points)


def test_search_and_talk_redraws_preserve_surrounding_art():
    files = _files()
    cases = [
        (*gfx.search_bank(files, 0), dict.fromkeys(range(25, 35), (2, 7, 79, 20))),
        (*gfx.search_bank(files, 3), dict.fromkeys(range(4), (46, 9, 90, 22))),
        (*gfx.sprite_bank(files, "_Data/Talk/Interface_11_01_s"),
         {0: (2, 5, 116, 18), 13: (0, 0, 44, 10), 14: (0, 0, 44, 10)}),
        (*gfx.sprite_bank(files, "_Data/Talk/Interface_13_02_00_s", "_Data/Talk/Interface_13_02_s"),
         {0: (2, 7, 79, 20)}),
        (*gfx.sprite_bank(files, "_Data/Sweet/DicImg/Interface_11_02_01_s"),
         dict.fromkeys((12, 13), (0, 4, 50, 16))),
    ]
    outputs = {src: im for group in ("g11", "g13")
               for src, _, im in gfx.GROUPS[group]["build"](gfx.read_tsv(group), files)}
    for src, bank, boxes in cases:
        original = {i: bank.extract(i) for i in boxes}
        bank.atlas = outputs.pop(src)
        for i, box in boxes.items():
            updated = bank.extract(i)
            assert updated.tobytes() != original[i].tobytes()
            updated.paste(original[i].crop(box), box)
            bank.insert(i, updated)
        raw = files.read(src)
        assert gfx.reencode_ncgr(raw, bank.atlas) == raw
    assert not outputs


def test_search_extended_palette_and_mirrored_talk_icons():
    files = _files()
    _, actions = gfx.search_bank(files, 3)
    # The action bank starts 256 colors into the common Search palette.
    assert actions.extract(0).getpalette()[252 * 3:253 * 3] == [197, 247, 255]
    assert actions.cells[1][1][0][2] == 66
    _, book = gfx.sprite_bank(files, "_Data/Talk/Interface_11_01_s")
    right = book.extract(11).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    assert right.tobytes() == book.extract(12).tobytes()
    with pytest.raises(ValueError, match="shared"):
        book.insert(12, right)
    _, effects = gfx.sprite_bank(files, "_Data/Talk/Interface_13_02_01_s",
                                 "_Data/Talk/Interface_13_02_s")
    assert len(effects.cells) == 17
    with pytest.raises(ValueError, match="empty cell"):
        effects.extract(16)


def test_sweet_labels_preserve_the_heart_and_digits():
    files = _files()
    src, bank = gfx.sprite_bank(files, "_Data/FreeSweetSelect/Interface_17_00_s")
    original = [bank.extract(i).tobytes() for i in range(14)]
    target, _, bank.atlas = gfx.build_g16(gfx.read_tsv("g16"), files)[0]
    assert target == src
    assert any(original[13])
    assert bank.extract(13).getbbox() is None
    assert [bank.extract(i).tobytes() for i in range(2, 13)] == original[2:13]
    assert all(bank.extract(i).tobytes() != original[i] for i in (0, 1))


def test_book_profiles_roundtrip_and_retain_frame():
    files = _files()
    outputs = gfx.build_g23(gfx.read_tsv("g23"), files)
    assert len(outputs) == len(gfx.BOOK_ORDER) == 22
    for src, _, edited in outputs:
        _, original, card = gfx.linear_cell(files, src[:-5], gfx.PROFILE_REGIONS, 4)
        before = original.tobytes()
        gfx.pack_cell(src, original, card, gfx.PROFILE_REGIONS)
        assert original.tobytes() == before
        assert edited.tobytes() != before
        # Decode the actual serialized output to check the header and edges.
        fid = files.fmap[src]
        files.rom.files[fid] = gfx.reencode_ncgr(files.read(src), edited)
        _, _, after = gfx.linear_cell(files, src[:-5], gfx.PROFILE_REGIONS, 4)
        after.paste(card.crop((5, 21, 128, 178)), (5, 21))
        assert after.tobytes() == card.tobytes()


def test_book_nameplates_preserve_portrait_pixels():
    files = _files()
    outputs = gfx.build_g22(gfx.read_tsv("g22"), files)
    assert len(outputs) == 22
    for src, _, edited in outputs:
        before = gfx.parse_ncgr(files.read(src))["pixels"]
        end = 112 * 32
        assert before[:end] != edited.tobytes()[:end]
        assert before[end:] == edited.tobytes()[end:]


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
