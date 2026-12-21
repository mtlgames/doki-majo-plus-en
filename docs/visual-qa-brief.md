# Visual-QA reviewer brief - Doki Majo Plus (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare against the right-hand original Japanese panel (when paired EN|JP). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Check every Yes/No prompt, selection box, menu row, nameplate, and speech bubble closely.

## Judge
An `issue` is any of:
- Japanese still visible (except standing non-bugs below: the main title logo per D5 and background scenery/props not in the UI);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble, a nameplate;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout defects: a cursor or icon covering a letter; two choices joined on one line or under one cursor; a page
  whose first row is blank; text left over from the previous entry or screen (a name plate or line end not erased);
  a credits or list line cut at a page edge; Japanese pixels left beside English;
- a list whose entries open a detail view (item description, gallery CG, book scene/profile, extra episode) with no
  opened entry on the sheet where the sheet's purpose is that detail view;
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- the main title logo (`どき魔女ぷらす`) kept in Japanese on the Title, Options, Save/Load top screen, and Talk background (project decision D5);
- Japanese wall posters, room props, or background artwork that are part of the painted CG/background scenery (e.g. "せつでん" power-saving sticker on Maho's bedroom wall, indistinct miniature book/poster fine print);
- choice pills in `talk_choice` are left-aligned inside their blue/gray pills (identical to the Japanese original);
- `trial_item` (top-right tile of `13_trial_witchcheck`) displays five `BACK` slots and overlapping item-sprite graphics behind the bottom caption bar identically on both the Japanese and English ROMs when opened from the direct warp;
- English `0`–`9` digits and `--` stretched dashes (e.g. `Shall we fight--?`, `Pick your favorite story--`) are intentional style conventions from `glossary.md`;
- `Staff Roll` (credits) and `Star Radish` minigame graphics are the original game's own English assets;
- the custom dialogue nameplate `Merry&MerryDash` omits spaces around `&` intentionally (88 px inside the 90 px nameplate limit so it does not overlap the wings);
- boss partner bottom-screen nameplates (`Yuma Mochizuki`, `Merry Watabiki`) sit near the left edge cleanly within the 256 px screen without clipping;
- Save/Load Clear Star (`★`) renders as ASCII `*` at the right edge of cleared slots (white on the selected slot, dimmed grey on unselected slots such as Slot 2 `Clear Data *`).
- Sheet scope notes (matching the paired Japanese sheet identically):
  - `24b_extra_top_gallery` inspects the Extra Episode top-screen picker (`Extra Episode` header, heroine portrait name cards, and Lulu's centered speech bubble); opened Gallery CGs are inspected on `24c_gallery_view`.
  - `25b_book_scene` inspects the Doki Majo Encyclopedia bottom-screen control panel (`Doki Majo Encyclopedia`, `CHARACTER`, `FACE PATTERN`, `VOICE`, `SCENE`, and `Touch gently!` prompt); opened character profiles are inspected on `25_book_profiles`.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
