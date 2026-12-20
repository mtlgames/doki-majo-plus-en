# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 4. Extract in progress (phase 3 identity build passed). Last build: identity rebuild via build.py (2026-12-20).
- **Done:**
  - Phase 0: template wired (`setup_repo.py`), DeSmuME QA fork qa-5 + armips v0.11.0 in `tools/`, selfcheck ok, guard hook loaded, doctor & smoke pass (`python -X utf8 tools/setup_check.py`). Game: `DOKIMAJOPLUS` / `CN8J`, 256 MiB, 12,756 NitroFS files.
  - Phase 1: complete RE documented in `docs/re/` (`rom_map.md`, `text.md`, `font.md`, `graphics.md`). Full `CScript` opcode factory (210 active opcodes), 3,104 scripts, 11 `.dat` tables, ARM9 `.rodata`, `font.NFTR` (12×11 1bpp Shift-JIS with native ASCII CMAP/CWDH), `0x02053FA0` 2-byte typewriter caveat, and 34 graphics-text groups mapped.
  - Phase 2: debug tool suite complete and verified (`python -X utf8 tools/debug/check_debug.py` exits 0: 62/62 scenes + 3/3 edited saves + 6-string viewer demo).
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: 62 cold-boot warps via `g_CurrentProcId` (`0x0217E53C`) / `CreateProc` (`0x02062960`) covering Title (+ Extra P1/P2), Options (+ Sound tab), all 4 Save/Load screens, all 9 Chapter Title cards, all 9 chapter prologues + Ch1/Ch9 epilogues, AdvMap (+ Ch9 Beach map, Menu, Item description, Data/Panda grid), AdvMove, AdvTalk/Search, Choice box, Backlog, Novel mode, Trial (+ Item menu, Free Trial), Boss (+ VS banner, Maho, Maria, Free Battle, Survival, Survival Rank & Title List), Free Sweet Select, Sweet Mode (+ Dictionary/Word Select), Extra Mode (+ launched episode), Gallery (+ opened CG), Book (+ Voice/Scene mode), *Star Radish*, Game Over, and Staff Roll; opt-in `GOD` (pins battle partner HP) and `FAST` cheats.
    - `tools/debug/save.py` + `tools/debug/save_layout.md` + `work/saves/*.dsv` + `tests/test_save_editor.py`: game-written base `.dsv` (`ch1_base.dsv`) and edited saves (`ch5_midgame.dsv`, `ch9_complete.dsv`) with double-buffered 32-bit byte-sum checksums (`0x02079344`); all 3 boot cold through `Title > Continue > Slot 1 > Yes` to `CProcAdvMapMove` (`0217E53C=05`).
    - `tools/debug/viewer.lua` + `tools/debug/view_strings.py`: hooks `CScriptMsg::Exec` (`0x0205FA48`), loops `CScriptMsg -> CScriptWaitMsgEnd -> CScriptKeyWait`, renders arbitrary strings/speakers/custom names/control codes in the real dialogue box, logs `TEXT <id>` for `textcover.py`, and builds zoomed contact sheets.
    - RE documented in `docs/re/debug_engine.md`.
  - Phase 3: identity build byte-identical (`python -X utf8 -m pytest -q tests/test_identity.py`): `tools/ndsrom.py` keeps the retail FAT entries (start == end) for zero-length files so ndspy no longer appends them at the image end; used size and header CRC recomputed and match `0x0EE99628` / `0xCF17`. `build/dokimajo_en.nds` == `rom/Doki Majo Plus (Japan).nds` (SHA-1 identical).
- **Next:** Phase 4 extract: implement text extraction to the repo format with full text-range coverage and an encode(decode()) roundtrip test (`docs/re/text.md`).
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/desmume-qa/DeSmuME.exe` was not hand-checked (unattended run); headless selfcheck proved input reaches the game.
