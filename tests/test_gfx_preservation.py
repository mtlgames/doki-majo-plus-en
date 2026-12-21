"""Original-vs-English pixel-preservation check for all 36 graphics groups (all 226 manifest PNGs).

Addresses Phase 6 review Minor #3 and references/graphics.md §Edit and re-import:
decodes each original NitroFS image directly from the ROM, compares it against the saved
English output in gfx/out/<group>/ using rectcover.outside(), and fails on any pixel
changed outside the group's explicitly declared text/redraw rectangles.
"""
import struct
import sys
from pathlib import Path

import ndspy.rom
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
sys.path.append(SCRIPTS)

import gfx  # noqa: E402
import rectcover  # noqa: E402


@pytest.fixture(scope="module")
def rom_files():
    rom = ndspy.rom.NintendoDSRom(gfx.ROM_PATH.read_bytes())
    return gfx.RomFiles(rom)


def _rows(im: Image.Image) -> list[list[int]]:
    w, h = im.size
    px = im.tobytes()
    return [list(px[y * w:(y + 1) * w]) for y in range(h)]


def _orig_image(files: gfx.RomFiles, src: str) -> Image.Image:
    raw = b"".join(files.read(p) for p in gfx.graphic_parts(src))
    info = gfx.parse_ncgr(raw)
    return gfx.indices_to_image(info["w"], info["h"], info["bpp"], info["linear"], info["pixels"], [(0, 0, 0)] * 256)


def _saved_image(group: str, src: str) -> Image.Image:
    return Image.open(gfx.OUT_DIR / group / (Path(src).stem + ".png")).convert("P")


def _assert_outside_zero(orig: Image.Image, edited: Image.Image, rects: list[tuple[int, int, int, int]], label: str):
    assert orig.size == edited.size, f"{label}: size mismatch {orig.size} != {edited.size}"
    bad = rectcover.outside(_rows(orig), _rows(edited), rects)
    assert bad == [], f"{label}: {len(bad)} pixel(s) changed outside {rects}, first={bad[:10]}"


def _check_bank(files: gfx.RomFiles, group: str, src: str, bank, cell_rects: dict[int, list[tuple[int, int, int, int]]]):
    """Compare a 1D-OAM sprite bank cell-by-cell against its saved atlas PNG."""
    orig_atlas = bank.atlas.copy()
    orig_cells = {i: bank.extract(i) for i in cell_rects}
    edited_atlas = _saved_image(group, src)
    bank.atlas = edited_atlas.copy()
    for i, rects in cell_rects.items():
        en_cell = bank.extract(i)
        _assert_outside_zero(orig_cells[i], en_cell, rects, f"{group}/{Path(src).stem}[cell {i}]")
        bank.insert(i, orig_cells[i])
    # Restoring only the edited cells must reproduce every byte of the original atlas.
    assert bank.atlas.tobytes() == orig_atlas.tobytes(), f"{group}/{Path(src).stem}: untouched tiles modified"


def _check_linear_cell(files: gfx.RomFiles, group: str, stem: str, regions, bpp: int, rects):
    src, orig_atlas, orig_cell = gfx.linear_cell(files, stem, regions, bpp)
    edited_atlas = _saved_image(group, src)
    cursor = 0
    en_cell = Image.new("P", orig_cell.size)
    for x, y, w, h in regions:
        end = cursor + w * h // 8
        pixels = edited_atlas.crop((0, cursor, 8, end)).tobytes()
        en_cell.paste(Image.frombytes("P", (w, h), pixels), (x, y))
        cursor = end
    # Pixels past the linear cell region in the atlas (e.g. portrait tiles) must be untouched.
    assert edited_atlas.crop((0, cursor, 8, orig_atlas.height)).tobytes() == \
        orig_atlas.crop((0, cursor, 8, orig_atlas.height)).tobytes(), f"{group}/{Path(src).stem}: tail modified"
    _assert_outside_zero(orig_cell, en_cell, rects, f"{group}/{Path(src).stem}")


