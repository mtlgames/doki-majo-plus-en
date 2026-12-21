# Translator brief - Doki Majo Plus (Nintendo DS, 2008)

You translate part of the Japanese script of Doki Majo Plus into English for a fan patch. It is a school
adventure/visual novel with comedy: Akuji Nishimura, a blunt high-school boy, is dragged by the angel Lulu
into hunting a witch hiding among the girls of his school, with dating-sim style "Sweet" conversations,
evidence-hunting trials, and boss battles. Tone: light, silly, earnest; jokes land at full strength.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check
before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - plot, routes, who is who and the late reveals. Don't give a reveal away early; keep early lines consistent with what comes later.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese` - speaker is the JP speaker name (blank = narration or the
protagonist's unlabelled voice; use it only to judge voice, never translate it: nameplate rows are entries
of their own). box is the measured text-box group (see `docs/boxes.tsv`); limit is that box's hard budget
in the form `group NNNpx/LL/BBB` (pixels per line / lines / encoded bytes) - ARM9 rows show box
`arm9_rodata` with the real mapped group in the limit. Lines are in story order: use neighbours for context.
Some lines are fragments of one sentence split by effects - make the pieces read in sequence.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII only: straight quotes `' "`, `...` for
・・・, `--` for a dash. Fullwidth JP digits/letters/punctuation become halfwidth (０ -> 0, ＢＧＭ -> BGM).

Control codes (copied from the JP, enforced by the check):
- `{br}` line break (dialogue/novel/choice); `{nl}` line break only in item_caption and ARM9 dialog bars.
  Break lines at phrase boundaries; a last line under 6 chars that starts lowercase reads as an orphan stub.
- `{icon0}` `{icon1}` `{icon2}` (button icons, 12px each), `{xoff:XX}` (line shift) and `{var:XXXX}`
  (drawn number): copy exactly, same count and order. No ordinal suffix glued to a variable
  ("1th" is a failure: write "No. {var:0115}").
- `{c_def}` `{c_p1}` `{c_p3}` `{c_p6}` (colour) and `{spd:XX}` (speed): may be placed freely or dropped;
  in item_caption keep `{c_def}` at the very start and `{br}` after the item title (colour switch there).
