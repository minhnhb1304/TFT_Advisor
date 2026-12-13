# TFT helper tools re-check (access date 2026-12-12)

| Tool | Claim in thesis | Current fact | URL | Accessed | Status |
|---|---|---|---|---|---|
| MetaTFT (Overwolf) | >8M downloads; augment stats | 8.74M downloads; v0.2.787 updated 2026-12-07; 4.0/5 (52 ratings); description: "live augment stats", "win chance estimates", live comp stats, round-by-round match history, lobby scouting; free w/ ads + premium | https://www.overwolf.com/app/metatft.com-metatft | 2026-12-12 | Confirmed (">8M" holds; "8.74M" more precise) |
| Questie.ai TFT | ~19.99 USD/month | Still offered. Adventurer "$19.99 $15 per month, $180/yr" (19.99 struck-through = list price, $15 = discounted/annual-style; Champion $49.99->$30; Legend $149.99->$90). "Real-time screenshare vision", "read your display through screen share - no game API, plugins, or overlay". Mentions tracking augment offers and augment synergies; voice companion; "not a replacement for a Blitz.gg coach" | https://questie.ai/gaming-ai/teamfight-tactics | 2026-12-12 | Still valid; price now shown w/ discount ($15). Cite both |
| jfd02/TFT-OCR-BOT | bot (OCR) | isArchived=true; pushedAt 2024-04-18; 340 stars; "plays Teamfight Tactics using OCR" | https://github.com/jfd02/TFT-OCR-BOT | 2026-12-12 | Archived. (updatedAt 2026-12-07 is metadata only, not code) |
| Kyrluckechuck/TFT-Bot | bot | isArchived=true; pushedAt 2024-04-20; 44 stars; Set 8.5 | https://github.com/Kyrluckechuck/TFT-Bot | 2026-12-12 | Archived |
| TeamFightTacticsBots/Alune | mobile bot | isArchived=false; pushedAt 2026-08-31; updatedAt 2026-12-03; 110 stars; mobile emulator bot for pass exp/tokens | https://github.com/TeamFightTacticsBots/Alune | 2026-12-12 | Active-ish (last push 3.5 months ago), mobile farming bot, not advice |
| TFTSense | (new?) | Standalone Windows app, "Reads Your Screen", "No Overwolf"; computer vision; comp ID, BUY/CONSIDER/SKIP shop calls, econ, items (170 Set 19 items). Pricing page: 24h trial free, Lifetime $17, Monthly $3; feature list on all plans includes "Augment take / avoid guidance" (timing not described on page). Search snippet claims calls "the moment the augment screen opens" (unverified on page) | https://tftsense.gg ; https://tftsense.gg/pricing/ | 2026-12-12 | Closest competitor to thesis: CV, non-Overwolf, per-situation augment take/avoid. Not read-only-verified: does it only read screen? Page says reads screen |
| TFT Academy overlay | - | Real-time comp guidance, item builds, positioning, auto game recording/replay, tracks "augment synergies". Page does NOT state Overwolf, screen reading, or augment ratings | https://tftacademy.com/overlay | 2026-12-12 | No verified augment-selection advice |
| Mobalytics TFT overlay | - | Page returned HTTP 403. Search snippet only: "automatic augment suggestions", "augment recommendations and stats at each round"; Overwolf-based per snippet | https://mobalytics.gg/tft-overlay/ | 2026-12-12 | Unverified (fetch blocked); need manual check |
| MetaBot.GG Desktop (Overwolf) | - | 43.3K downloads; updated 2026-12-11; TFT: "comps matched to your board, shop unit tiers, leveling guide, live win odds". Augment advice not confirmed on fetched text (search snippet says rune/augment recs) | https://www.overwolf.com/app/metabot.gg-metabot.gg_desktop | 2026-12-12 | Augment advice unverified |
| CoachingTFT (Overwolf) | - | 9.14K downloads; v1.2.53 updated 2026-12-11; "Augment tier badges from our own editorial tier list during augment selection" | https://www.overwolf.com/app/coachingtft-coachingtft | 2026-12-12 | Confirmed: static tier badges per augment during selection (not per-situation/plan-conditioned) |
| Blitz, tactics.tools | - | Not fetched (iterations limit). Search results did not surface new facts | - | - | Not checked |

## GitHub open-source augment projects (gh search repos "tft augment" --sort updated)
| Repo | Created / last push | Stars | What | Relevance |
|---|---|---|---|---|
| Xujinhe/ai-tft-augments | 2025-04-10 / 2025-04-10 | 1 | "AI-based TFT assistant analysing augment strength" (ZH) | 2025, single-day, 1 star; toy |
| HelioConde/tft-augment-memory | 2026-10-06 / 2026-10-27 | 0 | "Ideias IA Lab" project (PT), no real description | 2026, unclear; not verified as recommender |
| albertdelariva/tft-augments, brunoredes/tft-augment-tree-viewer, tonylizj/augments | updated 2025-12..2026-10 | 0-1 | no description / viewers / probabilities | not recommenders |
| Arunthiruma588/TFT-Augment-Overlay | 2024-01 / 2024-03 | 1 | tactics.tools stats during augment selection | older than 2025 |
| Uranium2/tft_augments_helper | 2023-09 / 2023-09 | 3 | pick/win rate stats | old |
| xcibe95x/TFT-Overlay | pushed ~2024-11 | 1 | theorycrafting overlay | old |
Query "tft augment recommend" and "云顶之弈 强化符文" returned 0 repos. No notable (>10 stars) open-source augment recommender from 2025-2026 found.

## Takeaways
- Thesis claims (MetaTFT >8M, Questie ~$19.99 w/ screen vision, bots archived) still hold. Update: MetaTFT 8.74M; Questie $19.99 now struck-through to $15 (Adventurer); TFT-OCR-BOT and TFT-Bot archived; Alune active (mobile).
- New to add: TFTSense (CV, no Overwolf, $3/mo or $17 lifetime, augment take/avoid) - overlaps thesis niche; CoachingTFT static augment tier badges.
- Differentiator left for thesis: plan-conditioned per-situation augment advice; none of the verified tools documents that (TFTSense/Mobalytics detail unverified).

## Unresolved
- TFTSense: when/how augment calls are produced, whether conditioned on comp/plan (only a pricing feature line + search snippet).
- Mobalytics, Blitz, tactics.tools overlay augment behaviour not verified (403 / not fetched).
- Questie: does the $15 reflect annual billing or promo? Page shows "$19.99$15 per month" (strikethrough lost in conversion).
- MetaTFT "live augment stats" is in description only; unverified whether shown at selection.

## Sources
- https://www.overwolf.com/app/metatft.com-metatft
- https://questie.ai/gaming-ai/teamfight-tactics
- https://github.com/jfd02/TFT-OCR-BOT , https://github.com/Kyrluckechuck/TFT-Bot , https://github.com/TeamFightTacticsBots/Alune (gh repo view)
- https://tftsense.gg , https://tftsense.gg/pricing/
- https://tftacademy.com/overlay
- https://www.overwolf.com/app/metabot.gg-metabot.gg_desktop
- https://www.overwolf.com/app/coachingtft-coachingtft
- https://mobalytics.gg/tft-overlay/ (403; snippet only)
- gh search repos "tft augment" --sort updated