def test_all_36_graphics_groups_preserve_art_outside_declared_rects(rom_files):
    files = rom_files
    checked_groups = set()

    def flat(group, src, rects):
        _assert_outside_zero(_orig_image(files, src), _saved_image(group, src), rects, f"{group}/{Path(src).stem}")

    # G1: Title menu buttons (10 two-column cells + Free Sweet button)
    flat("g1", "_Data/MainTitle/OBJData/MainTitle01_01.NCBR",
         [(128 * (i // 5), 24 * (i % 5), 128, 24) for i in range(10)] + [(0, 232, 88, 24)])
    checked_groups.add("g1")

    # G2: Chapter title cards (9 NCBRs; only shared heading/subtitle linear object rows change)
    for i in range(9):
        base = f"_Data/ChapterTitle/ChapterTitleObject_01_{i:02d}."
        data = files.read(base + "NCER")
        rects = [(0, row, 8, w * h // 8) for cell in (0, 2)
                 for _, _, w, h, row in gfx.linear_objects(data, cell + 1, 4, 1)]
        flat("g2", base + "NCBR", rects)
    checked_groups.add("g2")

    # G3: Game Over buttons (4 word boxes; GAME OVER untouched)
    flat("g3", "_Data/GameOver/OBJ/Interface_05_01_m.NCBR",
         [(3, 43, 59, 18), (68, 43, 64, 18), (3, 67, 59, 18), (68, 67, 64, 18)])
    checked_groups.add("g3")

    # G4: Day/Time HUD (AM/PM/After/School/Day cells; digits 0-9 untouched)
    flat("g4", "_Data/AdvMove/DayInfo/Interface_00_04_m.NCBR",
         [(184, 128, 64, 128)])
    checked_groups.add("g4")

    # G5: Map menu & clock wings (4 menu + 4 clock rects; wings/BACK untouched)
    flat("g5", "_Data/AdvMove/MenuIcon/Interface_00_00_m.NCBR",
         [(x, y, w, 15) for y in range(6, 128, 32) for x, w in ((2, 66), (122, 48))])
    checked_groups.add("g5")

    # G6 & G7: Options & Data tab OAM banks (only label cells change; BGM/SE/VOICE & icons untouched)
    src6, bank6 = gfx.map_bank(files, 2)
    _check_bank(files, "g6", src6, bank6, {i: [(0, 0, *bank6.extract(i).size)] for i in (*range(28), 31)})
    checked_groups.add("g6")

    src7, bank7 = gfx.map_bank(files, 3)
    _check_bank(files, "g7", src7, bank7, {i: [(0, 0, *bank7.extract(i).size)] for i in range(15, 19)})
    checked_groups.add("g7")

    # G8: Area name banners (pointed enamel plate over baked-in JP lettering; backdrop untouched)
    for area in gfx.read_tsv("g8"):
        src = f"_Data/AdvMove/MainBack/AreaBg{area}_00_s.NCGR"
        rect = (0, 70, 256, 48) if area == "00_06" else (28, 70, 200, 41)
        flat("g8", src, [rect])
    checked_groups.add("g8")

    # G9: Save/Load buttons (SAVE and LOAD; EMPTY/SLOT/PLAY TIME/BACK untouched)
    flat("g9", "_Data/BackUp/OBJData/Interface_06_01_m.NCBR", [(7, 190, 44, 15), (7, 222, 44, 15)])
    checked_groups.add("g9")

    # G11: Search nameplates & action labels
    src11a, bank11a = gfx.search_bank(files, 0)
    _check_bank(files, "g11", src11a, bank11a, {i: [(2, 7, 77, 13)] for i in range(25, 35)})
    src11b, bank11b = gfx.search_bank(files, 3)
    _check_bank(files, "g11", src11b, bank11b, {i: [(46, 9, 44, 13)] for i in range(4)})
    checked_groups.add("g11")

    # G12: Talk Panda/Data HUD
    flat("g12", "_Data/Talk/Interface_00_00_00_m.NCBR", [(0, 147, 85, 14), (3, 183, 39, 15)])
    checked_groups.add("g12")

    # G13: Talk/Sweet Book & Free Battle selectors
    s13a, b13a = gfx.sprite_bank(files, "_Data/Talk/Interface_11_01_s")
    _check_bank(files, "g13", s13a, b13a, {0: [(2, 5, 114, 13)], 13: [(0, 0, 44, 10)], 14: [(0, 0, 44, 10)]})
    s13b, b13b = gfx.sprite_bank(files, "_Data/Talk/Interface_13_02_00_s", "_Data/Talk/Interface_13_02_s")
    _check_bank(files, "g13", s13b, b13b, {0: [(2, 7, 77, 13)]})
    s13c, b13c = gfx.sprite_bank(files, "_Data/Sweet/DicImg/Interface_11_02_01_s")
    _check_bank(files, "g13", s13c, b13c, {12: [(0, 4, 50, 12)], 13: [(0, 4, 50, 12)]})
    checked_groups.add("g13")

    # G14: Sweet confirmation & Reset Love button
    flat("g14", "_Data/Talk/SweetSelect/Interface_10_00_m.NCBR",
         [(152, 80, 28, 14), (184, 80, 41, 14), (152, 96, 28, 14), (184, 96, 41, 14), (174, 240, 46, 13)])
    checked_groups.add("g14")

    # G15: Sweet room cards (10 room banners; portrait/room art outside ribbon untouched)
    for i in range(10):
        left = 22 if i == 9 else 60
        flat("g15", f"_Data/Talk/SweetSelect/Interface_10_{i:02d}_s.NCGR", [(left, 146, 246 - left, 34)])
    checked_groups.add("g15")

    # G16: Free Sweet stats (Visits, Love, cleared counter; heart and digits untouched)
    s16, b16 = gfx.sprite_bank(files, "_Data/FreeSweetSelect/Interface_17_00_s")
    _check_bank(files, "g16", s16, b16, {0: [(0, 0, 78, 21)], 1: [(0, 0, 78, 21)], 13: [(0, 0, *b16.extract(13).size)]})
    checked_groups.add("g16")

    # G17: Sweet ECG font bank (full 177-cell kana sheet replaced with printable ASCII font; intentional full redraw)
    s17 = "_Data/Sweet/ECGImg/Interface_11_01_01_s.NCGR"
    orig17 = _orig_image(files, s17)
    _assert_outside_zero(orig17, _saved_image("g17", s17), [(0, 0, *orig17.size)], "g17/Interface_11_01_01_s")
    checked_groups.add("g17")

    # G18: Trial item header
    flat("g18", "_Data/Trial/TrialItem/Interface_01_00_m.NCBR", [(42, 6, 56, 16)])
    checked_groups.add("g18")

    # G19: Free Trial character nameplates (9 cells)
    s19, b19 = gfx.sprite_bank(files, "_Data/FreeTrial/OBJData/Interface_14_03_s", "_Data/FreeTrial/OBJData/Interface_14_01_s")
    _check_bank(files, "g19", s19, b19, {i: [(1, 6, 79, 15)] for i in range(9)})
    checked_groups.add("g19")

    # G20: Extra Episode header & 9 portrait captions
    base20 = "_Data/ExtraMode/OBJData/Interface_09_02_"
    for i in range(10):
        s20, b20 = gfx.sprite_bank(files, f"{base20}{i:02d}_s", base20 + "00_s")
        box = (2, 6, 125, 15) if i == 0 else (16, 74, 89, 21)
        _check_bank(files, "g20", s20, b20, {0: [box]})
    checked_groups.add("g20")

    # G21: Encyclopedia controls (BG + OAM bank)
    flat("g21", "_Data/Book/Sub/Interface_16_00_s.NCGR", [(162, 67, 88, 41)])
    s21, b21 = gfx.sprite_bank(files, "_Data/Book/Sub/Interface_16_01_s")
    _check_bank(files, "g21", s21, b21, {
        0: [(0, 2, 80, 24)], 17: [(0, 0, 80, 40)], 18: [(4, 0, 248, 16)],
        19: [(9, 4, 54, 16)], 20: [(9, 4, 54, 16)],
    })
    checked_groups.add("g21")

    # G22 & G23: Encyclopedia nameplates & profiles (22 each; portrait pixels & frames untouched)
    name_regions = ((0, 0, 64, 32), (64, 0, 32, 32), (96, 0, 16, 32))
    for i in range(len(gfx.BOOK_ORDER)):
        _check_linear_cell(files, "g22", f"_Data/Book/Main/Interface_16_01_{i:02d}_m", name_regions, 8, [(0, 6, 81, 15)])
        _check_linear_cell(files, "g23", f"_Data/Book/Main/Interface_16_02_{i:02d}_m", gfx.PROFILE_REGIONS, 4, [(5, 21, 123, 157)])
    checked_groups.update(("g22", "g23"))

    # G24: Survival header, Title List unique tiles, KO/Title cells, 25 rank badges
    flat("g24", "_Data/SurvivalRank/Main/Interface_07_03_00_m.NCBR", [(4, 6, 64, 15)])
    # Title List: only the unique header tiles inside screen rect (96..160, 6..25) may change.
    tl_stem = "_Data/SurvivalRank/Sub/Interface_07_00_01_s."
    tilemap = struct.unpack_from("<768H", files.read(tl_stem + "NSCR"), 36)
    tl_tiles = {tilemap[32 * (y // 8) + x // 8] for y in range(6, 25) for x in range(96, 160)}
    flat("g24", tl_stem + "NCGR", [(t % 32 * 8, t // 32 * 8, 8, 8) for t in sorted(tl_tiles)])
    base24 = "_Data/SurvivalRank/Sub/Interface_07_01_00_s"
    s24a, b24a = gfx.sprite_bank(files, base24)
    _check_bank(files, "g24", s24a, b24a, {
        15: [(0, 0, *b24a.extract(15).size)], 18: [(0, 0, *b24a.extract(18).size)],
        **{i: [(132, 5, 15, 16)] for i in range(30, 35)},
    })
    s24b, b24b = gfx.sprite_bank(files, "_Data/SurvivalRank/Sub/Interface_07_01_01_s", base24)
    _check_bank(files, "g24", s24b, b24b, {i: [(0, 0, *b24b.extract(i).size)] for i in range(25)})
    checked_groups.add("g24")

    # G25: 54 Boss VS banners (only rows 192..224 change; portrait art untouched)
    for i in range(18):
        for j in range(3):
            src = f"_Data/Boss/BattleDirectMsg/BossVs_01_{i:02d}_{j:02d}_m.NCBR"
            w = _orig_image(files, src).width
            flat("g25", src, [(0, 192, w, 32)])
    checked_groups.add("g25")

    # G26: Battle result KOs & 33 rank cells (.dat cell bounds)
    base26 = "_Data/Boss/BossDirect/Interface_04_01_"
    flat("g26", base26 + "00_m.NCBR", [(184, 0, 48, 16)])
    for n, count in ((1, 25), (2, 8)):
        src = base26 + f"{n:02d}_m.NCBR"
        cells = files.read(src[:-4] + "dat")
        rects = [(x, y, r - x + 1, b - y + 1) for x, y, r, b in
                 (struct.unpack_from("4B", cells, 1 + 5 * i) for i in range(count))]
        flat("g26", src, rects)
    checked_groups.add("g26")

    # G27: Boss pause confirm & 9 partner nameplates
    base27 = "_Data/Boss/BossEffect/BossCommonEffect00_"
    flat("g27", base27 + "00.NCBR", [(0, 200, 24, 12), (24, 200, 36, 12), (60, 200, 156, 12)])
    for i in range(9):
        flat("g27", base27 + f"01_{i:02d}.NCBR", [(0, 192, 128, 24)])
    checked_groups.add("g27")

    # G28: 9 split-NCGR skill guides (only the 2 or 3 description ribbons change; portraits untouched)
    for i in range(9):
        starts = (41, 76, 111) if i in (2, 8) else (51, 101)
        flat("g28", f"_Data/Boss/BossSubBg/Interface_04_03_{i:02d}_s0.NCGR", [(59, y, 183, 26) for y in starts])
    checked_groups.add("g28")

    # G29: 16 combat hint panels (2 stacked strips per file; portraits untouched)
    for series, bosses in ((1, (*range(9), 10, 11, 16, 17)), (2, (0, 1, 10))):
        for i in bosses:
            flat("g29", f"_Data/Boss/SubHint/Interface_04_{series:02d}_{i:02d}_s.NCGR",
                 [(58, 13, 192, 39), (58, 69, 192, 39)])
    checked_groups.add("g29")

    # G30: 9 boss partner tabs
    for i in range(9):
        flat("g30", f"_Data/Boss/SubTag/Interface_04_05_{i:02d}_s.NCGR", [(2, 8, 80, 15)])
    checked_groups.add("g30")

    # G31: 6 Sweet & Battle tutorial diagrams (n=2 intentionally transfers the clean heart backdrop)
    base31 = "_Data/Bg/Talk/Event/Sub/TalkBg_10_"
    flat("g31", base31 + "01_s.NCGR",
         [(74, 27, 108, 13), (20, 50, 84, 14), (20, 67, 96, 14), (43, 155, 56, 14), (184, 155, 56, 14)])
    flat("g31", base31 + "02_s.NCGR", [(0, 0, 256, 192)])  # whole heart backdrop transferred from 00_s
    flat("g31", base31 + "07_s.NCGR", [
        (4, 33, 110, 16), (144, 24, 107, 16), (5, 117, 87, 16),
        (50, 138, 79, 16), (133, 142, 87, 20), (193, 123, 59, 16),
    ])
    for n, x, y, w, slope in ((8, 36, 125, 77, 0.52), (9, 22, 83, 92, 0.26), (10, 33, 62, 137, 0.216)):
        top = y - 12 - round((w - 1) * slope)
        bot = y + 12
        flat("g31", f"{base31}{n:02d}_s.NCGR", [(x, top, w, bot - top)])
    checked_groups.add("g31")

    # G32: Academy location plate
    _check_linear_cell(files, "g32", "_Data/CharaBustUp/TalkChara_98_05",
                       ((0, 0, 64, 32), (64, 0, 64, 32), (128, 0, 16, 32)), 8, [(8, 5, 128, 20)])
    checked_groups.add("g32")

    # G33: 3 scene signs/banners
    flat("g33", "_Data/Scene/Object/ItemObj_01_05.NCBR", [(98, 3, 27, 7), (98, 29, 27, 7)])
    flat("g33", "_Data/Scene/Object/ItemObj_02_07.NCBR", [(4, 43, 6, 66)])
    flat("g33", "_Data/Scene/Object/ItemObj_02_11.NCBR", [(11, 4, 27, 78)])
    checked_groups.add("g33")

    # G34: 4 evidence close-up cards (only cover/spine/headline/name regions change)
    g34_rects = {
        7: [(18, 19, 78, 54)],   # Nuu cover + angled spine
        10: [(48, 22, 46, 27)],  # Princess Sakura book cover
        14: [(56, 31, 48, 19)],  # UMA newspaper headline
        15: [(22, 58, 37, 16)],  # Yuma's student handbook
    }
    for i, rects in g34_rects.items():
        _check_linear_cell(files, "g34", f"_Data/CharaBustUp/TalkChara_99_{i:02d}", gfx.ITEM_REGIONS, 8, rects)
    checked_groups.add("g34")

    # G35: Witch Check Yes/No confirmation cells (only linear object runs of cells 8..11 change)
    data35 = files.read(gfx.WITCH_STEM + ".NCER")
    rects35 = [(0, off, 8, w * h // 8) for cell, pal in ((8, 1), (9, 2), (10, 1), (11, 2))
               for _, _, w, h, off in gfx.linear_objects(data35, cell, 18, pal)]
    flat("g35", gfx.WITCH_STEM + ".NCBR", rects35)
    checked_groups.add("g35")

    # G36: School gate pillar & 2 paper talisman sheets
    flat("g36", "_Data/Bg/Talk/Normal/Main/TalkBg_02_07_m0.NCBR", [(43, 59, 66, 15)])
    charm_rects = [
        (54, 50, 20, 48), (68, 24, 59, 35), (0, 110, 60, 30), (60, 110, 64, 26),
        (0, 140, 82, 52), (0, 192, 26, 62), (26, 192, 32, 62), (58, 192, 68, 64),
    ]
    for suffix in ("01a", "02"):
        flat("g36", f"_Data/Scene/Object/EventObj_04_{suffix}.NCBR", charm_rects)
    checked_groups.add("g36")

    # G37: Nurse's Office placeholder box
    flat("g37", "_Data/Bg/Field/Field01.NCGR", [(16, 43, 224, 106)])
    checked_groups.add("g37")

    assert checked_groups == set(gfx.GROUPS), f"uncovered groups: {set(gfx.GROUPS) - checked_groups}"