- `printf` formats in ARM9 rows (`%s`): keep the same conversions in the same order.
- `%` in plain English text outside ARM9 formats is fine as-is.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it
prints OK. Dry-run a long line with `python -X utf8 tools/batches.py fit "text" --box script_msg`
(or `--id <id>` for an entry's own box). Limits are hard gates, not soft targets: script_msg is
216px/line, max 3 lines, 55 encoded bytes/line - write tight dialogue, contract ("don't", "I'm"), drop
filler words before dropping meaning. If a line cannot fit without loss, fit as much as you can and report
`LONG: id` (never abbreviate names/terms: D4 full names everywhere, engine work first).

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing.
  Adapt wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish:
  rough boys' ぜ/だぜ/オレ ("Man...", "geez", clipped grammar), Lulu's prim formal ですよー/なのですよー
  drawl ("I found it, I did--"), humble feminine あの…/ですよ (soft "Um... if it's all right with you..."),
  drawn-out 〜ぅ/なぁ/ー ("but Mooom"), katakana sfx lines (*Slam!* style with asterisks).
  A line any speaker could have said is a mistake.
- Use names and terms exactly as in the glossary (build/terms_<batch>.txt is binding). Honorifics kept,
  hyphenated: Maho-sama, Akuji-kun, Eve-sensei, Librarian-san. Western name order (Maho Akai).
- Punctuation: 「」 -> "...", 『』 -> '...', ・・・ -> `...`, ！？ -> `!?`, ー drawl -> stretched word or `...`.
- Tables wave: pose labels stay short and parallel (普通 Normal, 笑顔 Smile, 超笑顔 Big Smile, 怒り Angry,
  超怒り Very Angry, 水着 Swimsuit:..., ﾒｲﾄﾞ: Maid:...); voice titles pattern-match (魔法バトル01 ->
  Magic Battle 01, 会話01 -> Conversation 01); speaker_name/chara_name rows use the glossary name exactly.
- Known traps (from pilot/wave-0 reviews - do not repeat):
  - Curly quotes and any non-ASCII are unencodable; the speaker column is JP context, not output;
    `{br}` inside item_caption is NOT a line break (use `{nl}`); a stub last line fails the check.
  - ARM9 `{nl}`/`%s` fragments render concatenated with neighbouring strings: write fragments that
    read as one sentence when joined ("Against %s:" + "Shall we fight--?", "Visit %s:" + "Head on
    over?"), never "%s &" for JP と or "To %s" for に. Progress strings (Loading/Saving/Initializing)
    take NO baked "...": the dots are separate animated strings.
  - Blank-speaker lines: check the entry `notes` in script/*.json (`wflag`, `speaker_id`) - wflag=1
    lines with casual masculine endings are Akuji even between Maho/Lulu lines; wflag=3 is Maho.
  - Name order D1 applies inside dialogue too: 夏南（かなん）…きあら -> "Kiara... Kanan...", never
    surname-first. Read furigana in JP (（かなん）) before romanising a surname.
  - Reply polarity: いいよ can be a casual refusal ("Nah, don't bother") - check the previous line.
  - Echo callbacks must reuse the exact words said earlier ("'I knew it'?" after "I knew it.").
  - SFX/onomatopoeia lines take asterisks: *Beep, beep, beep...*, *Squeeze...* (glossary ruling).
  - Lulu's drawl is `--` with no trailing `.`/`,` after it (`--!`, `--?` fine); Akuji never drawls.
  - Yuma Mochizuki is male: never she/her for 望月ゆーま (Sweet DicData categories are pronoun-free:
    "Let My Feelings Reach You!", "Words I Want to Say").
  - False friends: カセット in Famicom context = cartridge; ノーマル (オレはノーマルだ！) = "I'm straight!";
    1６連射 = "16 shots a second"; 勉強ができる = "good at studying"; ぱふぱふ = "Give me a puff-puff!";
    にぎってくれ！ (objectless) = "Give it a squeeze!".
  - Pose labels use the glossary conventions exactly (微笑 Small Smile, 不安 Worried, 呆れ Exasperated)
    and the no-space colon form (Swimsuit:Small Smile) everywhere - no drift between characters.
  - ちょい悪 reads "a slightly-bad guy" (about a person), never "a slightly-bad breakfast" (spoiled food).
  - Lulu calls Akuji Servant. Keep the capital when using it as his name. For spoken cries, leave
    off the sound-effect asterisks. Her takeoff cry でゅわっ！ is "Up, up and away!"
  - お客さん can mean a visitor in a classroom. Keep Customer for the shop speaker label.
  - Keep Lulu's cackle ("Keh-heh-heh!") distinct from Maho's soft giggle and Eve's chuckle.
    In tutorials, use gender-neutral terms for partners when Yuma is an option.
  - Use "and company" in full. Use "Demon World" in compounds such as 魔界生物.
    A shop's お客様 is a customer. Keep honorifics for names.
  - Glossary keys starting with = apply to whole entries. The nameplate 声 is "Voice",
    but 声をかける means to approach someone and speak to them. Keep the choice and
    the following dialogue consistent. Don't add shouting.
  - Lulu calls the Angel Scanner the "Toy Angel S-Can" in the gold and silver prize joke.
    Keep "Angel Scan" for the actual readout. 金のエンゼ… cuts off "golden Ange...".
  - When 心の声まではごまかせません recurs, reuse "You can sound calm all you like,{br}Servant, but you can't hide what{br}your inner voice is saying--!"
  - For Renge's gaming boasts, keep Renge-don, Genta-tan and her "ni!" ending. The shopkeeper
    in 43/01_3_022 punctuates the sales pitch with "yes?" and "no."
  - Chiyo talks about herself by name. Keep that voice across message boundaries.
    When a nickname is used like a name, omit the article ("spying on Miko-san").
  - Write out Chapter, cartridge and microphone. Keep the full titles in Renge's manga
    lectures. Nanicon comes from "NAtion's Number One NInki CONsole".
  - In the library, repeat Bookseller-san until the Librarian corrects Akuji. UMA sounds
    like Yuma. Preserve the mishearing when someone makes the connection.
  - Merry's sweet voice stretches vowels. Keep the sudden switch to and from her rough
    temper, even when she's explaining something. Chiyo draws out words when teasing.
  - Eve is the school doctor. Use Gym Storage and Costume consistently. Write out
    health and physical education. A menu cursor points to a specific option even in a gag.
  - Use "middle-school power fantasy" for Renge's チューニ設定 and Genta's callback.
    Akuji mangles Mike's Toki Majo Uncovered as Toki Mojo and then What's-it-Mojo.
  - The girl in the kitten scenes addresses Akuji as "mister". Maho loves to "cheer
    people on". Reuse that wording when Akuji promises to cheer her on in return.
  - A hint or a choice can reveal too much. Keep the object of a visit or the owner of
    a power unstated until the Japanese makes it clear. Preserve a cut-off confession.
    In the watermelon joke, Chiyo hears "stock up" as "stalk".
  - Repeated investigations use the reviewed wording in the merged script. A draft
    in work/tl can predate important joke and term corrections. Keep "hot hues" in
    the setup for "hot dudes", "steering whale" for the driver's misprint and
    "Dada'd it on Yanoo" in the search result. Match a mistaken word to its correction.
  - Maria's evidence is a talisman. The Star Charm is a different item. Seigaku
    is short for Seirei Takamori Academy. Keep the first syllable when someone
    nearly uses a given name and switches to a surname.
  - In the Charge tutorial, hold the stylus in one spot. Write out microphone.
    "Win 20 in a row to take a photo" means the player gets permission.
  - When Maho speaks of herself as Maho, keep the third person through the whole
    sentence. Extend her affectionate -san to the animals and Sparkler-san.
    Give Eve's jokes a reading that fits the actual game being played. A white
    Reversi piece is "a white one", and a shogi player can "make a move".
  - Renge calls him A-tan even when the vowel is stretched. Use "ni!" or "niii..."
  for her distinctive に endings. Plain のですー and のですよー draw out a word
  in English without adding "ni". Avoid tacking "it is" onto a complete sentence.
    In the finishing move gag, keep the "-ri" that Akuji immediately objects to.

## Consistency
For sweet_ecg (b499 onward), translate Akuji's scrolling thoughts as plain printable ASCII, at most
38 characters including spaces, without tokens or breaks. The kana are phonetic. For context look up
the matching script/script/Sweet file and the dialogue around the same offset.
Preserve interruptions, including a character scrambling to turn a confession into a comment about friendship.
Leave a censored word ambiguous if the remaining kana allow more than one reading. Check repeated move names
and branches together. Use "Flaming Thunder Hurricane Super Renge Barrage-ri" for 炎のサンダーハリケーン超連撃り.
For the Renge and Mike jokes, keep enough of the setup that the next speaker's misunderstanding still works.

Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and
report it as `NEW TERM`.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
