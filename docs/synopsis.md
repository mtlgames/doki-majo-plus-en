# Synopsis - Doki Majo Plus

Story map for translators and the story-pass reviewer. Chapter files follow the opening, search scenes,
character encounters and epilogue. The exact interleaving of scene and character files in play order is
not yet verified - judge continuity as read, and flag apparent breaks rather than smoothing them over.
Plot detail below is structural (from the script tree, name/table data and the prologue); fill in chapter
beats from the extracted script as batches land, and never invent a reveal.

### Premise (from the prologue script)
Akuji Nishimura (西村アクジ), a blunt high-school boy, is picked by the angel Lulu (天使ルル, addressed
ルル様) to help find a witch hiding among the girls of his school (星嶺蘭守学園). The prologue ends with a
contract ritual binding him to the hunt; Lulu calls him her シモベ (servant). Life chapters alternate with
Witch Checks (魔女チェック, evidence trials), Sweet conversations (the スイーツコミュニケーション mode:
talk to a heroine by picking dictionary words), and boss battles against witch manifestations. Nine
chapters (chapter title cards 1-9), with extra episodes in Extra Mode.

### Who is who
- 西村アクジ Akuji Nishimura - protagonist, first-person オレ in narration; rough, exasperated teen voice.
- 天使ルル Angel Lulu (ルル様) - the angel who contracts Akuji. She draws out formal ですよー endings.
- 赤井まほ Maho Akai, 安倍マリア Maria Abe, 小田れんげ Renge Oda, 御堂あやめ Ayame Mido,
  綿引メリー Merry Watabiki, 聖夜イブ Eve Seiya (the school doctor, イブ先生),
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

### Modes and systems
Save/Load, Options, Encyclopedia (どき魔女図鑑), Gallery, Free Sweet, Extra Episode, Survival (rank
titles 人抜き…), Free Battle, Trial/Witch Check, Star Radish (already English in-game). Collectibles:
逆パンダ Reverse Panda and キモ Kimo counts. ねおぽけ NeoPoke is the game-shop mascot parody.

### Reading the chapters
The file path identifies the scene. Search targets, repeated examinations and alternate choices are
branches, so adjacent scenes can restart a conversation. Each Sweet partner has a separate set of
word choices and reactions. The ECG lines after each partner's dialogue are Akuji's scrolling thoughts.
Match them to the dialogue by file and offset. Trial packs are separate encounters.

## Front matter and tables
scripts: arm9/*.json tables/*.json
SetGalleryData contains 130 unused developer comments. They remain in Japanese for reference.

## Battle practice and trials
scripts: script/ScriptCommonData/**/*.json script/Trial/*.json

## Sweet 00
scripts: script/Sweet/Chara00/**/*.json ecg/Sweet/Chara00/**/*.json

## Sweet 01
scripts: script/Sweet/Chara01/**/*.json ecg/Sweet/Chara01/**/*.json

## Sweet 02
scripts: script/Sweet/Chara02/**/*.json ecg/Sweet/Chara02/**/*.json

## Sweet 03
scripts: script/Sweet/Chara03/**/*.json ecg/Sweet/Chara03/**/*.json

## Sweet 04
scripts: script/Sweet/Chara04/**/*.json ecg/Sweet/Chara04/**/*.json

## Sweet 05
scripts: script/Sweet/Chara05/**/*.json ecg/Sweet/Chara05/**/*.json

## Sweet 06
scripts: script/Sweet/Chara06/**/*.json ecg/Sweet/Chara06/**/*.json

## Sweet 07
scripts: script/Sweet/Chara07/**/*.json ecg/Sweet/Chara07/**/*.json

## Sweet 08
scripts: script/Sweet/Chara08/**/*.json ecg/Sweet/Chara08/**/*.json

## Sweet 09
scripts: script/Sweet/Chara09/**/*.json ecg/Sweet/Chara09/**/*.json

## Prologue (Chapter 00)
scripts: script/Logue/Chapter00/00_*.json script/ScriptSceneData/Chapter00/**/*.json script/ScriptCharaData/Chapter00/**/*.json script/Logue/Chapter00/10_*.json
Lulu recruits Akuji for the witch hunt in the skippable opening. Akuji learns to investigate
the school and question suspects. The search leads to Maho Akai, who loves cheering people on.
Lulu's testimony helps Akuji confront her. After Witch Judgment, Maho registers her magic
and Lulu explains that Maho can still lead her usual life. Akuji worries about leaving her
alone and offers her a place to stay. Lulu teases him about his motives.

