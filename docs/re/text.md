# Text Encoding, Formats, Pointers, and Control Codes

Addresses are for `rom/Doki Majo Plus (Japan).nds` (SHA-1 in `rom.sha1`).

## Encoding
- **Verified (NFTR header + live DeSmuME exec hook on `0x0207AC24` and `0x0205FA48`):**
  - All game text uses standard **Shift-JIS (CP932)**, uncompressed, matching `_Data/font/font.NFTR` (`encoding = 2`).
  - The NitroSystem NFTR decoder (`NNS_G2dGetCharCodeFromSJIS` at `0x020D22B4`) checks lead bytes `0x81..0x9F` and `0xE0..0xFC` as 2-byte Shift-JIS and treats bytes `< 0x80` as 1-byte ASCII (`0x20..0x7E` is already mapped in CMAP #0).
  - **CRITICAL ENGINE CAVEAT — Verified (disassembly of `0x02053FA0`):** The dialogue typewriter (`0x02053CFC..0x02054018`) **unconditionally copies 2 bytes per tick** (`mov r2, #2; bl memcpy`) for every non-`0x1B`, non-`0x0D`, non-`0x0A` byte. Feeding odd-length 1-byte ASCII into dialogue scripts without patching `0x02053FA0` will desynchronize on `0x1B`/`0x0A` or read past string end. See [`font.md`](font.md) for the Phase 5 hook plan.

## Complete Inventory of Text Sources

| Source | Files | Entries | Encoding / Format | State |
|---|---:|---:|---|---|
| `_Data/Script/` (all subdirs incl. `Trial/PackScript*.dat`) | 3,104 | 69,218 (47,194 unique) | Sequential bytecode (`u16` cmd count + opcodes); no internal byte offsets | **verified** (3,104/3,104 parsed to EOF; 0 kana in non-text args) |
| `_Data/AdvMove/MenuData/MenuCaption_*.dat` | 3 | 12 | `u8 count`, then `count × (u16 len + SJIS)` | **verified** (exact EOF) |
| `_Data/ItemData/Data/ItemCaption_*.dat` | 10 | 27 | `u32 count`, then `count × (u32 id + u32 len + SJIS)` | **verified** (exact EOF) |
| `_Data/Book/ListData/BGList.dat` | 1 | 93 | `u8 count`, then `count × (u8 len + SJIS + 3B meta)` | **verified** (exact EOF) |
| `_Data/Book/ListData/CharaList.dat` | 1 | 1,367 (21 charas) | Nested `u8` counts: name + 3B, poses `(u8 len + SJIS + 3B)`, voices `(u8 len + SJIS + 3B)` | **verified** (exact EOF) |
| `_Data/ExtraMode/SetExtraData.dat` | 1 | 18 | `u8 count`, then `count × (u8 len + SJIS + 9B meta)` | **verified** (exact EOF) |
| `_Data/Gallery/SetGalleryData.dat` | 1 | 130 | `u8 count`, then `count × (17B meta + u8 len + SJIS)` | **verified** (exact EOF) |
| `_Data/Talk/CharaName.dat` | 1 | 103 | `u8 count`, then `count × (u8 len + SJIS + 6B meta)` | **verified** (exact EOF) |
| `_Data/Talk/FreeBattleData/SetData/FreeBattleMember.dat` | 1 | 18 | `u8 count`, then `count × (u8 len + SJIS)` | **verified** (exact EOF) |
| `_Data/Talk/SweetSelect/SweetSelect.dat` | 1 | 30 (10 rooms) | `u8 count`, then `count × (14B meta + u8 loc_len + SJIS + u8 msg_cnt + msg_cnt × (u8 len + SJIS))` | **verified** (exact EOF) |
| `_Data/Sweet/ASRWordData/DicData/DicData*.dat` | 10 | 60 | `u8 count`, then `count × (u8 len + SJIS)` (Sweet-mode category names) | **verified** (exact EOF) |
| `_Data/Sweet/ASRWordData/WordData/WordData*.dat` | 10 | 246 display (+ 722 ASR) | `u8 count`, then `count × (u8 dlen + SJIS_disp + 2B flags + u8 rcnt + rcnt × (u8 rlen + SJIS_kana) + 3B trailer)` | **verified** (exact EOF) |
| ARM9 `.rodata` (`0x0215F078..0x0217AB9C`) | 1 | ~60 | Null-terminated SJIS strings referenced via ARM literal pools (UI prompts, save/load errors, unlocks, format strings) | **verified** (ARM9 scan + boot tour) |

### Unused / Non-Translatable Text Files
- `_Data/ASRData/DicData/` (`CheckASRWord00.dat`, `test.dat`) and `_Data/ASRData/WordData/WordData00..02/` (10 files): **verified unused** — no path references exist in ARM9; only `_Data/ASRData/Lang/JPLarge|JPSmall/*.bin` (Japanese acoustic models) and `_Data/Sweet/ASRWordData/` are referenced.
- `_Data/font/readme_font.txt` (65 bytes): unused developer note (`複数フォントを用意する前提で、cpkにファイルを複数パックしています`).
- `_Data/Sweet/ASRWordData/WordData/WordData*.dat` katakana reading lists (722 strings): fed to the Japanese microphone voice recognizer (`JPLarge`/`JPSmall`). Keep katakana readings intact so mic recognition does not break; only the display strings (`dlen`) and `DicData` category labels are player-facing.

## Script Bytecode Format (`_Data/Script/**/*.dat`)
- **Verified (ARM9 factory disassembly at `0x0205BBDC` + full parse of all 3,104 files):**
  - Regular script files (`Logue/`, `ScriptCharaData/`, `ScriptSceneData/`, `ScriptCommonData/`, `Sweet/` — 3,093 files):
    - `u16 command_count` followed by `command_count` sequential commands `[u8 opcode][args...]`.
  - Packed Trial script files (`_Data/Script/Trial/PackScript00..10.dat` — 11 files):
    - `u16 sub_count` followed by `sub_count` entries `[u16 byte_len][u16 sub_id][byte_len bytes of regular script stream]`.
  - **Pointers / Jumps:** There are **no internal byte offsets** anywhere in script streams. Labels (`0x00 CScriptLabel`) and jumps (`0x01 CScriptJump`, `0x02 CScriptIf`, `0x3A CScriptChoice`, `0x3C CScriptRandJump`, `0x8C CScriptSwitch`) use 1-byte logical label IDs resolved after all commands are instantiated into a `CScript*[]` array (`0x0205DDDC`). Therefore, changing string lengths only requires updating the string's own length prefix (and `PackScript`'s `u16 byte_len` for Trial scripts).
  - **Opcode factory (`0x0205BBDC`):** Switch table at `0x0205BBF4` covers opcodes `0x00..0xE6` (231 slots: 210 active, 21 unused returning `NULL`).
    - **199 opcodes** have linear fixed-size `Load()` methods (`vt[3]`) calling `0x0205DD8C(stream, dst, len)`.
    - **11 opcodes** have dynamic/branching `Load()` methods:
      - `0x02 CScriptIf` (`0x02059D00`): `3B` + recursive `CScriptIfBox` (`u8 cnt`, `(cnt-1)` ops if `cnt>1`, `cnt × (u8 type: 0→nested CScriptIfBox, 1→7B CScriptIfChild)`).
      - **`0x03 CScriptMsg`** (`0x0205FBB4`) — **62,956 entries** + **2,239 custom names**:
        - `u8 window_flag`, `u8 speaker_id` (usually `0xFF`), `u8 has_custom_name`.
        - The displayed name comes from `CharaName.dat[window_flag - 1]` for nonzero flags unless a custom name overrides it. Preserve both header bytes. For example, Chapter09/08/00_0_000 at 2BF0 has bytes 77 and 0 (decimal) and shows Kiara Kanan. See [debug engine](debug_engine.md) and the captures in `work/qa/wave17/nameplates/`.
        - If `has_custom_name == 1`: `u8 name_len` + `name_len` bytes SJIS.
        - `u8 text_len` + `text_len` bytes SJIS. (**Max 255 bytes!**)
      - **`0x3A CScriptChoice`** (`0x020584B8`) — **3,253 choice strings**:
        - `u8 count`, `count × u8 target_label`, `count × (u8 choice_len + choice_len bytes SJIS)`. (**Max 255 bytes per choice!**)
      - `0x3C CScriptRandJump` (`0x0205B578`): `u8 cnt` + `cnt` bytes.
      - `0x8A CScriptCalculate` (`0x02082A70`): `u8 a, u8 b, u8 cnt` + `cnt × 7B`.
      - `0x8C CScriptSwitch` (`0x02082E04`): `u8 a, u16 b, u8 cnt` + `cnt × 4B`.
      - `0x8D CScriptChangeReaction` (`0x02055D4C`): `u8 cnt` + `cnt` bytes.
      - `0xA2 CScriptSetSearchCharaIcon` (`0x020601B4`): `u8 cnt` + `cnt` bytes.
      - **`0xCA CScriptNovel`** (`0x0211744C`) — **588 entries**:
        - `u8 flag`, `u8 speaker_id`, **`u16 text_len`** + `text_len` bytes SJIS.
      - `0xCC CScriptSetSweetAkujiVoice` (`0x021204FC`): `u8 mode`; if `0`: `1B`, else `u8 cnt` + `cnt` bytes.
        - Mode 1 displays scrolling thoughts using **NCER cell IDs**. For example `Sweet/Chara00/00_036.dat` at `038A` has `0C 22 27 0C 2D 1A 03 1F` for きっときのせいだ. Phase 6 found 4,702 phrases (4,041 distinct) in 218 files. The separate 722 ASR readings are unchanged.
        - `tools/sweet_ecg.py` maps cells 0–82 from U+3041, 83–168 from U+30A1 with a hole at 146, and 169–173 to ー～！？…. The English font uses the first 95 populated cells in ASCII order. Use plain text without control codes and at most 38 characters (longest retail phrase, 16 px per sprite, scrolling).
        - `tools/extract.py dump` stores these spans separately under `script/ecg/Sweet/` so existing dialogue files retain their IDs. Insertion combines both sets of edits against retail offsets. The English cells and scripts switch together when every phrase has English. Marker builds label unfinished phrases for testing. See G17 in `graphics.md`.
      - **`0xCF CScriptMsgEx`** (`0x02125664`) — **182 entries**:
        - Calls `CScriptMsg::Load` (`0x0205FBB4`) + `1B` extra flag.
  - **Blind-spot check (verified):** Scanning all concatenated non-text opcode arguments across all 3,104 scripts yields **0** Shift-JIS kana runs.

