# zh-sources (3 iterations, Chinese-only search)
Verified = fetched. Unverified = snippet only.

| site | url pattern | past versions | fields | notes |
|---|---|---|---|---|
| 3DM ol.3dmgame.com | /gl/<id>.html "云顶之弈X.Y强化符文调整一览" (e.g. 17.6: /gl/344842.html, 16.6: /gl/333674.html, 15.2: /gl/314655.html) | YES for old sets (articles indexed). 18.4 BUG fix page found: /gl/355195.html (2026-10-09). No 18.3/18.4 augment article found via search | augment before/after text+numbers (in 15-17 articles) | 18.4 page = bugfix only, no augment list. Need to browse 3DM TFT tag list for 18.x |
| 17173 news.17173.com | /content/MMDDYYYY/<id>.shtml (e.g. 16.3: /content/01212026/220940651.shtml) | per-patch official-announcement reposts; 18.x not found in search | full official augment changes (text) | Verified 16.3 includes augment section w/ numbers. Try 17173 官方公告 list for 09/2026-11/2026 |
| op.gg (zh-cn) | /zh-cn/tft/buff-and-nerf?version=18.3 | page HAS version selector (历史版本) + 强化符文 section, old/new values | before/after values, 加强/削弱 label | WebFetch returned 19.2 regardless of ?version (fetcher cache/JS) -> verify in real browser. Snippet shows ?version=18.3, 18.4, 18.5 URLs indexed (ja/da/no/ar/ru) = strong candidate. Patch deltas only, no placement stats |
| blitz.gg zh-CN | /zh-CN/tft/set18/stats/augments ; /tierlist/{champions,items} | snippet: set17 augments page supports patch + rank filter; set18 stats/augments 403 to WebFetch | avg placement, pick rate, tier | Snippet-level only; needs browser. Live data likely current patch only unless selector |
| datatft.com (云顶大数据) | root only | unknown - SPA, fetch returned title only | n/a | Needs real browser (playwriter). Not verified |
| metabot.gg zh_CN | /zh_CN/TFT/unit/<id>/overview ; augments path guessed 404 | unknown | avg place, top4, pick, N matches, "last updated" | Has set-specific pages (set16/17 seen); augment URL not found |
| seemeta.com zh | /zh/tft/set-18 ; /zh/tft/pbe/patch-notes | no selector seen; shows 19.2 | patch diffs incl 增幅裝置 | Current patch only; useless for 18.3-18.5 |
| liquipedia | liquipedia.net/tft/Patch_TFT18.3 | YES per-patch pages | patch notes (EN, not zh) | Out of language scope but per-patch archive; 18.3 = 2026-09-23 |
| blitz articles | blitz.gg/tft/articles/tft-patch-18-3-notes | YES | EN notes | out of scope lang |
| 官方 lol.qq.com / 金铲铲 | not located via search | - | - | search never surfaced official 18.x zh page |
| game.xiaomi.com | /viewpoint/1378636978_1791974121816_100 | - | - | 金铲铲 (mobile) 18.4, 2026-10-15: no augment names listed |
| gamersky | /handbook/202606/2155652.shtml | - | - | June 2026 LoL Hextech Mayhem (大乱斗), NOT TFT. Ignore |

## Dates found
- 18.3 = 2026-09-23 (intl, liquipedia). Content: nerf Wisp must-buys, buff skipped Combat augments (snippet, EN-derived).
- 18.4: 3DM bugfix page dated 2026-10-09; 金铲铲 18.4 = 10-15. 18.4 is trait/1-2 cost change patch, few augment changes.
- Current is 19.2 (2026-12-15), so "latest" pages on all sites now show Set 19.

## Client difference
金铲铲之战 = separate mobile client, own patch dates (18.4 on 10-15 vs PC 10-09 bugfix), own modes (恭喜发财). Not same cadence; don't mix articles.

## Unresolved
- No zh page found with 18.3/18.4/18.5 augment tier or stats.
- op.gg ?version=18.x needs browser verification (best lead; gives per-patch augment diffs, and chain diffs reconstruct text).
- datatft/blitz past-patch selector unverified (JS/403).
- web.archive.org snapshots of datatft/blitz set18 augments pages not tried.
- Official lol.qq.com 版本公告 18.3-18.5 URLs not found.
