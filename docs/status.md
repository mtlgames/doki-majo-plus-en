# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup passed). Last build: identity rebuild via build.py (2026-12-20).
- **Done:** Phase 0: template wired (`setup_repo.py`), DeSmuME QA fork qa-5 + armips v0.11.0 in `tools/`, selfcheck ok on the original dump, guard hook loaded (sed canary blocked in-session), doctor passes, smoke passes on `build/dokimajo_en.nds` (title screen). Phase 0 check is now `python -X utf8 tools/setup_check.py` (build + doctor --guard --smoke) because the harness runs checks through cmd.exe, which does not expand `$(...)`; write later checks the same shell-neutral way. Game: `DOKIMAJOPLUS` / CN8J, 256 MiB, 12756 NitroFS files.
- **Next:** Phase 1 recon: earlier patches, file formats, text encoding, scripts, fonts, graphics-text survey into `docs/re/`.
- **Known for phase 3:** `ndsrom.py` identity test is not yet byte-exact on this dump: 2 differing 4 KiB blocks (0x0 header bytes 0x80/0x15E, and around 0x1E3000, a FAT/FNT area). build.py currently writes that slightly-off rebuild; it boots.
- **Open bugs:** none.
- **Waiting on the user:** GUI keyboard input in `tools/desmume/desmume-qa/DeSmuME.exe` was not hand-checked (unattended run); headless selfcheck proved input reaches the game.
