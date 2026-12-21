# Glossary - Doki Majo Plus

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Yuki-chan). Name order: Western (given name first).
- Romanisation source: official English names, else an earlier fan patch, else Hepburn without macrons.
  (2026-12-21: no official English release/names found to follow, so Hepburn is in use; if an official
  spelling surfaces, update the row here and re-check.)
- Credits: English.
- Register / flavour: contemporary plain English, voices per docs/style-reference.md (provisional until the
  pilot is approved in-game). Sound effects: *Slam!* style, asterisks kept.
- Abbreviations: full names and terms everywhere, prefer engine changes over shortening.

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> '...', ・・・ -> ..., ！？ -> !?, ー drawl -> stretched word or ...
- Fullwidth ASCII, digits and punctuation in JP become halfwidth in EN (０ -> 0, ＢＧＭ -> BGM, ％ -> %).
- Line breaks: {br} in dialogue/novel/choices; {nl} only in item_caption and ARM9 dialog bars. {icon0}/
  {icon1}/{icon2}, {xoff:XX} and {var:XXXX} are copied exactly and in order; {c_*} colour codes and
  {spd:XX} speed codes may be placed freely or dropped (tools/batches.py enforces this).
- Honorifics after a name are hyphenated: -san, -chan, -kun, -sama, -sensei (Maho-sama, Eve-sensei).
- Book pose/voice label conventions (labels only; in dialogue translate naturally): 微笑 Small Smile,
  悲しい Sad, 超悲しい Very Sad, 不安 Worried, 不満 Displeased, ちょっと不満 Slightly Displeased,
  恥ずかしい Embarrassed, 呆れ/呆れる Exasperated, 超呆れ Very Exasperated, 疑問 Puzzled,
  まかせろ Trust Me, 普通その２ Normal 2, ﾊﾟｰｶｰ Hoodie, ｺﾞｽﾛﾘ Gothic (Lolita dropped only where the
  120px box forces it, flagged LONG), ｽｸｰﾙ水着 School Swimsuit, 子供姿 Child Form, 天使姿 Angel Form,
  狼 Wolf, ﾏﾝﾄ Cape, 巫女御祓い棒 Miko Rod, 巫女ほうき Miko Broom, ジト目 Half-Lidded Eyes,
  タイトルコール Title Call.
