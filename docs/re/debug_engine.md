# Process Dispatcher, Global State, Save Format, and String Viewer

Addresses are for `rom/Doki Majo Plus (Japan).nds` (SHA-1 in `rom.sha1`).

## Process Dispatcher (`CProc*`, Verified via `tools/debug/check_debug.py`)
- **Main loop transition (`0x02000F08` -> `0x020630F0`):** At the end of every frame, reads `next_proc_id = [g_CurrentProc + 8]`. When `!= -1`, calls virtual destructor (`0x02063140`), saves previous ID (`0x0217EF58`), and invokes `CreateProc(next_proc_id)` at `0x02062960` (34 cases `0x00..0x21`).
- **Globals:**
  - `0x0217E53C` (`u32`): `g_CurrentProcId` (`0x00..0x21`, updated at `0x02063078` once `CreateProc` finishes).
  - `0x0217E540` (`CProc*`): `g_CurrentProc` (current heap-allocated `CProc` object; `[cur + 8]` = `next_proc_id`).
- **All 34 `proc_id` values (`0x00..0x21`, verified from `0x02062960` switch table):**
  - `0x00` `CProcBootSystemLoad`, `0x01` `CProcBackupInit`, `0x02` `CProcLogo`, `0x03` `CProcMainTitle` (safe warp screen)
  - `0x04` `CProcAdvTalk`, `0x05` `CProcAdvMapMove`, `0x06` `CProcAdvMove`, `0x07` `CProcBoss`, `0x08` `CProcTrial`
  - `0x09` `CProcSave`, `0x0A` `CProcChapterEndSave`, `0x0B` `CProcLoad`, `0x0C` `CProcTitleLoad`
  - `0x0D` `CProcLogue`, `0x0E` `CProcChapterTitle`, `0x0F` `CProcGameOver`
  - `0x10` `CProcTrialCharaSelect`, `0x11` `CProcSurvivalRank`, `0x12` `CProcExtraMode`, `0x13` `CProcSurvivalMode`
  - `0x14` `CProcSystemSave`, `0x15` `CProcStaffRoll`, `0x16` `CProcClearSave`, `0x17` `CProcGallery`
  - `0x18` `CProcFreeTrial`, `0x19` `CProcFreeBattle`, `0x1A` `CProcSurvivalSave`, `0x1B` `CProcTrialSave`
  - `0x1C` `CProcOption`, `0x1D` `CProcShooting`, `0x1E` `CProcSweet`, `0x1F` `CProcBook`
  - `0x20` `CProcFreeSweetSelect`, `0x21` `CProcExtraSlotSave`

## Global Game State (`g_GameData` at `0x0217E550`, `0xCE0` bytes — Verified)
Returned by `0x0206BF4C`; cleared in boot init `0x0206BE94`.
- **Options (`0x0217E550`, 8 B):** `0x0206BF58` — touch mode, double-touch speed, battle difficulty, trial display, sound volumes.
- **System Save (`0x0217E558`, `0x4C0` B):** `0x0206BF64`
  - `0x0217E6D4..0x0217E6FB` (`+0x17C`, 40 B): persisted Free-Sweet room unlocks (copied into `slot + 0x402` by `0x0206D83C` using `MI_CpuCopy8(src=r0, dst=r1, len=r2)` at `0x0200746C`).
  - `0x0217E918..0x0217E91E` (`+0x3C0..+0x3C6`): 7 MainTitle Extra menu unlocks.
  - `0x0217E920..0x0217E93D` (`+0x3C8`): Extra Episode unlocks; `0x0217E93E..0x0217E9DD` (`+0x3E6`): Gallery CG unlocks; `0x0217E9DE..0x0217EA17` (`+0x486`): Survival title unlocks.
- **Slot Save (`0x0217EA18`, `0x42C` B):** `0x0206BF74`
  - `0x0217EAF0..0x0217EC1B` (`+0x0D8`): story flags; `0x0217EC1C..0x0217EC7F` (`+0x204`): chara/scene progress (`0x0206C540`/`0x0206C55C`).
  - `0x0217ED5C..0x0217EDBF` (`+0x344`): 100 Reverse Panda flags.
  - `0x0217EDF0..0x0217EDFE` (`+0x3D8`): 15 inventory item IDs; `0x0217EDFF` (`+0x3E7`): item count.
  - `0x0217EE00` (`+0x3E8`): Day; `0x0217EE01` (`+0x3E9`): Time (0=Morning, 1=Afternoon, 2=After School); `0x0217EE02` (`+0x3EA`): Chapter (`0..8`, `8` selects `AreaData01` beach map in `CProcAdvMapMove` `0x0202CD38`).
  - `0x0217EE03` (`+0x3EB`): Logue mode (`1`=Prologue, `0`=Epilogue); `0x0217EE04` (`+0x3EC`): Clear Save flag (when `1`, loading jumps to `CProcLogue` NG+ instead of `CProcAdvMapMove`); `0x0217EE05` (`+0x3ED`): Clear count (`0..99`).
  - `0x0217EE06` (`+0x3EE`): Boss ID; `0x0217EE07..0x0217EE0F`: Partner unlock flags; `0x0217EE10..0x0217EE18`: Partner party active flags; `0x0217EE1A..0x0217EE41`: Free-Sweet room unlocks.
