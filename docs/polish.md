# Polish pass backlog

Deferred Minor findings (reviewer reports in work/review/) and flagged engine-widening work.
The polish pass ticks each line `[x]` (fixed, or `waived: reason`) before release.
Fixes go through `tools/batches.py fix` from the translator's output form.

## Engine widening (Phase 7 candidates; stopgaps shipped meanwhile)
- [ ] a:0215F950 - "Finale" stopgap: widen save-slot chapter column (52px) to restore "Final Chapter"
- [ ] a:0215F958 - "Chapter%s" stopgap (53px with space): same widening restores "Chapter %s"
- [ ] a:0215F974 - "AM" stopgap: widen save-slot time column (36px) to restore "Morning" (38px)
- [ ] a:0215F97C - "PM" stopgap: same widening restores "Afternoon" (49px)
- [ ] a:0215F984 - "After" stopgap: same widening restores "After School" (61px)
- [ ] t:CharaName:0469 - "Class Teacher" stopgap: widen speaker nameplate (90px) to restore "Homeroom Teacher" (93px)
- [ ] t:BGList:008A - "Nurse's Office Corridor" (dropped Front, 142px full): widen book_bg_name pill (120px) or waive
- [ ] t:BGList:00A4 - "Changing Room Front 1" (dropped Girls', 137px full): same pill widening or waive
- [ ] t:BGList:00B6 - "Changing Room Front 2" (dropped Girls', 137px full): same pill widening or waive
- [ ] t:CharaName:02EC - "School Broadcast" fits (84px); no action unless nameplate widened for 0469, then re-check

## Pilot review minors (work/review/pilot_report.md)
- [ ] a:0216BFD0 - Lulu drawl punctuation glitch (`--.`, `--...`, `--,` class; audit all `--` endings in pilot lines)
- [ ] s:Logue/Chapter00/00_0_000:15C2 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:2643 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:2700 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:2C59 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:2CAA - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:3437 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:34F4 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:355D - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_000:36D9 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_100:07F5 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_100:0A45 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/10_0_000:0EE2 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/10_0_000:1180 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/10_0_000:132D - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/10_0_000:22EB - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/10_0_000:2496 - Lulu drawl punctuation glitch (see a:0216BFD0 audit)
- [ ] s:Logue/Chapter00/00_0_100:014B - `~?` should be `--?` (Lulu drawl marker)
- [ ] s:Logue/Chapter01/00_0_000:0086 - `--!` on Akuji (drawl is Lulu's); also ちょい悪の朝飯 -> "a slightly-bad guy's breakfast"
- [ ] s:Logue/Chapter00/10_0_000:2363 - "beastlike Man" mid-sentence capital -> "beastlike man"
- [ ] s:Logue/Chapter01/00_0_000:03EF - "School" capital vs lowercase school elsewhere (also 06F9, 0956, 0A05, 111C, 1203)
- [ ] a:0217AB18 - " -- restart your shared path?" stiff; try "--start over together?"
- [ ] s:Logue/Chapter00/00_0_000:0D0E - "I don't care anymore" sulky; try "We're done as far as I'm concerned"
- [ ] s:Logue/Chapter00/00_0_000:118A - "but" should be causal "so" ("It's not like I'm dreaming, so...")
- [ ] s:Logue/Chapter00/00_0_000:122E - "Cough" -> "Ahem" (Archangel register)
- [ ] s:Logue/Chapter00/00_0_000:1908 - "Archangel among Archangels-sama" -> "Archangel-sama among Archangels" (also 1CE4)
- [ ] s:Logue/Chapter00/00_0_000:19BF - restore dropped お前 contrast ("why are you acting so high and mighty")
- [ ] s:Logue/Chapter00/00_0_000:25C2 - "Of whom?" too formal for Akuji -> "Supervisor of what? Who?"
- [ ] s:Logue/Chapter00/00_0_000:29E0 - burglar line clashes with wide-open door; rephrase awkward-breaking-in
- [ ] s:Logue/Chapter00/00_0_000:2AB6 - "Look outtttt" stretches stop consonant
- [ ] s:Logue/Chapter00/00_0_000:2EF2 - sudden humble keigo switch lost ("I'll do it, I humbly accept!")
- [ ] s:Logue/Chapter00/00_0_000:3993 - ほんの少しだけ misattached; "just a handful living in this world"
- [ ] s:Logue/Chapter00/00_0_100:00F1 - "Where would that be?" too stiff for Akuji -> "Hm? Where?"
- [ ] s:Logue/Chapter00/10_0_000:0235 - chant "Ruru-" disconnects from name Lulu -> "Lululila..."
- [ ] s:Logue/Chapter00/10_0_000:0535 - "Is that so?" too formal for Akuji -> "Oh yeah?"
- [ ] s:Logue/Chapter00/10_0_000:078F - "Ooh--!" misses hold-on sense -> "Whoa there--!"
- [ ] s:Logue/Chapter01/00_0_000:01F9 - Lulu smug drawl flattened -> end `--!`
- [ ] s:Logue/Chapter01/00_0_000:07DC - "too curious" misses worried-to-leave sense
- [ ] s:Logue/Chapter01/00_0_000:0A96 - "adult Maho" exaggerates -> "older Maho"

## Tables review minors (work/review/tables1_report.md, tables2_report.md)
- [ ] s:Trial/PackScript10:28C5 - 不覚にも awkward; "D-Despite myself, for a moment..."
- [ ] s:Trial/PackScript10:24F3 - heavy-breathing SFX consistency ("Haa... haa..." class; also 2717, 2985, 34CE)
- [ ] s:Trial/PackScript10:32B4 - `?!` should be `!?` per punctuation map
- [ ] s:Trial/PackScript10:2A33 - "Grr...!" cartoonish for proud speaker (also 2D36) -> "Tch...!"/"Ngh...!"
- [ ] s:Trial/PackScript10:2E11 - scold too accommodating -> "There's no need to do that!"
- [ ] s:Trial/PackScript10:3601 - leading space after {br}; stiff "Let's" in inner monologue
- [ ] t:CharaList:05A5 - True Lulu:Fufufu -> "True Lulu:Tee Hee"/"Chuckle"
- [ ] t:CharaList:0B5C - "Tilted Normal" -> "Angled Normal" (斜め stance vs かしげ head-tilt)
- [ ] t:CharaList:4028 - pose colon spacing switches to ": " from 4028..47EB; standardize no-space (range audit)
- [ ] t:CharaList:484C - 困る rendered Worried collides with 不安 Worried -> "Troubled"
- [ ] t:ItemCaption_00:000C - double possessive "Maho Akai's Mother's Photo" -> "Photo of Maho Akai's Mother"
- [ ] t:ItemCaption_00:00B2 - 侵入 softened to enter -> "sneak into the Gym Storage"
- [ ] t:ItemCaption_02:00A1 - "...a plush" lowercase after ellipsis -> "...A plush"
- [ ] t:ItemCaption_03:0052 - あやめの趣味？ "Hobby" calque -> "Ayame's Taste?"
- [ ] t:ItemCaption_06:0070 - broth "stuck to her" calque -> "got on her at all"
- [ ] t:SetExtraData:0056 - "The Match Seller..." -> "The Little Match..."
- [ ] t:SetExtraData:00AC - "Everyone Turned Little Sister" -> "Everyone's a Little Sister"
- [ ] t:SetExtraData:012E - "New Princess Sakura" misreads 新説; "New: Princess Sakura, 8 Peaches" fits 156px
- [ ] t:SweetSelect:002F - uncontracted "What is she doing now?" stiff (also 0073, 00B7, 00FB, 0185, 01C9, 020F, 0253)
- [ ] t:WordData00:0112 - match identical JP in WordData01..09 ("I want to be with you forever")
- [ ] t:WordData00:01BC - ", yeah!" awkward; match other files' "Let's go on a date!"
- [ ] t:WordData02:056C - "What about NeoPoke-kun?" shifts question -> "Who's NeoPoke-kun?"
- [ ] t:WordData02:05A7 - "I'll be" flattens teen voice -> "I'm gonna be a Game Warrior!"
- [ ] t:WordData07:004F - ヒステリー "Hysteria" abstract; nickname reads better "Hysterical"
