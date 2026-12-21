# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-20 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer for one-shot runs. |
| D2 | 2026-12-20 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-20 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-20 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work first; abbreviate only as a flagged last resort. |
| D5 | 2026-12-20 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); keep the Japanese logo only if no official English version exists. |
| D6 | 2026-12-20 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-20 | Existing saves / savestates | user's saves, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-20 | Review agent for independent reviews | this agent, another | antigravity:gemini-4-neon-high (set by the run harness; wins over any other setting). |
| D9 | 2026-12-21 | Review agent for this run | Antigravity, Codex | The harness specifies Codex and overrides D8. Keep the existing Codex reviews of b036–b056. Future runs follow their harness setting. |
| D10 | 2026-12-22 | Publish v1.0 | release only, release + make repo public, hold | Published the GitHub release v1.0 with `release/DokiMajoPlus_EN_v1.0.zip`, made `mtlgames/doki-majo-plus-en` public, and set the description to the real game title. Owner gave the go-ahead in chat. |
