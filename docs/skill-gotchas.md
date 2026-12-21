# Skill Gotchas

- `build.py --marker` uses the ordinary build path by default. Pass `--out build/dokimajo_marker.nds` to keep a separate smoke-tested build.
- Split DS graphics can divide a tile. G28's second NCGR part starts with pixel data 48 bytes into an 8bpp tile. Join by byte offset before decoding and preserve both part lengths on export.
- A kana sprite bank can hide visible script text from both OCR and Shift-JIS scans. Match a screen phrase to cell IDs and search the script operands. Sweet Mode uses opcode CC for those strings.

- `references/platform-nds.md` A linear NCBR with width 8 and an NCER can store each object in row order separately. Check object dimensions before unpacking the strips. The Book profiles use 64x64 and 8x32 objects in the same cell.
- `references/translation.md` Run pairs after the final translator check. If a draft changes while review runs, compare all IDs to the pairs hashes and review the delta. The fix command checks only the IDs being patched.

- `references/platform-nds.md`: NitroSDK `crt0` runs `do_autoload` (`0x02000A1C`) *before* zeroing static BSS (`[moduleParams+0x0C .. moduleParams+0x10)`). When adding a resident autoload block at `static_bss_end`, keep `moduleParams+0x10` unchanged and bump only `OS_GetInitArenaLo(OS_ARENA_MAIN)` so `crt0` does not wipe the newly autoloaded block.
- `references/platform-nds.md`: `armips` v0.11.0 ARM mode expects pre-UAL syntax (`r10`/`r11`/`r12` instead of `sl`/`fp`/`ip`, `ldreqb`/`streqb`/`ldreqh` instead of `ldrbeq`/`strbeq`/`ldrheq`, `stmfd sp!`/`ldmfd sp!` and `mov r0, r0, lsr #1` instead of `lsr r0, r0, #1`), and lowercases symbol names in `-sym` output.
- `references/pipeline.md`: `sheet.py --div 0` raises `ZeroDivisionError`; use `--div 1` for unscaled/zoomed single-tile crops.
- `references/emulator-qa.md`: `emu.py` takes `--sav` (not `--save`) for battery save injection.
- `references/platform-nds.md`: Nitro RAHC stores tile height before width. Test rectangular NCBR files, as a square pilot hides a transpose. Use the actual .dat UV limits for each button, including the 88px Free Sweet cell among 128px title labels.
- `references/graphics.md`: A 1D Nitro sprite bank can have both tile dimensions set to 0xFFFF. Derive a whole-tile grid from the payload and apply the NCER mapping shift to each object's starting tile. A 32-tile-wide preview can have a partial last row.
- `references/platform-nds.md` 8bpp backgrounds can use extended palettes. Read the high nibble of NSCR entries to choose a 256-color bank. The save previews use banks 1 through 14.
- `references/graphics.md` For rectcover use the same BGR555 rounding on both images. The static survey and gfx.py disagree by one RGB level on many palette entries.
- `references/platform-nds.md` NCER tile offsets after the mapping shift count 32-byte units. Divide by two for 8bpp. Extended OBJ palettes select 256 colors per bank. Empty animation cells retain their index.
- `references/translation.md` Orca sets `SSH_CONNECTION=127.0.0.1 0 127.0.0.1 0` on local Windows consoles. With this marker, `agy login --status` reports signed out despite a valid keyring session. The local skill's `scripts/review_agent.py` omits only this exact marker for the `agy` child when `TERM_PROGRAM=Orca`. Regression test in `scripts/tests/test_review_agent.py`. Recheck after skill updates.
- `references/translation.md` Every level-two synopsis heading becomes a chapter file, even when it has no scripts. Use level three for background notes. Move obsolete generated files outside the manifest directory when reorganizing chapters.
- `scripts/qa_gate.py verdict` treats "None." followed by explanatory prose in Critical or Important as a finding. Ask reviewers to write just "None." under empty headings and put their explanation in Assessment.
- When checking dialogue attribution, replay both original header bytes. The nameplate uses the one-based `window_flag` unless a custom name overrides it. In this game, treating the second byte as the name index misidentified three speakers.
- `references/translation.md` A missing value interpolated into an English TSV can become literal `undefined` and still fit the box. Reject the placeholder before merging and check the finished script.
- `references/translation.md` Preserve the first ASCII space after a draft's delimiter. It can encode a leading full-width blank before a line break and x-offset.
- `references/translation.md` A character's thoughts and dialogue may be extracted separately. Interleave the two by offset for translation context, especially with phonetic kana.
- `references/emulator-qa.md` Pass `--rom build/dokimajo_en.nds` to this project's `view_strings.py --ids`. Its default is the Japanese dump for the demo.
- `references/graphics.md` In linear NCBR banks, decode each NCER object separately before joining a label. Witch Check's flash reuses normal pixels with an all-white palette. The selected state reverses the ink and outline indices.
- `references/translation.md` Measure formatted save labels using the displayed digits. Each of the two day placeholders supplies just one digit. Keep the byte check on the original format string.
- `scripts/qa_gate.py` The verdict cache remembers the first timestamp for identical TSV content. When a fresh review also says just “ok”, verify the reviewed snapshot against the manifest and include the report name and snapshot hash in the note column.