- **Transition Parameters (`0x0217EF1C..0x0217F22F`):**
  - `0x0217EF1C` (`u32`): Has save data flag (enables Continue on MainTitle).
  - `0x0217EF20` (`u8`): `AdvTalk` chara/script folder ID; `0x0217EF24` (`u32`): mode; `0x0217EF28` (`u8`): sub-ID; `0x0217EF29` (`u8`): Logue sub-ID.
  - `0x0217EF3C` (`u32`): explicit script-ID override (`1` → `CProcAdvTalk` loads `ScriptCharaData/Chapter%02d/%02d/%02d_%d_%03d.dat` using `u16` script ID at `0x0217EF40`).
  - `0x0217EF42..0x0217EF44`: `SceneData/%02d_%02d/%02d.dat`; `0x0217EF45..0x0217EF46`: `AdvMove` field IDs.
  - `0x0217EF4C` (`u8`): Trial character ID; `0x0217EF4D` (`u8`): Sweet character ID; `0x0217EF54` (`u8`): `AdvMapMove` cursor area.

## Search nameplates and controls

Load `tools/debug/search.lua` after `tools/debug/warp.lua` with `--debugger --var "SCENE='adv_talk'"`,
`--frames 1120 --shots 820,850,880,910,940,970,1000,1030,1060,1090`. The two draw sites
at `0x020387D0` and `0x02039A6C` pass a cell number on the stack to `0x0207D39C`.
The tour cycles the nameplates and swaps Log for Stroke halfway through. It tests display only.

## Map banners

Use `--debugger --var AREA=N` with `adv_map` (0–5) or `adv_map_beach` (0–1), frame 960.
At `0x0202D3A4` the game reads the cursor from `0x0217EF54` and falls back to the first open
destination if the selected one is locked. The optional hook enables the requested destination
in the live map records at `[r4 + 0x414] + N * 0x51C + 0x8C` before the check.

## Battle HP Cheat (`GOD=1`, Verified at `0x0207EFF0..0x0207F024`)
- During `CProcBoss` (`7`), `CProcSurvivalMode` (`19`), or `CProcFreeBattle` (`25`), `bmgr = [g_CurrentProc + 0x10]`, active partner count = `[bmgr + 0x11]` (1..9), and partner HP array (`s16`) is at `bmgr + 0x40 + i*2` (max `100`).

## String Viewer Hook (`tools/debug/viewer.lua`, Verified via `view_strings.py --demo`)
- `CScript` nodes form an intrusive doubly-linked list (`0x02075DDC`): `prev = [node + 4]`, `next = [node + 8]`.
- `CScriptMsg::Exec` (`0x0205FA48`, `r0 = node`) is followed by `CScriptWaitMsgEnd` (`wait1 = [node + 8]`) and `CScriptKeyWait` (`wait2 = [wait1 + 8]`).
- Setting `[wait2 + 8] = node` creates a clean 3-node loop (`Msg -> WaitMsgEnd -> KeyWait -> Msg`).
- `CScriptMsg` fields: `[node + 0x10]` = `CScriptManager*` (`CMsgWindow*` = `mgr + 0xD8`), `[node + 0x14]` = nameplate (`0` hides nameplate, `spk + 1` indexes `CharaName.dat[spk]`), `[node + 0x15]` = `s8 speaker_id`, `[node + 0x18]` = `has_custom_name`, `[node + 0x20]` = `custom_name_ptr`, `[node + 0x24]` = `text_ptr`.
- `CMsgWindow` typewriter completion: `[win + 0x65C]` (`total_len`), `[win + 0x668]` (`cur_pos`). Typewriter is complete when `total_len > 0 and cur_pos >= total_len`.
- Scratch RAM: `0x023DC000` (1 KiB text) and `0x023DC400` (256 B custom name), safely below Main Arena Hi (`0x023E0000`).

## Save File Format
Full flash layout, double-buffered bank structure, and 32-bit byte-sum checksum (`0x02079344`) are documented in [tools/debug/save_layout.md](../../tools/debug/save_layout.md) and implemented/tested in `tools/debug/save.py` + `tests/test_save_editor.py`.
