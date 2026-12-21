# Doki Majo Plus — English Fan Translation v{VERSION}

Unofficial English fan translation patch for **Doki Majo Plus** (Nintendo DS, SNK Playmore, 2009).
No pre-patched ROMs are included; apply the `.xdelta` patch to your own clean dump of the Japanese game.

## How to patch

Use **xdelta3** (or Delta Patcher / xdelta UI):

```sh
xdelta3 -d -s "Doki Majo Plus (Japan).nds" "DokiMajoPlus_EN_v{VERSION}.xdelta" "Doki Majo Plus (EN).nds"
```

Verify your hashes before and after patching:

- **Base ROM (`Doki Majo Plus (Japan).nds`, `CN8J`):** {BASE}
- **Patched ROM (`dokimajo_en.nds`):** {PATCHED}

**Important:** Always perform a **cold boot** after patching. Savestates made on the Japanese ROM carry old code, font, and VRAM and will glitch or hang on the patched ROM.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story, novel mode & choices | Translated (69,218 script entries, 4,702 Sweet ECG phrases, 99 ARM9 strings) |
| Menus, items, encyclopedia & system messages | Translated (1,974 entries across 39 data tables) |
| Title menu, chapter cards, banners, skill guides & UI graphics | Translated (36 groups, 226 images) |
| Main title logo (G10, L1) | Left in Japanese (no official English logo exists) |
| Internal dev CG comments & microphone ASR readings | Left in Japanese (non-displayed `SetGalleryData.dat` comments + `WordData` ASR readings) |
| Credits roll & *Star Radish* UI | Already English in the original game |

## Tested in

- DeSmuME QA fork qa-5 (headless cold-boot smoke, 62 scene states, 6 save fixtures incl. stress saves, 37-sheet EN|JP visual QA tour, and 75,993/75,993 string coverage sweep).
- Real NDS hardware and GUI keyboard input were not hand-tested for this release.

## Known issues

- Minor stylistic notes deferred past v1.0 are tracked in the repo's `docs/polish.md`. All Critical and Important review findings were fixed; 22/22 story chapters passed review.
- Rare one-off spellings (Geid, Iosians, Motsutsuki, Platt, Urizen) are provisional.

## Credits & licence

Tools and English translation: MIT. Original game (c) SNK Playmore; this project is unofficial and not affiliated with them.
Fonts drawn for this project (MIT; see `docs/fonts.md`).
Made with extensive AI assistance (Codex, Gemini, and Claude). Corrections and bug reports are very welcome.
