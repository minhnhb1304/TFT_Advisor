# EN web tier lists: tier + tag chip styling (2026-12-04)
Method: headless Chrome, computed styles via evaluate.js. V = verified (computed), I = inferred (visual only).
Shots: C:\Users\ASUS\AppData\Local\Temp\claude\D--workspace-TFT-Agent\4e72be94-06cd-4117-b617-0619756e9756\scratchpad\research\
  meta-comps.png meta-aug.png tt-comps.png tt-aug.png(empty, JS table) acad-comps.png(modal covers) mob-comps2.png mob-aug2.png
  (mob-comps.png/mob-aug.png = Cloudflare block; headless=false bypassed it)

## MetaTFT (comps + augments)
- Tier colors V (same on both pages, text #222): S #FF7E83, A #FFBF7F, B #FFDF80, C #FEFF7F, D #BFFE7F. Pastel red->green rainbow, ALL same lightness/sat, no fade.
- Comp tier badge: solid fill, r4, 18px letter. Augment tier: solid row-label block r8 left edge. Comp row also gets left accent bar in tier color (I).
- Tags (V): class CompRowTag, 12px, r8, 1px solid border + text same hue, bg same hue alpha 0.12 (tinted+outlined).
  - Playstyle: "Fast 8" / "Standard" = #1999BC (blue/teal, class `boost`); "lvl 5/7" reroll = #978956 (muted gold, class `reroll`)
  - Difficulty: Easy #579E56 green, Medium #B9623C orange, Hard #B5595C red.
- Colored tag palette overlaps tier palette hues (orange/red/green) -> tags semantically colored, not neutral.
- Dimensions per comp row: 4 (tier badge, playstyle tag, difficulty tag, win/avg-place numbers colored green/red) + trait pills (muted orange outlined, small).
- Augment tier list: augment icons carry rarity tint (silver/gold/prismatic) = extra dimension, but tiny, in the art.

## Mobalytics (comps + augments) - needed headless=false
- Comps: tier = hex badge, S coral-red (I, ~#FF5A5F from screenshot; not computed, SVG). Row left cell tinted dark maroon by tier (I). Stats text green (avg place 2.17) (I).
- Augments table: tier shown as badge + word "Optimal" in gold #F2BF43 (V). Only S/Optimal rows rendered; other tier words/colors NOT captured.
- Type pills (V): 12px, r6, 0.67px outline, transparent bg, text = border color:
  - Combat #FC7C00 (orange), Economy #F2BF43 (gold-yellow), Items #85D0FF (light blue).
  - Directly the econ/combat split we need: colored OUTLINE-only, 3 hues, Combat/Econ both warm (orange vs yellow, hard to tell apart - I).
- Dimensions per augment row: 2 (tier badge+word, type pill). Comps rows: tier badge only + numbers; no style tags seen on the list view (Fast8/Reroll not shown in list; I).

## tactics.tools (comps; augments page JS-only, empty in headless)
- No tier letters on comp list (sorted by avg place). V.
- Tags: "Level 6 Reroll", "Level 7 Reroll", "Consistent", "Items Dependent": ALL identical style (V): text #EAF6FF, bg white 5%, 1px solid #369EFF, r6. One blue outline for every tag, regardless of meaning = fully neutral-semantic.
- Dimensions per row: 0 color-coded categories (all tags one style); only stats numbers.
- "Core / Flex" are plain divider labels, no chip.

## TFTAcademy (comps tier list)
- Tier hex colors V (bg of guide-tier-hex): S #D81F3C (crimson), A #FF8601, B #FFE801, C #B0FE01, X #2DE5F6 (cyan, special tier). Saturated full rainbow, no fade, no D seen.
- Tier also tints the whole comp card header (S Tier block bg #D81F3C) (V).
- Comp style tag chips NOT captured: first-run modal covered page; DOM probe found only tier labels. Unresolved.

## Cross-site takeaways
| Site | Tier hue scheme | Fade low tiers? | Tag fill | Tag colored? |
|---|---|---|---|---|
| Blitz (given) | gold->cyan->grey | yes (sat fades) | neutral outline | no |
| MetaTFT | pastel red->green | no | tint12%+outline | yes (playstyle blue/gold, difficulty g/o/r) |
| Mobalytics | coral/gold | unknown | outline only | yes (type: 3 hues) |
| tactics.tools | none | n/a | 5% fill + outline | no (one blue for all) |
| TFTAcademy | red->lime +cyan X | no | unknown | unknown |
- Nobody fades low tiers except Blitz. 3 of 4 use traffic-light/rainbow tier hues.
- Max color dimensions on one row: MetaTFT 3-4 (tier, playstyle, difficulty, numbers); Mobalytics 2; others 1.
- Chip recipe converging: r6-8, 12px, 1px outline, transparent or ~12% tint, text=border color. Matches our pills.
- Playstyle (Fast8/Reroll) colored only on MetaTFT; blue = fast, gold = reroll there.
- Mobalytics colors econ vs combat as distinct outlined hues (orange vs gold; blue for items).

## Unresolved
- Mobalytics tier hexes for S..D (SVG fill) and lower-tier words.
- TFTAcademy comp tag chips; tactics.tools augment tiers (not tier-based anyway).
- MetaTFT comp-card left bar color not computed.