## Control Codes (`0x1B` Escape Sequences & Newlines)
- **Verified (disassembly of `0x02053CFC`, `0x020542A4`, `0x02054594`, `0x02020624`, `0x021184A0` + census of all 69,218 script entries):**

| Bytes | Length | Where used | Meaning | Script Count |
|---|---:|---|---|---:|
| `1B 01` | 2 B | Script dialogue/novel | Line break (`y += 13`, resets X; increments line counter) | 52,804 |
| `1B 02` | 2 B | Script dialogue/novel | Set text color to default (`[r4 + 0x8da]`) | 1,130 |
| `1B 03` | 2 B | Script dialogue/novel | Set text color to palette index `6` | 1,151 |
| `1B 04` | 2 B | Script dialogue/novel | Set text color to palette index `3` | 0 (supported in code) |
| `1B 05` | 2 B | Script dialogue/novel | Set text color to palette index `1` | 502 |
| `1B 14 1B <spd>` | 4 B | Script dialogue/novel | Set typewriter speed (`[r4 + 0x662] = spd`) | 305 |
| `1B 15` | 2 B | Script dialogue/novel | Draw inline 12×12 icon #0 (`0x02053860`), advance X by 12 px | 1,632 |
| `1B 16` | 2 B | Script dialogue/novel | Draw inline 12×12 icon #1 (`0x02053860`), advance X by 12 px | 1,667 |
| `1B 17` | 2 B | Script dialogue/novel | Draw inline 12×12 icon #2 (`0x02053860`), advance X by 12 px | 270 |
| `1B 1E 1B <r1> <r2>` | 5 B | Script dialogue (`0x02054594`) | Dynamic variable substitution (inserts formatted value from `0x020546D0(ctx, r1, r2)` into `0x230`-byte expand buffer) | ~10 |
| `1B 1F 1B <n>` | 4 B | Script dialogue/novel | Horizontal X offset advance by `((int8)(n - 0x0B) * 12) / 2` = `(n - 11) * 6` px | 954 |
| `1B 01` / `1B 02` | 2 B | `ItemCaption_*.dat` (`0x02020624`) & Sweet/ASR (`0x021184A0`) | Color switch: `1B 01` → color 1 (normal), `1B 02` → color 2 (highlight) | in all ItemCaptions |
| `0A` (`\n`) | 1 B | ARM9, `ItemCaption`, `MenuCaption`, dialogue fallback (`0x02053F4C`) | Standard newline | ARM9 & tables |
| `0D` (`\r`) | 1 B | Dialogue (`0x02053EF8`) | Skips 2 bytes (`\r\n`) and advances line | 0 in scripts |

