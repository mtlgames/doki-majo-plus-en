# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [rom_map.md](rom_map.md) | Prior work, ROM header, NitroFS layout, compression, identity-diff root cause, ARM9 memory map & free space, 35 `CProc*` classes | verified |
| [text.md](text.md) | Shift-JIS encoding, all 3,104 script files & 210 opcodes, all 11 non-script `.dat` tables, ARM9 `.rodata` strings, `0x1B` control codes, buffer limits | verified |
| [font.md](font.md) | `_Data/font/font.NFTR` (12×11 1bpp, native ASCII CMAP/CWDH), live `DrawText`/`NNS_G2dTextCanvas` pipeline, Phase 5 typewriter hook plan | verified |
| [graphics.md](graphics.md) | Complete NitroFS 2D graphics-text survey (34 translatable groups + confirmed English/keep-JP assets, split NCGR note) | verified (Event/Normal BG CGs sampled) |
| [debug_engine.md](debug_engine.md) | 34 `CProc` IDs & `0x02062960` dispatcher, `g_GameData` (`0x0217E550`), Battle HP cheat, `CScriptMsg` string-viewer hook, save layout pointer | verified |
