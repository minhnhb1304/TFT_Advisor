# EN readability findings (rule -> source -> numbers). Scope: layout/type/density only.

## Type scale (desktop, px)
- Carbon productive: body-compact 14/18 w400; label/helper 12/16 w400 (+0.32 tracking); heading-compact 14/18 w600, 16/22 w600; body 14/20. https://carbondesignsystem.com/elements/typography/type-sets/
- Fluent 2 web: Caption2 10/14, Caption1 12/16, Body1 14/20, Subtitle2 16/22 w600, Title3 24/32 w600. https://fluent2.microsoft.design/typography
- Atlassian: Body 14/20, Body small 12/16, Body L 16/24, Heading XXS 12/16 bold; line-height ratio 1.33-1.5. https://atlassian.design/foundations/typography
- Material 3: body-medium 14/20, label-medium 12/16 (medium weight), label-large 14/20. (search snippet, developer.android.com/m3)
- Apple macOS (snippet; unverified primary): Body 14/19, Callout 13/18, Subhead/Footnote 12/16, Caption 11/13. https://developer.apple.com/design/human-interface-guidelines/typography
- Consensus: floor 12px (labels), main 14px, emphasis 16px; 10-11px only for non-essential caption. Line-height 1.33 (12px) to 1.43 (14px); 1.5 only for multi-line prose 16px.
- Big numbers/score: 20-28px (Carbon heading-03/04: 20/28, 28/36).

## Weights / colors
- Atlassian: 3 weights (regular, medium, bold "sparingly"); Carbon: 400 + 600 (300 only >=42px).
- Dashboard heuristic "1 font, 2 weights, 4 sizes" (secondary: https://playfairdata.com/applying-gestalt-principles-to-dashboard-design/).
- => Recommend 2 weights (400/600), 4 sizes (12/14/16/22-ish), text colors: 3 levels (primary, secondary, disabled) + semantic band colors only for data.

## Spacing scale
- Carbon 2x grid: 8px unit; 8/16/24/32/48; padding 16. https://carbondesignsystem.com/elements/2x-grid/overview/
- Atlassian tokens: 2,4,6,8,12,16,20,24,32,40,48. Related items 0-24px apart; unrelated sections 32-80px (proximity = relatedness). https://atlassian.design/foundations/spacing
- => For 430-600px column: 4 (icon-label), 8 (within group), 12 (between rows/cards), 16 (panel padding / between sections). Skip 32+ in a side panel.

## Density
- Carbon data-table row heights: xs 24, sm 32, md 40 (default), lg 48, xl 64; toolbar height matches row height. https://carbondesignsystem.com/components/data-table/style
- Pick 32-40px rows for card rows/list items at 1080p; 24 only for read-only metadata.
- WCAG 2.5.8: clickable targets >= 24x24 px (mouse incl.); spacing exception if 24px circles do not overlap. 44px = enhanced (2.5.5). https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html -> buttons (Giai thich/Tiep), tabs, timeline markers: min 24, prefer 28-32 height.
- Dashboard dense-data layout hint: 70/30 split (secondary source, weak) -> our 65/35 is fine.

## Line length
- 50-75 chars/line optimal; WCAG 1.4.8 max 80; <40 too short (eye travels back, skips words). https://baymard.com/blog/line-length-readability
- Calc: Segoe UI 14px avg ~7px/char => 430px column minus 32px padding = ~57 chars; 600px => ~80. So one-line verdict at 14px fits ~55 chars; cap at ~60-70 chars, elide/wrap to 2 lines max. At 12px (~6px/char): ~65 chars.

## Secondary info
- NN/g progressive disclosure: max 2 levels; hide rare/advanced; clear "information scent" on the trigger. https://www.nngroup.com/articles/progressive-disclosure/
- NN/g tooltips: supplementary only; never essential info; must work on keyboard focus too; label all unlabeled icons. https://www.nngroup.com/articles/tooltip-guidelines/
- => Our tabs (Ket luan / Chi tiet diem / Toan van) = level 1; expand/"Giai thich" = level 2; stop there. Tooltips only for glyph meanings, never for scores.

## Numbers
- tabular-nums: equal digit widths so columns align; apply to the number only, not surrounding words; needs font support (check Segoe UI/Inter has `tnum`). https://developer.mozilla.org/en-US/docs/Web/CSS/font-variant-numeric ; https://shopify.dev/docs/api/app-home/latest/web-components/typography-and-content/number
- Qt: QFont has no tnum switch in PyQt6 directly except QFont.setFeature (Qt 6.7+) or choose a font with default tabular digits (Segoe UI digits are tabular by default; Consolas/Cascadia Mono fallback). [my inference, verify]
- Right-align numbers, fixed decimals (e.g. 0.00), unit/label in 12px secondary color.

## Teardown evidence (game review tools)
- chess.com Game Review redesign complaints: eval graph disappears when viewing moves; move list became horizontal scroll (~5 visible); two-column move list lost; graph and list fragmented; no "current position" marker on graph; mobile commentary box covers eval bar. https://www.chess.com/forum/view/site-feedback/detailed-critique-of-new-game-review-110227953 ; https://www.chess.com/forum/view/site-feedback/new-review-presentation-is-awfull
- Lessons: keep timeline visible across all tabs; keep a current-position cursor on it; commentary must not occlude data; don't hide the overview behind a tab. Our timeline is already outside tabs - keep it so.
- Leetify/Scope.gg/Mobalytics/lichess/trading terminals: NO usable design teardown found (only marketing). Do not cite them.

## Actionable summary for the PyQt panel
1. Fonts: 4 sizes 12/14/16/22; weights 400+600 only. Verdict bubble 16/600 (<=2 lines, ~55 chars/line), body 14/400, labels/captions 12/400 secondary color.
2. Spacing tokens 4/8/12/16; panel padding 16; card gap 8-12; card inner padding 8-12; no 32+.
3. Row/button heights 28-32 (min 24); tab height 32.
4. Group by proximity, not borders: flat sections with 12-16 gap beat nested cards; use card fill only for the selectable card rows.
5. Numbers: right-aligned, tabular, fixed decimals, 14px/600 value + 12px label.
6. Max 2 disclosure levels; tooltips only supplementary.
7. Timeline + state strip always visible; cursor on timeline.

## Unresolved
- Apple/M3 values from snippets, not fetched primary pages. Fluent spacing ramp not verified.
- No quantitative study on side-panel density vs comprehension found (only design-system conventions). Treat numbers as convention, not measured optimum.
- Min-size 12px at 1920x1080 with DPI scaling 125-150% on Windows: not researched.
