# ROM Map, Compression, and Memory Layout

Addresses are for `rom/Doki Majo Plus (Japan).nds` (SHA-1 in `rom.sha1`).

## Prior Work and Localization Status
- **Verified (web survey, 2026-12-20):** Neither *Doki Majo Plus* (`どき魔女ぷらす`, SNK Playmore, 2009) nor its predecessors (*Doki Doki Majo Shinpan!*, *Duo*) received an official English release, and no completed English fan translation patch or public script-repacker exists.
- Because there is no official English release or logo, names use Hepburn romanization without macrons (Western order, honorifics kept per D1/D2), and the main title logo (`どき魔女ぷらす`) may be kept in Japanese per D5 while all UI menus, banners, chapter cards, skill sheets, and tutorials are translated.

## ROM Header and Structure
- **Verified (ndspy + raw header parse):**
  - Title: `DOKIMAJOPLUS`, Game ID: `CN8J`, Developer: `H4` (SNK Playmore), Version: `0`, UnitCode: `0` (NDS).
  - Total ROM size: `268,435,456` bytes (`0x10000000`, 256 MiB).
  - Header `used_rom_size` (`0x80`): `0x0EE99628` (~238.6 MiB used; `0x0EE99628..0x10000000` is `0xFF` cart padding).
  - `header_size` (`0x84`): `0x4000`.
  - FNT: `0x1A7600` (`241,321` bytes); FAT: `0x1E2600` (`102,048` bytes).
  - **ARM9 overlays: 0**, **ARM7 overlays: 0** (`OV9 = 0`, `OV7 = 0`). All game logic lives in `arm9.bin`.
  - **ARM9:** load `0x02000000`, entry `0x02000800`, length `0x17C238` (`1,557,048` bytes), `postData = 2106c0dea00b000000000000` (`moduleParams` at `arm9 + 0x0BA0`).
  - **ARM7:** load `0x02380000`, entry `0x02380000`, length `0x27080`.
  - **NitroFS:** `12,756` named files, all under `_Data/`, with **no nested PAK/NARC archives**.

## Compression
- **Verified (ARM9 header + full NitroFS magic scan):**
  - **ARM9 is uncompressed** (`moduleParams.compressed_static_end == 0x00000000` at `0x02000BB4`).
  - **Scripts, data tables, fonts, and 2D graphics are all uncompressed** loose NitroFS files (`.dat`, `.NFTR`, `.NCGR`, `.NCBR`, `.NCLR`, `.NSCR`, `.NCER`, `.NANR`, `.fmf`, `.bin`, `.txt`).
  - Only audio uses compressed formats: CRI ADX (`.adx`, 34 files, 97.03 MiB), CRI AHX (`.ahx`, 1,533 files, 54.95 MiB), and Nitro SDAT (`_Data/Sound/sound_data.sdat`, 1.58 MiB).

## Identity Rebuild Note (for Phase 3)
- **Verified (byte diff of `ndsrom.save()` vs original ROM):**
  - `tools/ndsrom.py` currently differs from the original dump at only 6 tiny spans:
    - `0x80..0x82` (`used_rom_size`: `0x0EE99628` vs `0x0EE99800`) and `0x15E..0x160` (header CRC16).
    - `0x1E3151..0x1E3158` and `0x1E3181..0x1E3188` inside FAT (`0x1E2600..0x1FB4A0`).
  - **Root cause:** Two **zero-byte files** exist in NitroFS:
    - `fileID=362`: `_Data/ASRData/Lang/JPLarge/phn.bin` (0 bytes, original FAT offset `0x09C2D2xx`)
    - `fileID=368`: `_Data/ASRData/Lang/JPSmall/phn.bin` (0 bytes, original FAT offset `0x09C3E6xx`)
  - `ndspy` places empty files at the end of the image (`0x0EE99800`), bumping `used_rom_size` and changing those two FAT entries. Preserving original offsets for 0-byte files in Phase 3 will make the identity build 100% byte-identical.

## ARM9 Memory Map and Free Space
- **Verified (`moduleParams` at `0x02000BA0` + xref scan):**
  - Static code + `.rodata` + `.data`: `0x02000000 .. 0x0217ACA0` (`0x17ACA0` bytes).
    - ARM9 `.rodata` strings/RTTI/vtables occupy roughly `0x0215EB00 .. 0x0217ACA0`.
  - Static BSS: `0x0217ACA0 .. 0x0220E2A0` (`0x93600` bytes).
  - Autoload list (`0x0217C220 .. 0x0217C238`, 2 entries):
    1. ITCM: `ram=0x01FF8000`, `size=0x1520`, `bss=0x0` (end `0x01FF9520`; ITCM arena-lo literal at `0x0200603C`).
    2. DTCM: `ram=0x027E0000`, `size=0x60`, `bss=0x1820` (end `0x027E1880`).
  - Main arena-lo literal (`0x0220E2A0`): referenced at `0x02000BB0` (`moduleParams.static_bss_end`) and `0x02006030` (`OS_InitArena`).