## Chapter 1
scripts: script/Logue/Chapter01/00_*.json script/ScriptSceneData/Chapter01/**/*.json script/ScriptCharaData/Chapter01/**/*.json script/Logue/Chapter01/10_*.json
Maria wants to be recognized as a Witch. The supposed mark turns out to be a scar from
playing Witch as a child. Keep her enthusiasm for occult research and her embarrassment
about admitting she wants to help. Lulu's count in the next chapter depends on this outcome.

## Chapter 2
scripts: script/Logue/Chapter02/00_*.json script/ScriptSceneData/Chapter02/**/*.json script/ScriptCharaData/Chapter02/**/*.json script/Logue/Chapter02/10_*.json
Renge sees the world through games and gaming manga. Training with Akuji matters to her.
After the contract, Lulu starts to count three Witches, then corrects herself to two.

## Chapter 3
scripts: script/Logue/Chapter03/00_*.json script/ScriptSceneData/Chapter03/**/*.json script/ScriptCharaData/Chapter03/**/*.json script/Logue/Chapter03/10_*.json
Ayame has been passing her power off as a shrine maiden's spiritual power. She questions
the purpose of the hunt. Lulu explains that Angel World only ordered identification and
registration. Ayame is far less forgiving of Akuji's teasing.

## Chapter 4
scripts: script/Logue/Chapter04/00_*.json script/ScriptSceneData/Chapter04/**/*.json script/ScriptCharaData/Chapter04/**/*.json script/Logue/Chapter04/10_*.json
The student handbook in the investigation belongs to Yuma. Preserve the UMA/Yuma
misunderstanding and Akuji's flustered reactions. Akuji apologizes for forcing the
check on Yuma, who joins the group after the contract.

## Chapter 5
scripts: script/Logue/Chapter05/00_*.json script/ScriptSceneData/Chapter05/**/*.json script/ScriptCharaData/Chapter05/**/*.json script/Logue/Chapter05/10_*.json
The investigation of Eve-sensei reveals an Archangel. Eve wanted to test whether
Akuji could face a power like hers. Preserve the contrast between her teasing manner
as the school doctor and her authority over Lulu.

## Chapter 6
scripts: script/Logue/Chapter06/00_*.json script/ScriptSceneData/Chapter06/**/*.json script/ScriptCharaData/Chapter06/**/*.json script/Logue/Chapter06/10_*.json
Merry switches without warning from a syrupy drawl to furious threats. The costume is a
recurring target of the group's jokes. By the epilogue her Witch registration is complete.

## Chapter 7
scripts: script/Logue/Chapter07/00_*.json script/ScriptSceneData/Chapter07/**/*.json script/ScriptCharaData/Chapter07/**/*.json script/Logue/Chapter07/10_*.json
The search for Maho takes the party into a labyrinth. A wall develops resistance to
whoever attacked it, forcing the others to take turns. In Angel World, Noel announces her
plan to remake its rules. Eve confronts her as her older sister. After the battle, Akuji
draws courage from everyone's memories of Librarian-san and calls for Witch Judgment.

## Chapter 8
scripts: script/Logue/Chapter08/00_*.json script/ScriptSceneData/Chapter08/**/*.json script/ScriptCharaData/Chapter08/**/*.json script/Logue/Chapter08/10_*.json
On the island, Noel follows a trail matching the traces of Magic left in her body.
Kiara's determination to take Maho away goes against the Demon King's orders. Maho's
power over time and her longing for her mother come together in the finale. When the
group cheers her on, echo the promise Akuji made in the prologue.

## Chapter 9
scripts: script/Logue/Chapter09/*.json script/ScriptSceneData/Chapter09/**/*.json script/ScriptCharaData/Chapter09/**/*.json
These are separate Extra Episodes and a manual. The beach finale and alternate endings
are in Chapter08, including its 99 directory. The fourth metadata byte in SetExtraData
selects a Chapter09 directory (hex 0D means directory 13). No Logue or SceneData files
exist for Chapter09. The stories need not follow one another chronologically.

The giant tuna can party is in 00. Lulu's alternative match-seller stories in 02 share
an opening and diverge according to the chosen character. Princess Sakura and the peaches
in 03 form a story within a story. Chiyo's answers in 04 depend on deliberate mishearings.
Directories 05 and 07 contain the panda game and the school mysteries. In 08 the cast take
on different little-sister roles. Directory 14 has alternate responses and 50 contains
page controls for the manual.
