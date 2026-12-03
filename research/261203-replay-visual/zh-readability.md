# ZH readability findings (rule -> evidence -> numbers)
Scope: layout/typography/density only. 4 iterations, ~10 searches, 6 fetches.

| # | Rule | Numbers | Source |
|---|------|---------|--------|
| 1 | Base text 14px (raised from 12 for desktop monitors), line-height 22 | scale 12/14/16/20/24...; use only 3-5 sizes per system | https://ant.design/docs/spec/font-cn |
| 2 | Weights: Regular 400 + Medium 500 only (2 max) | 600 only for bold Latin | ant font-cn; https://www.woshipm.com/ucd/1096734.html |
| 3 | Line-height ~1.5x font for CJK; or size+8px | 14->21/22, 12->20 | woshipm 3219875, 1096734 |
| 4 | Tabular numerals for vertical comparison | font-variant-numeric: tabular-nums; right-align numbers, left-align text, no center | ant font-cn; https://juejin.cn/post/6844903441412653070 |
| 5 | Spacing by proximity: 8/16/24 (y=8+8n); related items closer | 4px subgrid inside components | https://ant.design/docs/spec/proximity-cn |
| 6 | Spacing first, divider only as supplement | dividers: horizontal only, no zebra (translated Strom article) | proximity-cn; juejin 6844903441412653070 |
| 7 | Text contrast >=7:1 primary (AAA), >=4.5:1 minimum; secondary text via lower alpha | primary #000 @ 88%, secondary @ 65% | ant font-cn; https://www.woshipm.com/pd/3219875.html |
| 8 | Density tiers = component height | compact 32 / default 40 / cozy 48 (Material-style, not ZH-specific) | search snippet m2.material.io density; unverified fetch |
| 9 | Line length: short text ~30 CJK chars/line, long ~60 | verdict bubble: aim <=30 chars/line | woshipm 1096734 |
| 10 | Mobile refs: iOS caption 11-12, footnote 13, body 17; Material hint 12, body 14, subtitle 16 | min usable = 12px | woshipm 1096734 |
| 11 | Hierarchy via size/color/contrast/spacing/position, not boxes: group in one container, align to lines | - | woshipm 3944201 (snippet only) |

## ZH vs Western differences
- ZH 后台 systems default 14px/22 (1.57); Western (Material/Carbon) often 14/20 (1.43) or 16/24 for body. ZH leans looser line-height because CJK glyphs are dense (1.5-2x claim).
- ZH advice: cap at 3-5 sizes; Ant ships 10 but says use few.
- ZH numeric font suggestions: DIN-style for numbers (woshipm); Ant just says tabular-nums.
- Spacing: Ant 8-step (8/16/24); Arco/Material use 4px subgrid; both OK.

## Gaps (honest)
- No findable public design docs from 野狐/弈客/天天象棋 复盘, 海斗小助手, 掌上英雄联盟, 虎牙/斗鱼 overlays; only feature lists (弈客鹰眼: 胜率图, 选点图, 评分, 吻合度). Zero numbers.
- TDesign, Arco, Semi spec pages not retrieved (search missed); Arco facts only via snippet (4px subgrid, unverified).
- No ZH source on 中越 mixed text; Vietnamese diacritics need taller line-height (my inference, not sourced): use >=1.5.
- Tooltip/折叠 for secondary info: no ZH source with numbers.
- aliyun floating-window article was irrelevant (Android implementation).

## Applicable to PyQt6 replay window (inference)
- Body 14px/22 (Qt: ~10.5pt at 96dpi), caption 12px/18, one title 16px Medium; max 4 sizes.
- Gaps 8/16 inside panels, 24 between groups; separate card rows by spacing, thin divider only between tabs/content.
- Scores in tabular numerals, right-aligned; secondary detail alpha ~65%, primary ~88%.
- Compact density: 32px controls, 40px for primary buttons.