## Runtime Buffer & Length Limits (Critical for Phases 4–7)
- **Verified (ARM9 disassembly):**
  - `CScriptMsg` / `CScriptMsgEx` (`0x03`, `0xCF`): `text_len` and `name_len` are `uint8` → **hard max 255 bytes** (longest JP message is 114 bytes).
  - `CScriptChoice` (`0x3A`): `choice_len` is `uint8` → **hard max 255 bytes**.
  - `CScriptMsg::Exec` (`0x0205FA4C` + `0x020545B8`): expands `1B 1E` variables into a **`0x230` (560-byte) stack buffer**.
  - Dialogue typewriter line buffer (`0x02053FA0`, `0x02054260`): per-line stride is **`0x38` (56 bytes)** (max 55 bytes + NUL per visual line — comfortably fits a 256 px NDS screen in proportional English).
  - ARM9 `.rodata` strings (`0x0215F078..0x0217AB9C`): in-place slots are short (e.g. `はい` = 5 B incl. NUL); longer English replacements will be placed in the Phase 5 resident autoload block (`0x0220E2A0+`) with ARM literal pools repointed. Format strings (`第%s話`, `%s%s日目`, `%s＋ と`, `%s と`, `%s に`) must preserve `%s` conversion specifiers and argument counts.

## Phase 4 Extraction (verified by `python -X utf8 -m pytest -q tests/test_extract.py`)
- **Tables:** `tbl/jp.tbl` (canonical CP932 + game control codes) and `tbl/en.tbl` (ASCII + same control codes), generated by `tools/extract.py dump`. Control tokens: `{br}` (`1B 01`), `{c_def}`/`{c_p6}`/`{c_p3}`/`{c_p1}` (`1B 02/03/04/05`), `{spd:xx}` (`1B 14 1B xx`), `{icon0/1/2}` (`1B 15/16/17`), `{var:xxxx}` (`1B 1E 1B r1 r2`), `{xoff:xx}` (`1B 1F 1B n`), `{nl}` (`0A`), `{cr}` (`0D`), `{end}` (`00`).
- **Text format:** `script/` JSON, `indent=1`, `ensure_ascii=False`. One JSON file per NitroFS source file:
  - `script/script/<path>.json` — 3,104 script files, 69,218 entries (`msg` 62,956; `custom_name` 2,239; `choice` 3,253; `novel` 588; `msg_ex` 182), fields include `id`, `offset`, `length`, `kind`, `jp`, `en`, `max`, `box`, `speaker`, `status`, `notes`.
  - `script/tables/<stem>.json` — 40 table files, 2,104 strings: MenuCaption 12, ItemCaption 27, BGList 93, CharaList 1,367, SetExtraData 18, SetGalleryData 130, CharaName 103, FreeBattleMember 18, SweetSelect 30, DicData 60, WordData display 246. The 722 WordData ASR katakana readings are skipped and kept Japanese (voice recognizer input).
  - `script/arm9/rodata.json` — 99 referenced player-facing `.rodata` strings (incl. format strings), with literal-pool `refs` recorded for Phase 5 relocation.
