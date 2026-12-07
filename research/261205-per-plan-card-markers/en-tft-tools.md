# Per-plan/comp markers on augment cards: EN TFT tools (2 iterations)
V=verified from fetched page, I=inferred/snippet only.

## OP.GG Desktop (v3.4.0, 2026-11-23)
- V: "TFT augment recommendations on the overlay are now based on the comp you selected in Shop Highlights" https://op.gg/desktop/en/patch-notes/2026.11.23-v3.4.0
- V: single selected comp (chosen in the shop overlay) conditions advice. No multi-comp/plan view documented.
- V (search snippet): anvil overlay "shows which champions fit each choice and marks the best pick for your board" https://op.gg/desktop/en/games/tft
- V: page lists avg place/top4/1st rate per augment (stats, not comp-specific).
- NOT FOUND: visual form (rank/tier/dot), all-agree vs disagree handling. Docs silent.

## MetaTFT app
- V: on augment screen shows "tier and tags of each augment, flexible vs most frequently played with a specific set of units" https://ghost.metatft.com/how-to-use-the-metatft-app
- V (search snippet): Riot policy -> no augment stats; tier list by in-house expert. So tier is generic, not per comp.
- I: "specific set of units" tag = comp-affinity label on the card, not a per-comp score. "flexible" = our "all agree" case, expressed as a tag.
- NOT FOUND: per-comp tier. Comp rec is separate from augment screen.

## Mobalytics TFT overlay
- V (snippet): "automatic augment recommendations and stats at each round"; clicking a comp makes "all the widgets transform to guide you" https://mobalytics.gg/tft-overlay/ (page 403 on fetch; snippets only)
- I: comp selection = global mode switch (one active comp), not per-card multi-plan.
- NOT FOUND: card-level visuals.

## TFTAcademy overlay
- V: changelog only mentions "augment hide button" (0.9.6) and updated recommended augments/items https://tftacademy.com/overlay/updates
- NOT FOUND: comp-specific augment tiers. Shop markers exist for units (not augments).

## Blitz TFT overlay
- V (snippet): "augment info & stats", comp tips, benchmarking https://blitz.gg/es/tft/overlays . No comp-conditioned augment display found.

## LoL Arena/Mayhem overlays
- NOT FOUND any overlay with per-build marker on augment cards; only web tier lists (Prismatic/Gold/Silver) https://mobalytics.gg/lol/tier-list/mayhem

## Patterns (cross-tool)
1. Industry = ONE active context (selected comp) -> one recommendation. Nobody found showing several strategies side by side per card.
2. Best-pick = single mark on one card (OP.GG anvil "marks the best pick").
3. Generic tier + text tags ("flexible"/"unit-specific") carry affinity (MetaTFT).
4. Our per-plan-on-card idea has no documented precedent => design freely; the closest analog is MetaTFT "flexible" tag for all-agree.

## Screenshots
- scratchpad/research2/tft/{metatft,mobalytics,tfta}.png : full-page 1920x17938, unreadable at downscale; marketing pages, no usable card visuals.

## Unresolved
- Actual card visuals of OP.GG/Mobalytics overlays (need in-game video/screens; YouTube not tried).
- Reddit not reached (search returned none).