- **Free space for code hooks & relocated ARM9 strings (Phase 5/7):**
  - **Verified strategy (per NDS platform notes):** Append a 3rd resident autoload block at `0x0220E2A0` (e.g., `0x4000`–`0x8000` bytes, `bss=0`), update `autoload_list_end` (`0x02000BA4`), and bump the main arena-lo literal at `0x02006030` (and `0x02000BB0`) to the new end. Main RAM up to `0x023Fxxxx` has ~1.9 MiB free.
  - NitroFS files can grow freely because the ROM has ~17.4 MiB of unused `0xFF` padding at `0x0EE99628..0x10000000`.

## NitroFS Top-Level Directory Inventory (`_Data/`, 12,756 files)
- **Verified (full NitroFS walk):**
  - `_Data/Script/` (3,104 `.dat`): All scenario, character, scene, battle-common, sweet-mode, and trial bytecode scripts.
  - `_Data/Trial/` (2,149): Witch-check character poses, faces, gimmicks, collisions, script tables, UI effects/items.
  - `_Data/CharaBustUp/` (2,004): Bust-up character sprites (`TalkChara_00..26_*`) + high-ID overlays (`TalkChara_97..99_*` = location banner & evidence cards).
  - `_Data/Sound/` (1,568): `sound_data.sdat`, 34 `.adx` BGM, 1,533 `.ahx` SE/voices.
  - `_Data/Bg/` (1,109): Event/normal dialogue backgrounds, option/search/chapter-title/field BGs, tutorial sub-screen diagrams.
  - `_Data/Boss/` (831): Magic-battle fields, sprites, effects, VS banners, skill descriptions, hints, partner tags.
  - `_Data/Gallery/` (416): Gallery UI, thumbnails, `SetGalleryData.dat`.
  - `_Data/AdvMove/` (357): Map screens, region parts, menu icons, day info, `MenuCaption_*.dat`, `CharaTable/`, `SetField/`.
  - `_Data/Scene/` (356): Scene configs (`SceneData/`, `Logue/`, `Sweet/`), bust-up collisions, `Object/` event/item sprites.
  - `_Data/Book/` (150): Encyclopedia UI, profile cards, `BGList.dat`, `CharaList.dat`, `SetMonologue.dat`.
  - `_Data/Shooting/` (109): *Star Radish* shmup minigame assets (`Stage00..02.fmf/.dat`, sprites, BG).
  - `_Data/SurvivalRank/` (98): Survival mode ranking & titles UI.
  - `_Data/Talk/` (90): Dialogue box UI, `CharaName.dat`, `FreeBattleMember.dat`, `SweetSelect.dat`, SweetSelect room cards.
  - `_Data/Sweet/` (74): Sweet-mode UI, ECG/dictionary images, `ASRWordData/` voice-recognition word lists.
  - `_Data/StaffRoll/` (54): 27 English credits `.NCBR` + `.NCLR` pairs.
  - `_Data/MainTitle/` (43), `_Data/ChapterTitle/` (41), `_Data/BackUp/` (38), `_Data/FreeTrial/` (38), `_Data/ExtraMode/` (33), `_Data/ASRData/` (24), `_Data/GameOver/` (19), `_Data/Search/` (16), `_Data/ItemData/` (13), `_Data/WitchCheck/` (10), `_Data/Logo/` (6), `_Data/FreeSweetSelect/` (3), `_Data/font/` (2), `_Data/Secret/` (1).

## Game Process Classes (`CProc*`, Head Start for Phase 2)
ARM9 retains full C++ RTTI (`si_class_type_info` vtable at `0x0215EB58`), exposing all 35 `CProc*` scene/mode classes:
- **Core flow:** `CProcLogo` (`vt=0x0215ED24`), `CProcBootSystemLoad` (`0x021608CC`), `CProcBackupInit` (`0x0215FDE4`), `CProcMainTitle` (`0x0216DB10`), `CProcTitleLoad` (`0x0215F7AC`), `CProcChapterTitle` (`0x02166094`), `CProcLogue` (`0x0215EE7C`), `CProcAdvMapMove` (`0x021602C4`), `CProcAdvMove` (`0x02160664`), `CProcAdvTalk` (`0x0215EE54`), `CProcTrial` (`0x02161628`), `CProcBoss` (`0x02161BFC`), `CProcGameOver` (`0x021669F0`), `CProcStaffRoll` (`0x0215F9B4`).
- **Save/Load/Option:** `CProcBackUp` (`0x0215F288`), `CProcSave` (`0x0215F4EC`), `CProcLoad` (`0x0215F62C`), `CProcChapterEndSave` (`0x0215F50C`), `CProcClearSave` (`0x0215F590`), `CProcTrialSave` (`0x0216F9B4`), `CProcSurvivalSave` (`0x0216F954`), `CProcExtraSlotSave` (`0x0217ABD0`), `CProcSystemSave` (`0x0215FB30`), `CProcOption` (`0x0216FAD0`).
- **Extra/Bonus modes:** `CProcExtraMode` (`0x02166548`), `CProcGallery` (`0x0216BB40`), `CProcBook` (`0x021789B4`), `CProcSweet` (`0x021777F0`), `CProcFreeSweetSelect` (`0x0217AA2C`), `CProcFreeTrial` (`0x0216F224`), `CProcTrialCharaSelect` (`0x02162594`), `CProcFreeBattle` (`0x0216F64C`), `CProcSurvivalMode` (`0x0216DF7C`), `CProcSurvivalRank` (`0x0216D55C`), `CProcShooting` (`0x0216FED8`).
