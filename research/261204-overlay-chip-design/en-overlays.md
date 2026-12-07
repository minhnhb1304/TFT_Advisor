# EN desktop overlays: augment-card chips (2026-12-04)
Scope: in-game overlays only. 2 iterations, ~9 searches. V=verified (seen/quoted), I=inferred.
Screens: C:\Users\ASUS\AppData\Local\Temp\claude\D--workspace-TFT-Agent\4e72be94-06cd-4117-b617-0619756e9756\scratchpad\research\overlay\

## Per-product
| Product | Under each augment card | Highlight of best | Colors | Source |
|---|---|---|---|---|
| MetaTFT app (2023 shot, Set 9-ish) | ONE small dark plate under each card: tier letter badge + tag name ("Strong Late"/"Strong Early") with tiny grey "Playstyle" caption + row of "Popular with" champion icons. No avg placement/winrate on the card. V | None visible (3 cards equal; B vs A badge only). V | Tier badge only colored (small square letter, B/A look same neutral-gold-ish). Tag = white text on dark plate, NOT colored. ~1 color/card. V (png) | https://ghost.metatft.com/how-to-use-the-metatft-app ; metatft-augrec.png |
| Blitz LoL augment overlay (ARAM Mayhem/Arena, not TFT) | Promo image: dark rounded plate over card with champion name + "Tier" + shield-style S badge (gold). Single datum. V | n/a | 1 gold badge on dark plate, game art blurred behind. V | https://blitz.gg/lol/overlays ; blitz-lol-overlays.png |
| Blitz TFT overlay | Page lists "Augment Information Overlay"; no screenshot obtainable (403). Blitz benchmark overlay = translucent dark plate, teal for good-vs-baseline numbers, white else. V (LoL shot) | ? | ? | https://blitz.gg/es/tft/overlays (blocked) |
| TFTAcademy overlay | Changelog: augment hide button (0.9.6), display-only elements (click-through), HUD editing/move elements (0.9.21), Names toggle. Landing page screenshot is a video modal; no augment still. V (text) | ? | ? | https://tftacademy.com/overlay/updates |
| OP.GG desktop | Augments overlay: avg place, 1st rate, top4 rate per augment; v3.4.0: recommendations now based on comp picked in Shop Highlights; stats page redesigned; Tab opens enhanced overlay. LoL: tier of augments fitting current champion. V (text, snippet) | Comp-conditioned (like our plan-conditioned) | unknown | https://op.gg/desktop/en/patch-notes/2026.11.23-v3.4.0 ; https://op.gg/desktop/en/games/tft |
| Mobalytics TFT overlay | Cloudflare/403; only text: "lightweight, focus on the game". No augment visual. | ? | ? | https://mobalytics.gg/tft-overlay/ |
| Porofessor | No TFT augment overlay found; Arena tier overlay only via Blitz/OP.GG. | - | - | - |
| Tactics.tools | Third-party review: "non-intrusive", best UI w/ Blitz. I | ? | ? | search snippets (dotesports/medium) |

## Patterns (what to copy)
1. Every observed overlay puts a SMALL DARK OPAQUE-ish PLATE under/over each card; text sits on plate, not on game art. V (MetaTFT, Blitz).
2. Only the tier badge carries color; tags are plain light text on the plate (MetaTFT). Matches your Blitz-web finding "color reserved for tier". V
3. Tags are few: one playstyle tag + popular-unit icons. No category pills (econ/combat) seen anywhere. I (absence)
4. Max ~1-2 saturated colors per card in all seen shots. V
5. No product visibly color-codes a score gap; recommendation = tier letter order only. I
6. Clutter mitigation is features, not styling: hide augments button, click-through display-only, movable HUD (TFTAcademy). V
7. OP.GG moved to comp-conditioned recommendations = same idea as your plan labels; nobody shows plan as colored chip (as far as seen). I

## Complaints / praise
- Reddit mirrors (redlib) failed (cert/Space loading); only found threads on "augment stats pulled back / feedback" (https://reddit.birdcat.cafe/r/CompetitiveTFT/comments/1gqn02c/ ; .../1k2ra0f/augment_stats_feedback/) - NOT read. No verified clutter quote. 
- Review snippets: Mobalytics praised as lightweight; TFTactics "non-intrusive"; MetaTFT "most features" (implies denser). Sources: https://dotesports.com/tft/news/best-teamfight-tactics-overlays , https://medium.com/teamfighttactics/what-are-the-best-overlay-apps-for-teamfight-tactics-tft-83457711e66a (snippets only, I).

## Recommendation for our chips (I)
- Keep tier = only saturated color. Plan labels: reduce to text + thin outline or tinted-dark fill; category pills (KINH TE/COMBAT) neutral grey outline (no plan colors; the reuse is a collision).
- Put all chips on one dark plate (alpha ~0.85+) per card.
- Gap band: use as plate border/edge accent or bar, not another filled chip.
- Consider hide/compact toggle.

## Gaps / unresolved
- No actual Blitz TFT, Mobalytics, TFTAcademy augment-screen screenshots (403/Cloudflare/video). Try YouTube thumbnails / Overwolf store pages / Wayback.
- Exact hex of MetaTFT/Blitz overlay badges, plate alpha: not measured (could sample pixels from metatft-augrec.png).
- No user clutter complaint verified; Reddit not readable via mirrors.
- Mobalytics/OP.GG TFT recommended-option highlight unknown.
Files: metatft-augrec.png (key), metatft-augtierlist.png (web, skip), blitz-lol-overlays.png, tfta-ingame.png (low-res), tftacademy.png/mobalytics.png/opgg.png (blocked pages, useless).