- **Coverage / roundtrip (`tests/test_extract.py`):** every extracted string satisfies `encode(decode(original_bytes)) == original_bytes`; all 3,104 scripts parse to exact EOF with zero kana runs outside extracted text spans; all 40 tables parse to exact EOF; all 1714 non-script `.dat`/`.txt` NitroFS files scanned for Japanese, with only the extracted tables plus documented unused `_Data/ASRData/` files and `_Data/font/readme_font.txt` hitting; ARM9 `.rodata` coverage verified against all literal-referenced strings (only the ASR romaji table at `0x0216A568..0x0216A9A0` and one halfwidth kana at `0x02165194` are data).
- **SetGalleryData note:** verified 17-byte metadata per entry (then `u8 len + SJIS`), matching the phase-1 format note. **Phase 5 verification (`CProcGallery` `0x020BA500..0x020BD200`):** `0x020BB090` loads the string into a `0x28`-byte (`40 B`) field at `[entry + 0x18]`, and zero code in `CProcGallery` ever reads or renders `[entry + 0x18]` — these 130 strings are internal developer CG comments and are excluded from visual box groups in `docs/boxes.tsv`.
- **Backlog speaker name limit (Phase 5 verified at `0x02052604`):** `memset(entry + 0x0C, 0, 0x20)` — speaker names (`CharaName.dat` and `custom_name`) are capped at **31 bytes** (`+ NUL`) and **90 px** (dialogue nameplate pill width).
