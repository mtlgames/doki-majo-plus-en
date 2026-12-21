# Doki Majo Plus English translation

Unofficial English fan translation of **Doki Majo Plus** (Nintendo DS, SNK Playmore, 2009): the source text and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story, novel mode & choices | Translated (69,218 script entries, 4,702 Sweet ECG phrases, 99 ARM9 strings) |
| Menus, items, encyclopedia & system messages | Translated (1,974 entries across 39 data tables) |
| Title menu, chapter cards, banners, skill guides & UI graphics | Translated (36 groups, 226 images) |
| Main title logo (`どき魔女ぷらす` — G10, L1) | Left in Japanese (D5: no official English logo exists) |
| Internal dev CG comments & microphone ASR readings | Left in Japanese (130 non-displayed `SetGalleryData.dat` comments + 722 `WordData` ASR readings) |
| Credits roll (`StaffRoll/`) & *Star Radish* UI | Already English in the original game |

Known issues: 1,922 minor stylistic suggestions in `docs/polish.md` are deferred past v1.0 (all Critical/Important review findings resolved; 22/22 story chapters and 37/37 zoomed visual-QA sheets passed). Rare one-off spellings (`Geid`, `Iosians`, `Motsutsuki`, `Platt`, `Urizen`) are provisional. Tested headless in DeSmuME QA fork qa-5; real hardware and GUI keyboard input have not been hand-tested.

## Base ROM

- File: `rom/Doki Majo Plus (Japan).nds` (Game ID `CN8J`, `DOKIMAJOPLUS`)
- Size: `268,435,456` bytes (256 MiB)
- CRC32: `C3CF280C`
- MD5: `7ce94e16eaa2680561fdb27d16a4d1ac`
- SHA-1: `3c7a6c3ea2b63adce9bab80a38669b705f1e240b`

Always **cold boot** after patching; older savestates carry the original code, font, and VRAM.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, QA checks, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ (`pip install ndspy capstone keystone-engine pillow`) and your own dump of the Japanese game.

```sh
git clone https://github.com/minhnhattonthat/doki-majo-plus-en
cd doki-majo-plus-en
# copy your dump to: rom/Doki Majo Plus (Japan).nds
#   (268,435,456 bytes, SHA-1 3c7a6c3ea2b63adce9bab80a38669b705f1e240b; see rom.sha1)
python -X utf8 build.py                          # -> build/dokimajo_en.nds
python -X utf8 tools/check.py                    # tests + text lint + box gate + romdiff
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SNK Playmore's and is included only so
the translation can be checked against it. Doki Majo Plus is (c) SNK Playmore; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Codex, Gemini, and Claude). Corrections are very welcome.
