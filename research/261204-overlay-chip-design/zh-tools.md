# ZH tools: augment tier/tag UI (2 iterations, ZH only)

## Verdict: weak evidence. No CN TFT overlay with tiered/tagged augment chips found.
Net/geo limits: datatft.cn DNS fail; 3dmgame timeout; tftcn.com SSL fail. Not verified: WeGame 云顶助手, 小黑盒, 金铲铲助手, 云顶情报站, datatft, 15173.

## Findings
| # | Finding | Status |
|---|---|---|
| 1 | 掌盟 official TFT site (lol.qq.com/tft, Set19 v16.23) lineup list: tier = gold diamond badge with letter SS/S/A/B/C; SS and S look identical gold (letters distinguish). Filter bar: 全部/SS/S/A/B/C as neutral outlined buttons; selected = gold outline | verified (screenshot) |
| 2 | Same site's 强化 page: plain table (icon, name, description), 3 rarity tabs (一/二/三级强化符文). NO tier, NO tags, NO color coding. Rarity is only icon ring tint (purple-ish) | verified |
| 3 | Same site: lineup "tag" pills (高手进阶 / 新手推荐) = small neutral outlined/dim-filled rectangles, no hue; trait icons are circles. Tier is the only strong accent | verified (screenshot) |
| 4 | 国服大数据 (augment stats) page empty for Set19 ("暂未开放") | verified |
| 5 | CN text tier lists (18183 S14, 17173) use plain S/A letters grouped by rarity (白银/黄金/棱彩); 17173 uses 红榜/黑榜 (good/bad list). No category tags, no colors in text | verified via fetch (text only, styling unseen) |
| 6 | Official in-game 智能助手 (海克斯大乱斗 = LoL ARAM Mayhem, NOT TFT): highlights "质变" augments; 3 modes: full guidance / simplified (only highlight key augments, less text) / off; per-popup "don't show again". Anti-clutter by mode switch, not by color | verified (news.qq.com text); not TFT |
| 7 | No CN user comments on chip clutter/readability found | gap |
| 8 | CN terms 速9/速8/赌狗/D牌 appear as strategy text, not found as UI tags in any tool seen | gap |

## Takeaways (inferred)
- CN official tool matches Blitz pattern: ONE strong accent (tier badge), everything else neutral outlined.
- Single-color tier badge shared by SS+S: letter does the work, not hue (inferred from 1).
- Clutter solved by density modes (simplified: highlight-only) -> consider "compact" mode (inferred from 6).

## Screenshots
C:\Users\ASUS\AppData\Local\Temp\claude\D--workspace-TFT-Agent\4e72be94-06cd-4117-b617-0619756e9756\scratchpad\research\zh\
- datatft-home.png (failed/none), tft-aug.png (lineup list), tft-aug-page.png (强化 table), tft-bigdata.png (empty)

## Sources
- https://lol.qq.com/tft/#/index , #/hex , #/rank/list
- https://news.qq.com/rain/a/20260626A02DSI00
- https://m.18183.com/gonglue/202505/iqvf1qa0.html
- https://news.17173.com/content/05082024/154201219.shtml

## Unresolved
- Real overlay look (WeGame/小黑盒 apps need desktop/mobile app capture; web unreachable here)
- datatft.cn styling (blocked)
