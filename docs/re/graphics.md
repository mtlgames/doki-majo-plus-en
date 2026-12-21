# Graphics-Text Survey

Static + boot-tour survey of all `2,588` `.NCGR`/`.NCBR` graphics assets across NitroFS (`rom/Doki Majo Plus (Japan).nds`).

## 2D Graphics Format Notes (Verified)
- **Tiled BG (`NCGR` + `NSCR` + `NCLR`):** Standard Nitro `RGCN` (8×8 tiled 4bpp/8bpp) + `RCSN` tilemap + `RLCN` palette.
- **Linear 2D Texture (`NCBR` + `NCLR` + optional `.dat` UV rect table):** Standard Nitro `RGCN` with linear flag (`flags & 1 != 0`), row-major pixels. Paired `.dat` files hold UV/sprite rectangle tables.
- **1D OAM Sprite Sheet (`NCGR`/`NCBR` + `NCER` + `NANR` + `NCLR`):** Tiles arranged in 1D OAM sprite order; `.NCER` defines OAM cell layouts. Must be decoded/edited through `.NCER` cell reconstruction so words assemble properly.
- **Split NCGR (G28)** combines two 24,608-byte chunks into a 256×192 8bpp image. The first contains the RGCN header and the second ends with the CPOS trailer. Split at the original byte boundary after editing.
- **Per-decision D5 (`docs/decisions.md`):** Translate all UI/menus/banners/cards/tutorials; keep the main title logo (`どき魔女ぷらす`) in Japanese because no official English logo exists.

## Survey Table — Japanese Graphics Elements to Translate

Proof paths beginning with `wave6/` are relative to `work/qa/`. For the same captures on a new build, warp with `tools/debug/warp.lua` and use the following `emu.py` inputs. Start the first touch after 975 idle frames, hold each for 6 frames and release for 74. Capture frame 970 and every 80 frames thereafter.

- `free_sweet_sel` uses `t210,33 t235,58 t235,93 t206,122 t175,142 t143,121 t115,94 t115,58 t141,34 x`.
- `free_trial_sel` uses `t157,44 t186,44 t215,44 t111,112 t139,112 t168,112 t195,112 t226,112`.
- `book` uses 20 presses of Right. The final visible character is Masaru.
- `extra_mode` scrolls automatically. Capture frames 741, 996, 1251, 1506, 1761, 2016, 2271, 2526 and 2781.

