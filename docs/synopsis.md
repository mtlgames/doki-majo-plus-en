# Synopsis - Doki Majo Plus

Story map for translators and the story-pass reviewer. File order inside a chapter is Logue, SceneData,
CharaData (see the `scripts:` lines); the exact interleaving of scene and character files in play order is
not yet verified - judge continuity as read, and flag apparent breaks rather than smoothing them over.
Plot detail below is structural (from the script tree, name/table data and the prologue); fill in chapter
beats from the extracted script as batches land, and never invent a reveal.

## Premise (from the prologue script)
Akuji Nishimura (西村アクジ), a blunt high-school boy, is picked by the angel Lulu (天使ルル, addressed
ルル様) to help find a witch hiding among the girls of his school (星嶺蘭守学園). The prologue ends with a
contract ritual binding him to the hunt; Lulu calls him her シモベ (servant). Life chapters alternate with
Witch Checks (魔女チェック, evidence trials), Sweet conversations (the スイーツコミュニケーション mode:
talk to a heroine by picking dictionary words), and boss battles against witch manifestations. Nine
chapters (chapter title cards 1-9), with extra episodes in Extra Mode.

## Who is who
- 西村アクジ Akuji Nishimura - protagonist, first-person オレ in narration; rough, exasperated teen voice.
- 天使ルル Angel Lulu (ルル様) - the angel who contracts Akuji; prim, formal, drawling ですよー endings.
- 赤井まほ Maho Akai, 安倍マリア Maria Abe, 小田れんげ Renge Oda, 御堂あやめ Ayame Mido,
  綿引メリー Merry Watabiki, 聖夜イブ Eve Seiya (the girls' teacher, イブ先生),
  聖夜ノエル Noel Seiya, 夏南きあら Kiara Kanan - the heroine/witch-candidate cast
  (Book/CharaList order 2-10). Sweet Chara00-09 map to this order plus the Librarian.
- 望月ゆーま Yuma Mochizuki - MALE (ボク/オレ speech, 狼男 "werewolf" nickname), in the same
  CharaList order (6) between Ayame and Merry; Sweet Chara04 is his. Never she/her (reviewer-verified
  from script evidence); Akuji's panic gag about liking him grounds オレはノーマルだ！ -> "I'm straight!".
- 司書 the Librarian - title character of the Sweet dictionary/book scenes (司書さん).
- 黒アクジ / 白アクジ / 小アクジ Black/White/Little Akuji, 悪魔クロ Demon Kuro, 神洲セイジ Seiji,
  マシーナ Mashina, お面 Mask - story cast whose roles/sex must be read from their script files before
  voicing them (speaker labels, not portrait slots, are the authority).
- Fairy-tale interludes (桃太郎 Momotaro, サクラ姫 Princess Sakura, 金太郎 Kintaro, 赤鬼 Red Ogre and
  the peach retainers) are in-story tales/plays, not the school cast.

## Modes and systems (table/ARM9 text; translate with wave 0)
Save/Load, Options, Encyclopedia (どき魔女図鑑), Gallery, Free Sweet, Extra Episode, Survival (rank
titles 人抜き…), Free Battle, Trial/Witch Check, Star Radish (already English in-game). Collectibles:
逆パンダ Reverse Panda and キモ Kimo counts. ねおぽけ NeoPoke is the game-shop mascot parody.

## Front matter, tables and systems
scripts: arm9/*.json tables/*.json script/Sweet/**/*.json ecg/Sweet/**/*.json script/Trial/*.json script/ScriptCommonData/**/*.json

## Prologue (Chapter 00)
scripts: script/Logue/Chapter00/*.json script/ScriptSceneData/Chapter00/**/*.json script/ScriptCharaData/Chapter00/**/*.json
Opening (skippable), Lulu's witch hunt and the contract ritual; epilogue file 10_0_000 is the chapter outro.
<chapter beats: fill from script as batches land>

## Chapter 1
scripts: script/Logue/Chapter01/*.json script/ScriptSceneData/Chapter01/**/*.json script/ScriptCharaData/Chapter01/**/*.json
<fill from script>

## Chapter 2
scripts: script/Logue/Chapter02/*.json script/ScriptSceneData/Chapter02/**/*.json script/ScriptCharaData/Chapter02/**/*.json
<fill from script>

## Chapter 3
scripts: script/Logue/Chapter03/*.json script/ScriptSceneData/Chapter03/**/*.json script/ScriptCharaData/Chapter03/**/*.json
<fill from script>

## Chapter 4
scripts: script/Logue/Chapter04/*.json script/ScriptSceneData/Chapter04/**/*.json script/ScriptCharaData/Chapter04/**/*.json
<fill from script>

## Chapter 5
scripts: script/Logue/Chapter05/*.json script/ScriptSceneData/Chapter05/**/*.json script/ScriptCharaData/Chapter05/**/*.json
<fill from script>

## Chapter 6
scripts: script/Logue/Chapter06/*.json script/ScriptSceneData/Chapter06/**/*.json script/ScriptCharaData/Chapter06/**/*.json
<fill from script>

## Chapter 7
scripts: script/Logue/Chapter07/*.json script/ScriptSceneData/Chapter07/**/*.json script/ScriptCharaData/Chapter07/**/*.json
<fill from script>

## Chapter 8
scripts: script/Logue/Chapter08/*.json script/ScriptSceneData/Chapter08/**/*.json script/ScriptCharaData/Chapter08/**/*.json
<fill from script>

## Chapter 9
scripts: script/Logue/Chapter09/*.json script/ScriptSceneData/Chapter09/**/*.json script/ScriptCharaData/Chapter09/**/*.json
Finale scripts live under ScriptCharaData/Chapter09 (no Logue/SceneData Chapter09 dirs exist);
ScriptSceneData/Chapter08 is placed with Chapter 8 above - verify against the warp scene list
(tools/debug/scenes.tsv) and move the glob if the story pass shows it belongs here.
<fill from script>