- <voice notes per character, or point to docs/style-reference.md>

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 西村アクジ | Akuji Nishimura | | protagonist | Akujii |
| アクジ | Akuji | | protagonist, short form | |
| 黒アクジ | Black Akuji | | | |
| 白アクジ | White Akuji | | | |
| 小アクジ | Little Akuji | | | |
| 天使ルル | Angel Lulu | | nameplate form | |
| ルル | Lulu | | | |
| 赤井まほ | Maho Akai | | | |
| まほ | Maho | | | |
| 安倍マリア | Maria Abe | | | |
| マリア | Maria | | | |
| 小田れんげ | Renge Oda | | | |
| れんげ | Renge | | | |
| 御堂あやめ | Ayame Mido | | | |
| あやめ | Ayame | | | |
| 望月ゆーま | Yuma Mochizuki | | male (ボク/オレ speech; reviewer-verified) - never she/her | Yuuma |
| ゆーま | Yuma | | | Yuuma |
| 綿引メリー | Merry Watabiki | | | Mary |
| メリー | Merry | | | Mary |
| 聖夜イブ | Eve Seiya | | teacher heroine | |
| イブ | Eve | | | |
| 聖夜ノエル | Noel Seiya | | | |
| ノエル | Noel | | | |
| 夏南きあら | Kiara Kanan | | surname reading かなん confirmed by furigana in script (Chapter01 0D3F) | Kanami |
| きあら | Kiara | | | |
| 司書 | Librarian | | title, not a personal name | |
| 代千ちよ | Chiyo Daichisen | | surname reading provisional | |
| 紫仔ゆかり | Yukari Shishi | | surname reading provisional | |
| 狩枝えりか | Erika Karieda | | surname reading provisional | |
| 浪丘オミナ | Omina Namigaoka | | surname reading provisional | |
| 長南みなみ | Minami Chonan | | surname reading provisional | |
| 椎野しの | Shino Shiino | | | |
| 丹下ゲン太 | Genta Tange | | | |
| 柾楽マサル | Masaru Masara | | surname reading provisional | |
| 木崎さき | Saki Kizaki | | surname reading provisional | |
| 穂真あかり | Akari Honma | | surname reading provisional | |
| 瑞井いずみ | Izumi Mizui | | surname reading provisional | |
| 比路ソフィ | Sophie Hiro | | surname reading provisional | |
| 友里かもめ | Kamome Yuri | | surname reading provisional | |
| 双葉なみ | Nami Futaba | | twin | |
| 双葉なぎ | Nagi Futaba | | twin | |
| なみ＆なぎ | Nami & Nagi | | twin pair nameplate | |
| 渚烈火 | Rekka Nagisa | | surname reading provisional | |
| 理澄ねおん | Neon Risu | | surname reading provisional | |
| 桜ひめき | Himeki Sakura | | kana ひめき read literally (reviewer correction) | Himaki |
| 聖花ころん | Koron Seika | | surname reading provisional | |
| 羽織くれは | Kureha Haori | | surname reading provisional | |
| 山田喜一郎 | Kiichiro Yamada | | | |
| 武藤トム | Tom Muto | | | |
| 神洲セイジ | Seiji Shinshu | | surname reading provisional | |
| セイジ | Seiji | | short form | |
| 悪魔クロ | Demon Kuro | | nameplate form | |
| クロ | Kuro | | short form | |
| 天使サノメ | Angel Sanome | | nameplate form | |
| 三鬼松まきみ | Makimi Mikimatsu | | surname reading provisional | |
| 日麻里まり | Mari Himari | | surname reading provisional | |
| 矢雅ミケ | Mike Yaga | | surname reading provisional | |
| 購買部員 | Shop Clerk | | school shop staff title | |
| 店員 | Clerk | | generic shop staff | |
| 担任の先生 | Homeroom Teacher / Class Teacher | | title; 90px speaker_name box cannot hold "Homeroom Teacher" (93px), Class Teacher used there | |
| みず先生 | Mizu-sensei | | | |
| イブ先生 | Eve-sensei | | address form | |
| パティシエル | Patissier | | title | |
| マッホマン | Maho-Man | | pun on Maho + macho, provisional | |
| ねおぽけくん | NeoPoke-kun | | mascot pun (Neo Geo Pocket), provisional | |
| ねおぽけ | Neopoke | | mascot short form | |
| うさ丸 | Usamaru | | | |
| マスター | Master | | cafe/bar master | |
| マーロー | Marlow | | | |
| ライ太 | Raita | | | |
| ペロケ | Peroke | | provisional | |
| ペン | Pen | | creature | |
| =ジョー | Joe | | Standalone name. Exclude phonetic spellings such as 立場ジョー and ジョーダン. | |
| ハヤブサ | Hayabusa | | | |
| ゲンブ | Genbu | | black tortoise creature | |
| 幻妖斎 | Genyosai | | provisional | |
| カバ彦 | Kabahiko | | pun name, provisional | |
| カバ太郎君 | Kabataro-kun | | pun name, provisional | |
| サンおばさん | Auntie San | | pun name, provisional | |
| キッチョム | Kitchomu | | creature, provisional | |
| オブギョウ | Obugyo | | provisional | |
| イッキュウ | Ikkyu | | | |
| サヨ | Sayo | | | |
| シゲル | Shigeru | | | |
| ソル | Sol | | | |
| うた | Uta | | | |
| たいようまん | Taiyo-Man | | sun hero pun | |
| よふけまん | Yofuke-Man | | late-night hero pun | |
| カタリベ | Storyteller | | | |
| オトノサマ | My Lord | | archaic lord address | |
| マシーナ | Mashina | | custom-nameplate character; role/sex per synopsis | |
| Ｍ仮面 | Masked M | | | |
| アクジ＆クロ | Akuji & Kuro | | paired nameplate | |
| アクジ＆まほ | Akuji & Maho | | paired nameplate | |
| アクジ＆ルル | Akuji & Lulu | | paired nameplate | |
| ｱｸｼﾞ＆ｾｲｼﾞ | Akuji & Seiji | | paired nameplate, halfwidth katakana in JP | |
| ルルＡ | Lulu A | | | |
| ルルＢ | Lulu B | | | |
| きあらの姉 | Kiara's Sister | | | |
| ノエルの心 | Noel's Heart | | inner-voice nameplate | |
| イブの心 | Eve's Heart | | inner-voice nameplate | |
| れんげの心 | Renge's Heart | | inner-voice nameplate | |
| あやめ巫女 | Miko Ayame | | role nameplate | |
| あやメイド | Maid Ayame | | role pun nameplate | |
| あやメイドさん | Maid Ayame-san | | address using the role pun | |
| あぶら | Abura | | addressed as Abura-san | |
| ？？？ | ??? | | unknown speaker | |
| =声 | Voice | | The = prefix matches a whole entry only. Translate 声をかける as talk to someone or say hi. | |
| 女の声 | Woman's Voice | | speaker label | |
| =みんな | Everyone | | speaker label | |
| 少女 | Girl | | | |
| 少年 | Boy | | | |
| ねこ | Cat | | | |
| こねこ | Kitten | | | |
| 子ネコ | Kitten | | | |
| 校内放送 | School Broadcast | | speaker label | School Announcement |
| 男子生徒 | Male Student | | | |
| 女子生徒 | Female Student | | | |
| 兵士１ | Soldier 1 | | | |
| 兵士２ | Soldier 2 | | | |
| おっちゃん | Old Man | | familiar address | |
| おばちゃん | Auntie | | familiar address | |
| おじいさん | Old Man | | fairy-tale grandfather | |
| おばあさん | Old Woman | | fairy-tale grandmother | |
| ナレーション | Narration | | speaker label | |
| ナレーター | Narrator | | speaker label | |
| 実況 | Play-by-Play | | commentary label | |
| 解説 | Commentary | | commentary label | |
| 効果音 | Sound Effect | | speaker label for SFX lines | |
| メッセージ | Message | | speaker label | |
| テレビ | TV | | | |
| ＴＶ | TV | | | |
| ハト | Pigeon | | fairy-tale retainer | |
| キジ | Pheasant | | fairy-tale retainer | |
| サル | Monkey | | fairy-tale retainer | |
| イヌ | Dog | | fairy-tale retainer | |
| カラス | Crow | | | |
| ナマケモノ | Sloth | | | |
| =花 | Flower | | speaker label | |
| =男 | Man | | speaker label | |
| 客 | Customer / visitor | | Customer for the speaker label, visitor when calling on someone | |
| 客さん | visitor / customer | | Common noun in お客さん, not a personal name | |
| 客様 | customer / guest | | Polite common noun in お客様 | |
| 従者 | Attendant | | speaker label | |
| 赤鬼 | Red Ogre | | fairy-tale character | |
| サクラ姫 | Princess Sakura | | fairy-tale character | |
| 桃太郎 | Momotaro | | fairy-tale character | |
| 桃ホワイト | Peach White | | fairy-tale character | |
| 桃ブラウン | Peach Brown | | fairy-tale character | |
| 桃パープル | Peach Purple | | fairy-tale character | |
| 桃グリーン | Peach Green | | fairy-tale character | |
| 桃オレンジ | Peach Orange | | fairy-tale character | |
| 桃イエロー | Peach Yellow | | fairy-tale character | |
| 桃ピンク | Peach Pink | | fairy-tale character | |
| 金太郎 | Kintaro | | fairy-tale character | |
| サマンサ | Samantha | | name (Sweet dictionary) | |
| アテナ | Athena | | goddess name | |
| ナビ天使 | Navigator Angel | | role nameplate | |
| 大天使 | Archangel | | 大天使様 -> Archangel-sama via honorific rule | |
| プルマージュ | Purumaju | | superior angel name (plumage pun) | |
| 真ルル | True Lulu | | true-form nameplate | |
| 狼男 | Werewolf | | Yuma nickname / generic | |
| 女王様 | My Queen | | address form | |
| きあらたん | Kiara-tan | | cutesy address form | |
| ルルたん | Lulu-tan | | cutesy address form | |
| 巫女さん | Miko-san / miko | | Miko-san in direct address, a miko when describing her occupation or outfit | |
| メイドさん | Maid-san / maid | | Maid-san in direct address, a maid when describing her occupation or outfit | |
| 本屋さん | Bookseller-san | | address form for the Librarian | |
| あやめいど | Ayame Maid | | role pun word (Sweet dictionary); distinct from あやメイド Maid Ayame | |
| ミルキー天使 | Milky Angel | | role name | |
| オヤジ天使 | Old-Man Angel | | role name | |
| 駄天使 | Useless Angel | | role name | |
| 委員長 | Class Rep | | school role | |
| ごっど姉貴 | Big Sis God | | | |
| れんげどん | Renge-don | | Renge's self-reference | |
| あーたん | A-tan | | cutesy address | |
| ルーたん | Lu-tan | | shortened Lulu-tan | |
| ねおぽけたん | NeoPoke-tan | | cutesy address | |
| 御堂さん | Mido-san | | address form | |
| 聖夜先生 | Seiya-sensei | | address form | |
| 店長 | Store Manager | | | |
| ローランド・ブッツネロ | Roland Buttsnero | | parody game-creator name | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 前廊下 | Corridor | | EN may add "front" etc.; must contain Corridor | |
| 廊下 | Corridor | | | |
| 教室 | Classroom | | | |
| 職員室 | Staff Room | | | |
| 図書室 | Library | | | |
| 理科室 | Science Room | | | |
| 音楽室 | Music Room | | | |
| 視聴覚室 | Audio-Visual Room / AV Room | | | |
| 保健室 | Nurse's Office | | | |
| 更衣室 | Changing Room | | | |
| 体育倉庫 | Gym Storage | | | |
| 体育館 | Gymnasium | | | |
| 屋上 | Rooftop | | | |
| 時計塔 | Clock Tower | | | |
| 食堂 | Cafeteria | | | |
| 校門 | School Gate | | | |
| 校舎 | School Building | | | |
| 昇降口 | Entrance Hall | | | |
| 中庭 | Courtyard | | | |
| 渡り廊下 | Connecting Corridor | | must contain Corridor | |
| グラウンド | Grounds | | school grounds | |
| 階段 | Stairs | | | |
| 噴水 | Fountain | | | |
| 通学路 | School Route | | | |
| 神社境内 | Shrine Grounds | | | |
| 神社 | Shrine | | | |
| 商店街 | Shopping Street | | | |
| 住宅街 | Residential Area | | map banner | |
| 路地裏 | Alley | | | |
| オフィス街 | Office District | | | |
| 喫茶店 | Cafe | | | |
| メイド喫茶 | Maid Cafe | | | |
| ゲームセンター | Arcade / Game Center | | | |
| 遊園地 | Amusement Park | | | |
| 動物園 | Zoo | | | |
| 公園 | Park | | amusement park also contains Park | |
| 水族館 | Aquarium | | | |
| ビーチ | Beach | | | |
| ロッジ | Lodge | | | |
| 洞窟 | Cave | | | |
| 祭壇 | Altar | | | |
| 灯台 | Lighthouse | | | |
| 展望台 | Observation Deck | | | |
| 天使界 | Angel World | | | |
| 学校 | School | | | |
| 購買部 | School Shop | | differs from 購買部員 Shop Clerk (person) | |
| 岩場 | Rocky Area | | | |
| 魔女界 | Witch World | | | |
| 星嶺鷹守学園 | Seirei Takamori Academy | | script spelling (furigana せいれいたかもり) | |
| 星嶺町 | Seirei Town | | | |
| 明々書房 | Meimei Publishing | | | |
| 魔界 | Demon World | | | |
| 智の迷宮 | Labyrinth of Wisdom | | | |
| 桜の園 | Garden of Cherry Blossoms | | | |
| 学園七不思議 | Seven Mysteries of the Academy | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 魔女 | Witch / Majo | | Majo when used as a proper name (Doki Majo) | |
| 魔法 | Magic | | | |
| 天使 | Angel | | | |
| 悪魔 | Demon | | | |
| 魔女チェック | Witch Check | | mode name | |
| フリースイーツ | Free Sweet | | mode name | |
| スターラディッシュ | Star Radish | | minigame name (already English in-game) | |
| サバイバル | Survival / war games | | Survival for the mode, war games for mock combat in Maria's New Year's story | |
| サバイバルカルタ | Survival Karuta | | | |
| 逆パンダ | Reverse Panda | | collectible creature | |
| エクストラエピソード | Extra Episode | | mode name | |
| ギャラリー | Gallery | | mode name | |
| どき魔女図鑑 | Doki Majo Encyclopedia | | Book mode name | |
| 図鑑 | Encyclopedia | | | |
| 共通辞書 | Common Dictionary | | Sweet dictionary category | |
| セーブ | Save | | | |
| ロード | Load | | | |
| キモ | Kimo | | collectible creature | Gizmo |
| キモ悪 | Slightly Creepy | | Lulu combines Slightly Bad and Creepy-Cute | |
| キモカワ | Creepy-Cute | | setup for Slightly Creepy | |
| ピーチボーイ | Peach Boy | | Momotaro parody | |
| バード・ＭＴ＝ライト | Bird M.T. Light | | | |
| キビ・ボール | Kibi Balls | | | |
| ピーチ戦士 | Peach Warriors | | | |
| 鬼が島 | Ogre Island | | | |
| モモハウス | Momo House | | | |
| かぐや姫 | Princess Kaguya | | | |
| はまぐり姫 | Princess Clam | | | |
| はまぐり姫父 | Clam's Father | | | |
| 桃彦 | Momohiko | | | |
| 帝都スポーツ | Teito Sports | | | |
| ＵＭＡ探索隊 | UMA Research Team | | | |
| 報　連相 | Spi Nach | | spinach pun | |
| ゆーまの生徒手帳 | Yuma's Student Handbook | | | |
| 使い古しの包帯 | Used Bandage | | | |
| フライングヒューマノイド | Flying Humanoid | | | |
| 天使ポイント | Angel Points | | | |
| ネオポケ | Neo Geo Pocket / NeoPoke | | console / mascot | |
| ネオジオポケット | Neo Geo Pocket | | | |
| メリィたん | Merry-tan | | | |
| れんげちん | Renge-chin | | | |
| セクハラ天使 | Miss Harassment Angel | | | |
| シモベ | Servant | | Lulu's word for Akuji/minions; keep consistent | Slave |
| ゲーオタ | Game Otaku | | Renge's word for a game nerd | |
| オニーサン | Big Brother | | colloquial 兄さん address | |
| センパイ | Senpai | | kept, like other honorifics | |
| ストーカーセンパイ | Stalker Senpai | | nickname | |
| メリィ | Merry | | spelling variant of メリー in dialogue | Mary |
| スイーツコミュニケーション | Sweet Communication | | system name, provisional | |
| オプション | Options / optional | | Options for settings, optional for accessories | |
| ネオジオ | Neo Geo | | trademark console name | |
| ナニコン | Nanicon | | parody console name, provisional | |
| 人気童 / ニンキドー | Ninkido | | Nanicon maker | |
| ウルトラポテト | Ultra Potato | | retro game shop | |
| ナンバーワン・ニンキコンピュータ | NAtion's Number One NInki CONsole | | capitalized syllables explain Nanicon | |
| ナニコンヒッキー | Nanicon Hickey | | parody manga | |
| ボロボロコミック | Tattered Comics | | parody magazine | |
| デビオス | Devios | | parody game | |
| ネギアッシュ | Negiash | | parody game | |
| がちゃ麻呂 | Gachamaro | | parody name | |
| ア○○ン教授 | Professor A**in | | censored name | |
| 飛び出せ！　逆パンダ | Pop-Up Reverse Panda | | game title | |
| サクラ姫と８つの桃 | Princess Sakura and the Eight Peaches / Princess Sakura, 8 Peaches | | compact form on Extra Episode list | |
| あやめの趣味？ | Ayame's Hobby? | | title | |
| ハイドンリドン２ | Hydon Lydon 2 | | provisional parody title | |
| キャニー | Canny | | provisional name | |
| 燃えスタ | MoeSta | | provisional baseball game parody | |
| サイコソルジャー | Psycho Soldier | | SNK game title | |
| メタルスラッグ | Metal Slug | | SNK game title | |
| =うに | Uni | | Sweet dictionary entry only. Do not match the end of verbs in phrases like 言うに. | |
| うにー | Unii | | pose/exclamation form | |
| きぐるみ | Costume | | mascot costume | |
| マイハニー | My Honey | | term of address | |
| 男嫌い | Man-hater / man hater | | | |
| 魔女神判 | Witch Judgment | | the witch-identifying rite | |
| 天使剣 | Angel Sword | | skill/item name | |
| エンゼルペーパー | Angel Paper | | item name | |
| イブローニュ | Iburonyu | | sparkling-water place/item name (Ebina pun?) | |
| ウェイター | Waiter | | | |
| 愚民 | foolish commoner | | insult register; plural in EN still contains the form | |
| ちょい悪 | slightly bad / slightly-bad | | Akuji's self-image gag (ちょい悪オレ) | |
| 究極の善人 | ultimate good person | | | |
| ウンジャロ | Unjaro | | Extra episode title word, provisional | |
| ラディッシュ | Radish | | | |
| 神判 | Divine Judgment | | Lulu's rite/game, distinct from 魔女神判 Witch Judgment | |
| オカ研 | Occult Club | | | |
| 天使長 | Chief Angel | | | |
| エンゼ | Enze / golden Ange... | | Enze is angel currency. Use the alternative only for the interrupted line below. | |
| 金のエンゼ… | golden Ange... | | Lulu cuts off "golden Angel" before correcting herself to 100% | |
| 巫女 | Miko | | | |
| 御堂神社 | Mido Shrine | | Ayame's shrine | |
| 式神 | shikigami | | | |
| 巫力 | Miko power / miko's spiritual power | | narrative variant in Chapter 3 | |
| ゲーム戦士 | Game Warrior | | | |
| ナニメダル | Nani Medal | | | |
| ゴールデンカセット | Golden Cartridge | | | |
| ポソ | Poso | | parody console name | |
| オッドセイ | Oddsey | | parody console name (Odyssey) | |
| マタリ | Matari | | parody console name | |
| インツリビゾョン / インツリビゾン | Intrivision | | parody console name | |
| バングミ5 | Bangumi 5 | | parody console name | |
| カートリッジ・ビジョン | Cartridge Vision | | parody console name | |
| アストロ・ウォー | Astro War | | parody game title | |
| フェーブ豆 | Feve Beans | | French feve; Angel World snack | |
| 黒フェーブ豆 | Black Feve Beans | | | |
| エンゼルセンサー | Angel Sensor | | | |
| 超天使 | Super Angel | | | |
| エンペ | Angel Paper | | Lulu's shorthand for エンゼルペーパー | Enpe |
| 花梨 | quince | | | |
| 紅獅子 | Crimson Lion | | | |
| 赤の導師 | Red Guide | | | |
| 大魔女 | Great Witch | | | |
| トルカ | Tolka | | | |
| ピポッドハンマー | Pippod Hammer | | pun name, provisional | |
| ミノモン | Minomon | | Monster of Midday | |
| 女体冒険家 | Explorer of the Female Form | | Lulu's self-appointed title | |
| ジャンプ | Jump | | Navigator Angel technique | |
| たかせやなりん | Takaseyanarin | | picture book author | |
| すずむし７３ | Suzumushi 73 | | song credit | |
| 腕輪 | bracelet | | | |
| ネオジオ仮面 | Neo Geo Mask | | | |
| ゲーマント | Game Cape | | | |
| マジックシェルター | Magic Shelter | | | |
| マジックミサイル | Magic Missile | | | |
| エンゼル感知器 | Angel Scanner | | | |
| エンゼル感 | Angel Scan | | short form | |
| ナニマガ | NaniMag | | | |
| ナニコンゲームマガジン | Nanicon Game Magazine | | | |
| ニセテク | Bogus Tricks | | fake game cheats | |
| エンゼル３分カメラ | Angel 3-Minute Camera | | | |
| オカルト委員長 | Occult Class Rep | | | |
| 覚醒ゲージ | Awakening Gauge | | battle tutorial | |
| リロードゲージ | Reload Gauge | | battle tutorial | |
| オーバーマジック | Over Magic | | finishing move | |
| 魔女の印 / 魔女のしるし | witch's mark | | | |
| 極楽タイム | Paradise Time | | | |
| 走れメロス | Run, Melos! | | story title | |
| 月刊魅惑の小妖精たち | Monthly Alluring Little Fairies | | magazine | |
| ミッシングなキモ | Missing Kimo | | nickname | |
| みなみちん | Minami-chin | | | |
| 研究会 | research society | | not yet an official club | |
| オーパーツ | OOPArts | | out-of-place artifacts | |
| 魔法の国 | Magic Kingdom | | amusement park | |
| 天使の書 | Angel's Book | | Lulu's guide and diary | |
| 天使日報 | Daily Angel Report | | | |
| クイチガイ | contradiction | | deduction prompt | |
| 乳魔女 | busty witch | | Lulu's nickname for Maho | |
| フレーメン反応 | flehmen response | | | |
| スキンシップ | touchy-feely | | preserve the wordplay in Ch1 | |
| 仮性善人 | quasi-good person | | | |
| 月刊ヌゥー・魔法陣特集号 | Monthly Nuu: Magic Circles Special | | match the item caption | |
| 巫女服 | miko outfit | | | |
| ワルイ薬局 | Bad Medicine Pharmacy | | | |
| ババババーガー | Ba-Ba-Ba-Burger | | | |
| スウィーツ・アイランド | Sweets Island | | | |
| ゲーム神拳 | Divine Fist of Gaming | | | |
| ２５６連打 | 256-Hit Barrage | | | |
| ゲームエンペラー | Game Emperor | | | |
| 実地訓練 | field training | | | |
| レコシート | Reco Sheet | | | |
| ＰｅｅＰ | PeeP | | | |
| サスケＶＳコマンダ | Sasuke vs. Commander | | | |
| プラット | Platt | | provisional Star Radish spelling | |
| ユリゼン | Urizen | | provisional Star Radish spelling | |
| 千代ちよ | Chiyo Chiyo | | deliberately misspelled name | |
| =ルルたち | Both Lulus | | speaker label for Lulu and her double | |
| リトル悪 | Little Bad | | | |
| ミクロ悪 | Micro Bad | | | |
| 授業参観 | Parents' Day | | | |
| =女性の声 | Woman's Voice | | speaker label | |
| 琥珀貴婦人 | Lady Amber | | | |
| 御手洗 | Mitarai | | family name | |
| としゆき | Toshiyuki | | | |
| ふたば | Futaba | | | |
| 丸尾 | Maruo | | | |
| とんち対決 | Battle of Wits | | | |
| そもさん！！ | Riddle me this!! | | | |
| 説破！！ | Objection!! | | | |
| ドキュッチョ | punkwad | | | |
| ミルクックマ | Milkukkuma | | bear promotion and lunch box | |
| クマ太郎 | Kumataro | | | |
| ツンデレラ | Tsunderella | | tsundere Cinderella | |
| ジョナサン | Jonathan | | | |
| お悩みブレイカーアクジ | Akuji the Worry Breaker | | | |
| ネオねおぽけ | Neo Neopoke | | battle opponent | |
| 契約印 | contract seal | | | |
| 転移魔法 | teleportation magic | | | |
| ちょい悪さん | Slightly Bad-san | | | |
| ルーフィル | Lufil | | provisional | |
| 神主さん | Priest-san | | | |
| レゲーハード超マニアッククイズ | Hardcore Retro Hardware Quiz | | | |
| とき裸女 | Toki Majo Uncovered | | title parody, keep the double meaning | |
| ジャンケンヒーロー | Janken Hero | | | |
| ポケットラブ | Pocket Love | | | |
| 緑山 | Midoriyama | | | |
| 狼族 | wolf clan | | | |
| ルルアタック | Lulu Attack | | partner skill | |
| サバ缶ドロップ | Canned Mackerel Drop | | partner skill | |
| サイコリフレクター | Psycho Reflector | | partner skill | |
| サイコボール | Psycho Ball | | partner skill | |
| 覚醒ゲージ | Awakening Gauge | | tutorial diagram says Awakening | |
| パンダ部 | Panda Club | | recruitment poster | |
| リプロデュース | Reproduce | | | |
| モツ五郎さん | Motsugoro-san | | | |
| うさぎのぴょこ吉 | Pyokokichi the Rabbit | | | |
| 校医 | doctor | | Eve is the school doctor | nurse |
| くれは様 | Kureha-sama | | | |
| ハイパーネオジオ６４ | Hyper Neo Geo 64 | | | |
| ゴッドスレイヤー | God Slayer | | Renge's game collection | |
| グレートタンク | Great Tank | | | |
| バツファイル | X-Mark Files | | Maria's X-Files parody | |
| さき☆いか | Saki*Ika | | shrine manga parody | |
| モチ・カガミ先生 | Mochi Kagami-sensei | | | |
| ケック・オフ | Keck Off | | | |
| ニャンピョンＰＥＴ | Nyampion PET | | | |
| 星嶺パンダ守学園 | Seirei Pandamori Academy | | | |
| ＰＡＮＤＡの挑戦２ | PANDA's Challenge 2 | | | |
| メイフォーリア＝ウルト＝シンバリオン | Meiforia Ult Simbalion | | Mei-chan | |
| 赤き獅子 | Crimson Lion | | | |
| 天使ニーソ様 | Angel Knee-Socks-sama | | | |
| メリー’（ダッシュ） | Merry Dash | | | |
| 魔女っ子マミー | Little Witch Mammy | | | |
| 怪音波発生器 | sonic screech generator | | | |
| ちょい悪神拳 | Slightly-Bad Divine Fist | | | |
| 熾天使 | Seraph | | | |
| 聖印 | holy seal | | | |
| アシッド爆弾 | Acid Bomb | | | |
| 元祖！　炎の剣 | The Original! Sword of Flame | | | |
| 魔王 | Demon King / Game Overlord | | Game Overlord for ゲー魔王 | |
| 試練の門 | Gate of Trials | | | |
| 導きの灯火 | Guiding Light | | | |
| 臨界の間 | Threshold Chamber | | | |
| ナニっ子小作戦 | Nani Kids' Little Mission | | | |
| 江戸川子犬 | Koinu Edogawa | | | |
| まほっち | Maho-tchi | | Merry's nickname for Maho | |
| 真実の試練 | Trial of Truth | | | |
| 真贋当て | Spot the Fake | | | |
| 否認知世界 | Unknown World | | | |
| カーミラ | Carmilla | | | |
| 黒き者 | Dark One | | | |
| 石像たん | Statue-tan | | | |
| ３分間男 | Three-Minute Man | | | |
| アメフラシ | sea hare | | | |
| コロムズ | Colmes | | detective parody | |
| メカ逆パンダ | Reverse Pandabot | | 89px, full name fits the nameplate | |
| 風のフロシキ | Wind Cloth | | | |
| 激突カードファイターズ | Card Fighters' Clash | | | |
| ウルポテ | Ultra Potato | | | |
| まーちゃん | Ma-chan | | | |
| 怒号層圏 | Victory Road | | | |
| シャキシャキさん | Crunchy-san | | soda ice pop | |
| ア・ク・ジ・ョ・さ・ま | A-ku-jo-sa-ma | | Kiara's pun on wicked lady | |
| 男の娘 | girly boy | | Lulu's match-seller parody | |
| 聖夜戦争 | Seiya War | | Christmas Eve and the sisters' surname | |
| 桃ブルー | Peach Blue | | | |
| 新説サクラ姫と８つの桃 | Princess Sakura and the Eight Peaches Retold / New Princess Sakura, 8 Peaches | | second form in the Extra Episode list | |
| アクパンダ | Akupanda | | Akuji's Reverse Panda form | |
| マッチ売りの…… | The Little Match... / The Match Seller... | | second form in the Extra Episode list | |
| にーにー | Bro-Bro | | little sister nickname | |
| にーたん | Bro-tan | | Renge's nickname for her brother | |
| ファファ | Fafa | | | |
| ウサシューズ１号２号 | Bunny Shoes No. 1 and No. 2 | | | |
| クローディア＝リバルディア | Claudia Rivaldia | | | |
| レンゲーム王国 | Kingdom of Rengame / Rengame | | Rengame when used in the princess's title | |
| とき裸女 | Toki Majo Uncovered | | Mike's short title | |
| ときどき裸女頻繁 | Toki Doki! Occasional Nudity, Frequent Judgment | | Mike's full title | |
| ネコ助 | Nekosuke | | | |
| ティンクル | Twinkle | | | |
| ピュアちゃん | Pure-chan | | | |
| 幼天使 | little Angel | | | |
| 星学 | Seigaku | | Short form of Seirei Takamori Academy | |
| 声玉 | Voice Ball | | | |
| お面ランナー | Masked Runner | | | |
| ふらいんぐちよちょっぷ | Flying Chiyo Chop | | | |
| 真紅の魔女 | The Crimson Witch | | Graffiti novel | |
| こーめー | Kongming | | | |
| 超獣ＧＩＧＡ | Super Beast GIGA | | | |
| ソナコ | Sonako | | | |
| =白衣の男 | Man in White | | Nameplate | |
| ハッサクダンス | Hassaku Dance | | | |
| カリバーン | Caliburn | | | |
| ねんどろぼっと | Nendrobot | | Full figure title uses lowercase in The Strongest man in the universe | |
| ヤヌー | Yanoo | | Search verb is Dada'd | |
| シャーマンの仮面 | Shaman's Mask | | | |
| 時代劇サッカー | Samurai Soccer | | | |
| キューティー３０分クッキング | Cutie's 30-Minute Cooking | | | |
| ビスカス | Biscus | | | |
| ふかひれマン | Shark Fin Man | | | |
| かいせんドン | Seafoodon / Seafoodoooon | | Second form for the drawn-out scream | |
| バミューダトライアングル | Bermuda Triangle | | | |
| 新人潰し | Rookie Crusher | | | |
| すのこちゃん | Sunoko-chan | | | |
| スイーパーハンド | Sweeper Hand | | | |
| あおいろのほん | The Blue Book | | | |
| フラッシュパン | Flash Bun | | Flashbang pun | |
| 虫ポロリ | Bug Drop | | | |
| 無川次長 | Deputy Chief Mukawa | | Surname reading provisional | |
| タイガーボウル | Tiger Bowl | | | |
| 温泉紀行 | Hot Spring Tours | | | |
| コミスパ | ComiSpa | | | |
| フラワーショップＹＡＯＹＡ | Greengrocer's Flower Shop | | | |
| 金髪アフロくん | Blond Afro-kun | | | |
| ハヤオ | Hayao | | | |
| 鎮守の杜 | sacred grove | | | |
| 幸運の井戸 | wishing well | | | |
| 学園の日々 | Academy Days | | | |
| 永遠悪力新虎蹴 | Eternal Evil Power Neo Tiger Kick | | | |
| き★ぐるみＴＲＩ | Cos*Tume TRI | | | |
| 悪魔の証明 | Demon's Proof | | | |
| アクジはん | Akuji-han | | Kansai dialect | |
| 残留思念 | psychic imprint | | | |
| ちょい悪ダンク | Slightly-Bad Dunk | | | |
| 赤髪剣士の使命 | The Redheaded Swordsman's Mission | | | |
| ぎんとうん | Silver Nimbus | | | |
| 黄金破壊拳 | Golden Fist of Destruction | | | |
| ウトソン | Wutson | | Colmes parody | |
| 麻婆豆腐 | mapo tofu | | Maho's mishearing | |
| アンチミステリー連合 | Anti-Mystery League | | | |
| アンチミステリー部 | Anti-Mystery Club | | | |
| アンミス部 | AMC | | Short form in the Japanese | |
| アホマリア | Maria Ape | | Misheard surname | |
| 壁マリア | Maria Kabe | | Kabe means wall | |
| タンスでフィッシング | Fishing with Drawers | | | |
| 斜め４５度チョップ | 45-Degree Chop | | | |
| ノリコン | Noricon | | | |
| 真説サムライスピリッツ | Shinsetsu Samurai Shodown | | | |
| ニンコン | Ninja Combat | | Renge's abbreviation, expansion provisional | |
| ねおじおくん | Neo Geo-kun | | Distinct from NeoPoke-kun | |

## Decisions from earlier batches
- b027-b035: ちよ is Chiyo. Use Paper Talisman for the お札 item, and "talisman" in dialogue. Keep the item name distinct from other charms.
- b033: ゆかがあってゆかったね！ becomes "A floor! I'm floored!" to preserve the pun.
- b299-b318: 床萌えー。 and 地面萌えー。 use "This floor's so moe!" and "This ground's so moe!" Keep the matching sentence pattern. 絵馬 is a prayer plaque.
- Sweet 03 and 04 use Tiam (てぃあむ), Choco (ちょこ), Kumataro (くま太郎), Shirokumanosuke (白熊ノ介), Rabi (ラビ) and Mukkun (ムックン). Only use Choco for the name. The cards are hanafuda, with Moon over Pampas Grass for 芒に月.
- In Sweet 05, distinguish Merry's Maiden's Notebook (乙女ノート) from her Maiden's Diary (乙女日記).