| # | Screen / Subsystem | NitroFS Path(s) | Count | Format | Visible Japanese Text | Scope | State |
|---|---|---|---:|---|---|---|---|
| G1 | Title Menu Buttons | `_Data/MainTitle/OBJData/MainTitle01_01.NCBR` (+ `.NCLR`, `.dat`) | 1 | NCBR (linear) | `ニューゲーム`, `コンティニュー`, `エクストラ`, `ギャラリー`, `エクストラエピソード`, `フリースイーツ`, `サバイバル`, `フリー魔女チェック`, `オプション`, `どき魔女図鑑`, `スターラディッシュ` | **translate** | **verified** (static render + boot shot) |
| G2 | Chapter Title Cards (Ch. 1–9) | `_Data/ChapterTitle/ChapterTitleObject_01_00..08.NCBR` (+ `.NCER`, `.NCLR`) | 9 | NCBR + NCER (1D OAM) | Chapter 1–9 Japanese title cards (each chapter's animated title lettering) | **translate** | All nine in `wave10/chapter_proof.png` and `wave10/headings.png`. |
| G3 | Game Over Buttons | `_Data/GameOver/OBJ/Interface_05_01_m.NCBR` (+ `.NCLR`, `.dat`) | 1 | NCBR (linear) | `リトライ`, `タイトル` (`GAME OVER` already EN) | **translate** | **verified** (static render) |
| G4 | AdvMove Day/Time HUD | `_Data/AdvMove/DayInfo/Interface_00_04_m.NCBR` (+ `.NCLR`, `.dat`) | 1 | NCBR (linear) | `午前`, `午後`, `放課後`, `日目` (+ digits `0–9`) | **translate** | **verified** (all three time slots, `work/qa/wave2/day.png`) |
| G5 | AdvMove Menu & Status Bar | `_Data/AdvMove/MenuIcon/Interface_00_00_m.NCBR` (+ `.NCLR`, `.dat`) | 1 | NCBR (linear) | `メニュー`, `アイテム`, `データ`, `オプション`, `午前`, `午後`, `放課後`, `真夜中`. BACK already English. | **translate** | **verified** (all four clock labels, `work/qa/wave3/headers.png`) |
| G6 | AdvMove / Option / Menu Labels | `_Data/AdvMove/MenuIcon/Interface_00_02_m.NCGR` (+ `.NCER`, `.NANR`, `.NCLR`) | 1 | NCGR + NCER | Options tabs, values and settings, cells 0–27 and 31. BGM, SE and VOICE already English. | **translate** | **verified** (System and Sound in `work/qa/wave3/opts.png`) |
| G7 | AdvMove Data tabs | `_Data/AdvMove/MenuIcon/Interface_00_03_m.NCGR` (+ `.NCER`, `.NANR`, `.NCLR`) | 1 | NCGR + NCER | `逆パンダ` and `キモ` in cells 15–18 | **translate** | **verified** (both tabs, `adv_menu_data` with `--var KIMO=1`) |
| G8 | AdvMap Area Name Banners (Top Screen) | `_Data/AdvMove/MainBack/AreaBg00_00..05_00_s.NCGR`, `AreaBg01_00..01_00_s.NCGR` (+ `.NSCR`, `.NCLR`) | 8 (+1 dev placeholder `00_06_00_s`) | NCGR + NSCR | `住宅街`, `グラウンド`, `校門周辺`, `校舎`, `商店街`, `オフィス街`, `ロッジ周辺`, `ビーチ周辺` (`00_06_00_s` = `～拠点名表示～` placeholder) | **translate** | **verified** (eight cold boots in `work/qa/wave4/maps.png`, placeholder checked offline in `work/qa/wave4/compare.png`) |
| G9 | Save/Load Buttons | `_Data/BackUp/OBJData/Interface_06_01_m.NCBR` (+ `.NCLR`, `.dat`) | 1 | NCBR (linear) | `セーブ`, `ロード` (`EMPTY`, `PLAY TIME`, `SLOT 1..3`, `BACK` already EN) | **translate** | **verified** (static render) |
| G10 | Save/Load preview backgrounds (Top Screen) | `_Data/BackUp/BGData/Interface_06_00_00..13_s.NCGR` (+ `.NSCR`, shared `Interface_06_00_s.NCLR`) | 14 | NCGR + NSCR | Character art with the title logo. No chapter numbers in these files. | **keep Japanese logo (D5)** | All 14 maps use palette bank (file number + 1). See `work/qa/wave4/logos.png` and `work/qa/wave2/save/final.png`. |
| G11 | Search Mode Controls & Labels | `_Data/Search/Interface_02_00_s.NCGR`, `Interface_02_03_s.NCGR` (+ `.NCER`, shared `.NCLR`) | 2 | NCGR + NCER | Ten character names in cells 25–34 and Examine, Take, Log, Stroke in cells 0–3. | **translate** | **verified** in `work/qa/wave5/search.png` via `tools/debug/search.lua` |
| G12 | Talk Mode Panda/Data HUD | `_Data/Talk/Interface_00_00_00_m.NCBR` (+ `.NCLR`) | 1 | NCBR (linear) | `逆パンダ捕獲数`, `データ` | **translate** | Redrawn. No literal filename stem in ARM9 or NitroFS payloads. The 640 bytes at pixel row 147 were absent from all 62 original scene states, while G5 and Talk Interface_02_00_m pixels matched 8 and 18 states respectively. Runtime use unconfirmed. |
| G13 | Talk / Sweet Book Tabs & Battle Select | `_Data/Talk/Interface_11_01_s.NCGR`, `Interface_13_02_00_s.NCGR` (+ `.NCER`, `.NCLR`) | 2 | NCGR + NCER | Heartbeat Check, Dictionary, Word and Free Battle. The companion `13_02_01` bank holds effects. | **translate** | Free Battle verified via `free_battle_sel` in `work/qa/wave5/menus.png`. Talk 11_01 cells 0, 13, 14 checked offline in `work/qa/wave5/compare.png`. No literal filename stem in ARM9 or NitroFS payloads. |
| G14 | Sweet Select confirmation and reset | `_Data/Talk/SweetSelect/Interface_10_00_m.NCBR` | 1 | Linear 4bpp | はい, いいえ, ラブクリア. BACK is already English. | **translate** | Reset Love verified in `wave6/reset.png`. The live modal appears to draw its own Yes/No text. |
| G15 | Sweet room cards | `_Data/Talk/SweetSelect/Interface_10_00..09_s.NCGR` | 10 | NCGR + NSCR | Owner and room or house name | **translate** | All ten verified in `wave6/roomproof.png`. |
| G16 | Free Sweet statistics | `_Data/FreeSweetSelect/Interface_17_00_s.NCGR` | 1 | NCGR + NCER | 訪問回数, ラブ指数, 回 | **translate** | `wave6/reset.png`. Cell 2 is the heart. Cell 13 is the trailing unit, redundant after Visits. |
| G17 | Sweet Mode ECG & Dictionary UI | `_Data/Sweet/ECGImg/Interface_11_01_01_s.NCGR`, `_Data/Sweet/DicImg/Interface_11_02_01_s.NCGR` (+ `.NCER`, `.NCLR`) | 2 | NCGR + NCER | ECG uses kana glyphs. Dictionary selectors in cells 12 and 13 reverse the G13 order. | **translate** | Dictionary via G13 in `wave5/menus.png`. English ECG on the normal build in `wave37/thoughts.png` (sweet_maho frames 740–1020, crop 0,35,256,63 at 2×). |
| G18 | Trial item header | `_Data/Trial/TrialItem/Interface_01_00_m.NCBR` | 1 | Linear 8bpp | アイテム | **translate** | Items in `wave6/items.png` offline. The trial_item warp displays five BACK icons on both ROMs (`wave6/trialcompare.png`), without the header. |
| G19 | Free Trial selection | `_Data/FreeTrial/OBJData/Interface_14_03_s.NCGR` with `14_01_s.NCLR` | 1 | NCGR + NCER | Nine character names. Score labels in `14_01_s.NCGR` were English. | **translate** | All nine verified in `wave6/trialproof.png`. |
| G20 | Extra Episode header and portrait captions | `_Data/ExtraMode/OBJData/Interface_09_02_00..09_s.NCGR` | 10 | NCGR + NCER | エクストラエピソード and nine character names | **translate** | `wave6/portraitfull.png`, `wave6/portraits.png`. |
| G21 | Encyclopedia controls | `_Data/Book/Sub/Interface_16_00_s.NCGR`, `Interface_16_01_s.NCGR` | 2 | NCGR + NSCR/NCER | やさしくタッチしてね, どき魔女図鑑, exit prompt and buttons | **translate** | `wave6/bookmain.png`. Secondary touch and exit cells offline in `wave6/exit.png`. |
| G22 | Encyclopedia nameplates | `_Data/Book/Main/Interface_16_01_00..21_m.NCBR` | 22 | Linear NCBR + NCER | Name above each portrait | **translate** | First 21 in `wave6/names.png`. Right wraps to Akuji after Masaru. Kuro offline in `wave6/kuro.png`. |
| G23 | Encyclopedia profiles | `_Data/Book/Main/Interface_16_02_00..21_m.NCBR` | 22 | Linear NCBR + NCER | Birthday, measurements, club or job, preferences. Kuro has only a heading. | **translate** | First 21 in `wave6/profenglish.png` and Kuro offline in `wave6/kuro.png`. |
| G24 | Survival Mode Start & Title List Header | `_Data/SurvivalRank/Main/Interface_07_03_00_m.NCBR`, `Sub/Interface_07_00_01_s.NCGR`, `Interface_07_01_00_s.NCGR`, `Interface_07_01_01_s.NCGR` | 4 | NCBR / NCGR | Survival, title list, KO count and 25 shared rank badges | **translate** | `wave8/proof.png` and `wave9/titles.png`. |
| G25 | Boss Battle VS Intro Banners | `_Data/Boss/BattleDirectMsg/BossVs_01_00..17_00..02_m.NCBR` (+ `.NCLR`, `.dat`) | 54 (18 bosses × 3) | NCBR (linear) | `VS 赤井まほ`, `VS 安倍マリア`, etc. (18 boss intro cards) | **translate** | Maho in `wave9/combat.png`, Yuma in `wave9/boss4/f000880.png`. Other cards offline. |
| G26 | Boss Battle Result & Rank Titles | `_Data/Boss/BossDirect/Interface_04_01_00..02_m.NCBR` (+ `.NCLR`, `.dat`) | 3 | NCBR (linear) | `人抜き` (`00_m`) and all 30+ rank titles (`01_m`, `02_m`: `ミクロ悪`..`ひめき親衛隊`) | **translate** | Offline in `wave10/g26.png`. |
| G27 | Boss Battle Pause Confirm & Partner Nameplates | `_Data/Boss/BossEffect/BossCommonEffect00_00.NCBR`, `BossCommonEffect00_01_00..08.NCBR` (+ `.NCLR`, `.dat`) | 10 | NCBR (linear) | `はい`, `いいえ`, `終了してもよろしいですか？` (`00_00`); 9 partner nameplates (`安倍マリア`, `望月ゆーま`, `聖夜ノエル`, etc.) | **translate** | `wave9/confirm.png` and `wave9/allnames.png`. |
| G28 | Boss Battle Top-Screen Skill Guides | `_Data/Boss/BossSubBg/Interface_04_03_00..08_s0.NCGR` + `_s1.NCGR` (+ `.NSCR`) | 18 (9 split pairs) | Split 8bpp NCGR + NSCR | Partner skill names & Japanese descriptions (`天使剣`, `マジックミサイル`, `マリアボム`, `サイコ リフレクター`, etc.) | **translate** | All nine in `wave9/allskills.png`. |
| G29 | Boss Battle Top-Screen Hint Banners | `_Data/Boss/SubHint/Interface_04_01_{00..08,10,11,16,17}_s.NCGR` and `Interface_04_02_{00,01,10}_s.NCGR` | 16 | NCGR + NSCR | Two hint strips per file | **translate** | 32 strips offline in `wave8/tips_en.png`, one in `wave9/combat.png`. |
| G30 | Boss Battle Partner Name Tabs | `_Data/Boss/SubTag/Interface_04_05_00..08_s.NCGR` (+ `.NSCR`) | 9 | NCGR + NSCR | `アクジ＆ルル`, `赤井まほ`, `安倍マリア`, `小田れんげ`, etc. | **translate** | All nine in `wave9/allskills.png`. |
| G31 | Tutorial Diagrams (Sweet & Boss Battle) | `_Data/Bg/Talk/Event/Sub/TalkBg_10_01..02_s.NCGR`, `TalkBg_10_07..10_s.NCGR` (+ `.NSCR`, `.NCLR`) | 6 | NCGR + NSCR | Sweet book/voice tutorial (`まほに言いたいこと`, `単語選択`, `辞書選択`, etc.) and Boss HUD tutorial (`キャラクター切り替え`, `ターゲットHPゲージ`, `スライド！`, `チャージ!!`, `ルルアターック！`) | **translate** | Offline in `wave10/g31.png`. |
| G32 | Academy location plate | `_Data/CharaBustUp/TalkChara_98_05.NCBR` | 1 | Linear NCBR + NCER | 星嶺鷹守学園 | **translate** | `wave6/academy.png`, frame 2000 of the boot route. |
| G33 | Scene Object Signs / Banners | `_Data/Scene/Object/ItemObj_01_05.NCBR`, `ItemObj_02_07.NCBR`, `ItemObj_02_11.NCBR` (+ `.NCLR`, `.dat`) | 3 | NCBR (linear) | パンダ部急募！, 星嶺パンダ学園 and 星嶺鷹守学園へようこそ！ | **translate** | Offline in `wave8/sign_en.png`. |
| G34 | Evidence / Item Close-up Cards (Selective) | `_Data/CharaBustUp/TalkChara_99_00..21.NCBR` (+ `.NCER`, `.NCLR`) | 22 (subset has readable text) | NCBR + NCER | Redrew Nuu cover and spine (07), Princess Sakura book (10), UMA headline (14) and Yuma’s name (15). Card 21 says PHOTO. Remaining fine print is indistinct. | **translate** | Offline survey in `wave10/items.png` and `wave10/cards.png`, redraws in `wave10/cards_en.png`. |
| G35 | Witch Check confirmation | `_Data/WitchCheck/Select/Interface_13_02_m.NCBR` | 1 | NCBR + NCER | はい / いいえ | **translate** | Yes in cells 8/9/15, No in 10/11/16. Palettes 1/2/8, with the white flash reusing the normal objects. See `p6fix/buttons_en.png`. |
| G36 | School gate and Paper Talismans | `_Data/Bg/Talk/Normal/Main/TalkBg_02_07_m0.NCBR`, `_Data/Scene/Object/EventObj_04_01a.NCBR`, `EventObj_04_02.NCBR` | 3 | Linear NCBR | 星嶺鷹守学園, 開運招福 and other inscriptions | **translate** | Seirei Takamori Academy and both charm palettes in `p6fix/art_en.png`. The Event background with the same stem is a different scene. The yellow strip has symbols, the rear tags have obscured fragments. |
| G37 | Nurse's Office placeholder | `_Data/Bg/Field/Field01.NCGR` | 1 | NCGR + NSCR | 保健室 | **translate** | Redrawn even if unused. Field00 is E7 below. |

## Phase 6 graphics checks, waves 8–10

Proof paths above are relative to `work/qa/`. Capture chapter headings at frame 1120 after the feathers clear. G2 NCER pairs 0/1 and 2/3 reuse tiles during animation. G17's shared cell bank switches with all 4,702 phrases. For a preview, build with `--marker --out build/dokimajo_marker.nds` and a `--qa` override for `s:Sweet/Chara00/00_000:00EF`, then warp to `sweet_maho` (frames 740–1020).

G25 stores two sides and a matching flash mask. Test `boss_vs` at frame 880, optionally with `--var BOSS_ID=4`. Forcing 11 through story procedure 7 stalls on both the retail and translated ROMs (`wave9/retail11/final.png` and `wave9/boss_vs/final.png`). Verify that card via its own encounter. G24 and G26 reuse 25 titles, with eight more on the second results sheet.

For `free_battle`, set `--var "EXTRA_ROUTE='460 -;8 l;60 -;8 start;100 -'"` and capture frame 1260 for the quit prompt. For partners, replace the Start step and its wait with eight repetitions of `8 right;65 -`. Capture 1100 through 1684 in steps of 73. G28 uses two 24,608-byte chunks per guide with the boundary inside a tile. Rejoin before decoding. The shared `Interface_04_00_s.NCLR` extended palette uses banks 0, 1 and 2 for tabs, hints and guides respectively.

## Confirmed Already English or Keep-Japanese Elements

| # | Category | NitroFS Path(s) | Count | Status | Notes |
|---|---|---|---:|---|---|
| E1 | Credits (Staff Roll) | `_Data/StaffRoll/StaffImage_00_00..16.NCBR`, `StaffImage_01_00..09.NCBR` | 27 | **already English** | All 27 screens checked, including PRODUCER and VOICE CAST. |
| E2 | Star Radish Minigame | `_Data/Shooting/Main/BG/Interface_15_00_00_m.NCGR`, `Main/Interface_15_03_m.NCBR`, `_Data/Shooting/Sub/Interface_15_02_s.NCGR` | 3 | **already English** | STAR RADISH, PAUSE, GAME OVER, STAGE 1..3, WARNING, ALERT, RANKING. Ten sub-screen cells show frames, arrows and BACK in `p6fix/shooting.png`. |
| E3 | Boss Super-Move Cut-Ins | `_Data/Boss/BossExtra/BossExtra_00_02_00..08_m.NCBR` | 9 | **already English** | AWAKE MAGIC OF MARIA, YUMA, NOEL, etc. |
| E4 | Boss Perfect / Revived & Trial Ratings | `_Data/Boss/BossDirect/Interface_04_00_m.NCBR`, `_Data/Trial/TrialEffect/TrialInterFace_00.NCBR` | 2 | **already English** | PERFECT!!, BARELY REVIVED!!, GOOD, EXCELLENT, HEAVENLY. |
| L1 | Main Title Logo (`どき魔女ぷらす`) | `_Data/MainTitle/OBJData/MainTitle01_00.NCBR`, `_Data/Bg/Option/OptionBG_sub.NCGR`, `_Data/Bg/Talk/Normal/Sub/TalkBg_00_00_s.NCGR` | 3 | **keep Japanese logo (D5)** | No official English logo exists. |
| E5 | Company Logos | `_Data/Logo/SnkLogoBg.NCGR`, `criware256x192sw.NCGR` | 2 | **already English** | SNK Playmore and CRIWARE. |
| E6 | Gallery book | `_Data/Gallery/OBJData/Interface_12_02_s.NCGR` | 1 | **no text** | One reconstructed cell with an angel and book in `p6fix/Interface_12_02_s_0.png`. |
| E7 | Classroom placeholder | `_Data/Bg/Field/Field00.NCGR` | 1 | **already English** | 3-A in `p6fix/Field00.NCGR.png`. |

## Remaining Survey Notes for Phase 5/8
- `_Data/Bg/Talk/Event/Main/` (247 CGs) and `_Data/Bg/Talk/Normal/Main/` (77 backgrounds) were sampled rather than all 324 read by eye; run `ocr_jp.py` (with `rapidocr_onnxruntime` if installed) or inspect any CG/BG encountered during the Phase 5/8 marker & full scene tours and add any missed banner/sign here.
