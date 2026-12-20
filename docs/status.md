# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (phase 1 recon passed). Last build: identity rebuild via build.py (2026-12-20).
- **Done:**
  - Phase 0: template wired (`setup_repo.py`), DeSmuME QA fork qa-5 + armips v0.11.0 in `tools/`, selfcheck ok, guard hook loaded, doctor & smoke pass (`python -X utf8 tools/setup_check.py`). Game: `DOKIMAJOPLUS` / `CN8J`, 256 MiB, 12,756 NitroFS files.
  - Phase 1: complete RE documented in `docs/re/` (`rom_map.md`, `text.md`, `font.md`, `graphics.md`). No prior English fan patch or official localization exists. Zero overlays; ARM9 (`0x17C238` bytes) and all scripts/tables/graphics/NFTR are uncompressed loose NitroFS files. Full `CScript` opcode factory (`0x0205BBDC`, 210 active opcodes `0x00..0xE6`) verified by parsing 3,104/3,104 `_Data/Script/` files to EOF (`69,218` entries / `47,194` unique; 0 kana in non-text args); all 11 non-script text `.dat` tables verified to EOF; ARM9 `.rodata` (`0x0215F078..0x0217AB9C`) mapped; `0x1B` control codes and `0x02053FA0` 2-byte typewriter caveat disassembled; live draw path (`0x0207AC24` -> `NNS_G2dTextCanvasDrawTaggedText`, `_Data/font/font.NFTR` 12×11 1bpp Shift-JIS with native ASCII CMAP/CWDH) verified via DeSmuME exec hook; ARM9 autoload/arena free hook RAM (`0x0220E2A0+`) and all 35 `CProc*` RTTI classes mapped; full NitroFS graphics-text survey (`G1`–`G34`, plus 27 already-English credits and split `BossSubBg` NCGRs) recorded in `docs/re/graphics.md`.
- **Next:** Phase 2 debug tool: build `tools/debug/warp.lua`, `tools/debug/scenes.tsv`, save editor (`tools/debug/save.py`), and string viewer using the mapped `CProc*` classes and `0x0205FA48` / `0x0207AC24` hooks; pass `scene_states.py regen` and `--sav-cases`.
- **Known for phase 3:** `ndsrom.py` identity diff is caused by 2 zero-byte NitroFS files (`_Data/ASRData/Lang/JPLarge/phn.bin` id=362 and `JPSmall/phn.bin` id=368) that `ndspy` places at ROM end (`0x0EE99800`) instead of their original FAT offsets (`0x09C2D2xx` / `0x09C3E6xx`). Preserving original offsets for 0-byte files fixes the diff.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/desmume-qa/DeSmuME.exe` was not hand-checked (unattended run); headless selfcheck proved input reaches the game.
