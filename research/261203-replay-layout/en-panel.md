# Right analysis panel: comparable tools (EN) — 4 iterations

Scope: block order, verdict placement, nav placement, tabs vs scroll, N-option compare, empty space. Not playback/buttons/colors.

## Coverage honesty
- Verified (fetched): chess.com (help + news + forum), Chessiro, NN/g (tabs, comparison tables), Exputer replay-tools article.
- NOT verified (403/410/no content): Lichess layout pages, Mobalytics/MetaTFT/TFTAcademy overlay layout, Dota Plus/STRATZ match review, HSReplay/17lands post-game UI, Aimlab. Do not cite them as evidence.
- Mobalytics Smart Highlights: snippet only (timestamp + label e.g. "Gold Swing") — weak.

## Findings

### 1. Verdict/summary goes TOP, always visible
- chess.com 2023 redesign moved accuracy, move-class tallies, eval graph to top; coach "always at the top, guiding you through key moments". https://www.chess.com/news/view/game-review-design-update
- Coach text is a speech bubble with buttons INSIDE it (Retry, Best, Show fork), scrollable within bubble, no tabs. https://support.chess.com/en/articles/9363826-game-review-redesign
- => our conclusion bubble at top matches. Keep. Put action(s) tied to the verdict near it.

### 2. Navigation (next key moment) stays adjacent to the verdict
- chess.com: "Next" button for key moves + arrows at the bottom of the screen; Retry/Best live in the coach bubble = next to the verdict, not in a distant bar. (same support URL)
- Chessiro: board left, move list + coach right; mistakes/blunders marked on eval graph so visible "without scrubbing the move list". https://chessiro.com/blog/inside-chessiro-game-review
- => keep [Next] pinned directly under the bubble (sticky), not scrolled away. Our Explain/Next row is OK; consider merging into the bubble or putting Next at the bottom as sticky footer (fills the 180 px gap with something useful).

### 3. Users hate losing global context + scattered info
- chess.com forum critique of redesign: eval graph vanishes during move analysis; "you can't get an overall picture"; info "spread across multiple screens requiring toggling"; can't see your move and best move together; wanted persistent full graph. https://www.chess.com/forum/view/site-feedback/detailed-critique-of-new-game-review-110227953
- => (a) keep your-pick vs best visible together (we do: hero + rows). (b) Don't hide per-slot rows behind a tab. (c) Whole-game overview as a persistent mini strip is better than a tab — we already have timeline on left; ok.

### 4. Tabs: few, default tab must carry everything critical
- NN/g: fewer tabs better; default tab = high-use content; never put critical info in non-default tabs; tabs unsuitable if users need to compare across tabs; tabs for lengthy content, not for short single pages. https://www.nngroup.com/articles/tabs-used-right/
- Tabs vs accordion: tabs = comparison/switch among few equal sections; accordion = scan/selective reading. https://www.nngroup.com/videos/tabs-vs-accordions/ (via search summary, video page not fetched)
- => Conclusion tab content is only ~ 1 screen; the tab bar costs ~40 px + hides Score detail/Whole game. Options: keep 3 tabs only if the other two are truly secondary ("Score detail" = deep dive, "Whole game" = overview). Alternative: single scroll with Conclusion on top and "Score detail" as a collapsible (accordion) under it; "Whole game" stays a tab/separate mode.

### 5. Comparing N (=3) options: rows with consistent attributes, best highlighted
- NN/g comparison tables: items = columns, attributes = rows; <=5 items; consistent metadata; short text; subtle per-item coding; sticky headers; "do the work for the consumer". https://www.nngroup.com/articles/comparison-tables/
- At 480 px, 3 columns of cards are too narrow (~150 px each); rows (our current) are the right orientation per NN/g mobile advice (stack, don't go side-by-side).
- => Hero card + 3 rows is redundant: the suggested slot appears twice (hero and row). Either (A) drop hero, mark suggested row with accent + inline 1-line reason and delta, or (B) keep hero but make rows compact one-liners (score only). Redundancy = main cause of "placement feels wrong".

### 6. Pick-vs-best visual
- chess.com: "your move" vs "best move" both annotated with icons on same position; Retry encourages trying. (support URL above)
- => markers on rows: "YOU" tag on picked row, "BEST" on suggested, delta shown once between them. Same-slot case (pick = best): collapse to a single "Good pick" state, hide hero.

### 7. Decision-focused framing
- Replay-tool survey: highlight context (why) not just the result; timeline jump between events. https://exputer.com/features/replay-tools-competitive-player-improvement/
- => "By plan" block = the "why/context"; keep but label as secondary evidence below the 3 rows.

### 8. Empty space / density
- Overlay user feedback (Discord overlay review, snippet only): dead space makes UI look messy; wanted collapsible/resizable panels. https://support.discord.com/hc/nl/community/posts/30928020950423-New-Overlay-Review-3-25-25 (low relevance, snippet)
- => fix bottom 180 px by: sticky footer (Next/Explain), or give rows more height (more breathing), or move "By plan" to fill, NOT by adding content.

## Recommended block order (right panel, ~480 px)
1. Verdict bubble (pick vs suggested, delta, band) — top, sticky.
2. Slot rows x3 (icon, name, score bar); `YOU` tag on picked, `BEST` on suggested; suggested row expanded inline with 2-line reason + "+0.04 vs next". Drop separate hero card (or shrink to this expanded row).
3. "By plan" block (evidence/alt: best augment per plan F9/F8/R/$).
4. Collapsible "Score detail" (accordion) instead of tab; "Whole game" as separate tab/mode only if needed.
5. Sticky footer: [Explain] [Next [N]] — thumb/eye position stable, fills bottom gap, always reachable.
Order logic: verdict -> options compared -> alternatives by plan -> deep detail -> nav.
If tabs kept: max 2 (Conclusion | Details), Conclusion default and self-sufficient.

## Unresolved
- No direct evidence of how TFT overlays/Dota Plus/HSReplay arrange post-game panels (sites blocked). Would need screenshots viewed manually.
- Hero+rows redundancy is my inference from NN/g + chess.com, not a cited finding; test with user.
- Whether Next belongs top (near verdict, chess.com style) or bottom sticky: chess.com has both (arrows bottom, Next in coach flow); untested for 480 px.
