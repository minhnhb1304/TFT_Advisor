# ZH recheck: TFT augment tools / data / policy (as of 2026-12-12)
Iterations: 3 (9 searches, 9 fetches). Terminology: CN TFT augment = 强化符文; "海克斯" in CN web mostly = LoL ARAM/大乱斗 or 金铲铲 -> noisy.

## (a) Tools
| Claim | Source | Date | Conf |
|---|---|---|---|
| OP.GG Desktop overlay lists "强化符文信息": avg placement, win rate (吃鸡率), top4, count per augment; also augment tier fitting current champion. Shows stats/tiers = advice-like, during game | https://op.gg/desktop/sc/overlays | undated, live 2026 | med (page doesn't say 国服 supported) |
| OP.GG changelog: TFT items 2025-05-23, "TFT ready for Set 18" 2026-08-27. "Augment ARAM overlay" 2026-06-08 is LoL ARAM, NOT TFT | https://op.gg/desktop/sc/patch-notes | 2026 | med |
| 云顶攻略助手 (iOS app): comp recommendation from your board/items, augment/champion/item data+grades, 外服 match history. Lookup/guide, not live screen overlay | https://apps.apple.com/cn/app/id1554801875 | undated | med |
| Blitz.gg zh-CN has TFT set17 augment stats page (fetch 403, only seen in search) | https://blitz.gg/zh-CN/tft/set17/stats/augments | 2026 | low |
| tft-hextech-helper (GitHub, wjz-p): OCR+template-matching auto-play bot, listed on ecosyste.ms; user claims no ban after 2 days | https://awesome.ecosyste.ms/projects/github.com%2Fwjz-p%2Ftft-hextech-helper ; https://www.v2ex.com/t/1186873 | 2025-01-19 | med (anecdote) |
| V2EX thread: OCR+template TFT auto-AFK using official LCU API for queue; commenter says "必定封号", no evidence, no official quote | https://www.v2ex.com/t/1186873 | 2025-01-19 | low |
| NOT FOUND: any 掌上英雄联盟/WeGame 助手 feature recommending augment picks live in 国服. Search returned nothing. | - | - | low (absence) |
| Game-state method: OP.GG overlay is Overwolf-based (Overwolf GEP / game events, not stated on page); for 国服 unknown. Not verified. | https://opgg.overwolf.com/ (seen in results only) | - | low |

## (b) Augment data after removal
| Claim | Source | Date | Conf |
|---|---|---|---|
| Riot API policy change removed per-stage augment (and Legend) win-rate data from third-party access, patch 13.12. Riot still allows "best comps, positioning, augment/item recommendations". NOTE: this is patch 13.12 (~June 2023), not Nov 2024 / Set 13 - premise in brief may be off. Fetch of dotesports 403, from search snippet. | https://dotesports.com/tft/news/riot-shuts-down-unhealthy-win-rate-data-through-updated-api-policy-in-tft-patch-13-12 | 2023 (stale) | med |
| Despite that, third parties (OP.GG overlay, Blitz set17) show augment avg placement/top4 in 2026 -> data exists on third-party side. Whether it came back to OFFICIAL match records/API: NOT FOUND in any ZH source. | op.gg overlays + blitz URLs above | 2026 | low-med |
| No Tencent/国服 official statement on augment data in match history found (17173 patch 16.3 notice has nothing on it) | https://news.17173.com/content/01212026/220940651.shtml | 2026-01-21 | med |

## (c) Policy on real-time advice / screen reading
| Claim | Source | Date | Conf |
|---|---|---|---|
| Riot "Stance on Third Party Applications": prohibits exposing hidden info, automation, "real-time in-game advice (drawing conclusions for you during gameplay)", altered FOV. Overlays/screen reading not explicitly addressed. TFT specifics -> developer.riotgames.com/docs/tft | https://support.riotgames.com/zh-my/riot/events/third-party-applications | 2025-02-10 | high (page read) |
| Riot: from 2026-10-06 blocks unknown third-party apps from reading game memory in LoL/TFT/Valorant; approved tools grace until 2027-04 to move to official APIs. Article notes many tools don't read memory -> screen-reading not covered. Global (zh-tw) page, applicability to Tencent 国服 not stated | https://support.riotgames.com/zh-tw/riot/performance/game-memory-access-removed-for-third-party-apps | 2026 | high for text, low for 国服 |
| Tencent 三角洲行动 (not TFT) statement: AI/screen-capture cheats detectable by model-runtime + abnormal mouse input; "renaming software != new cheat"; 163,248 AI-aim bans by 2026-05-31. Shows Tencent security treats screen-recognition CHEATS (aim/automation) as bannable; precedent only, different game, no mention of advice overlays | https://www.ithome.com/0/961/107.htm | 2026-06-05/07 | high for text, low transferability |
| Tencent 游戏安全中心 LoL: zero tolerance, bans up to 3 yrs for 自动连招/躲技能/无限视距; anti-cheat pre-launch mode blocks incompatible programs | https://news.17173.com/content/12152024/230906266.shtml (search snippet) | 2024-12 | med |
| NOT FOUND: any Riot/Tencent statement naming TFT augment-advice overlays or 屏幕识别 advice tools as banned or allowed. | - | - | - |

## Bottom line for thesis
- Read-only screen-reading advice is in a gray zone: Riot's stance bans "real-time in-game advice" in principle (2025-02 page) yet OP.GG ships augment stats overlays; no explicit ban on screen-reading found; Tencent bans automation/aim cheats incl. screen-capture ones.
- Safe wording: "no explicit statement found as of 2026-12; risk stays with publisher interpretation."
## Unresolved
- Does OP.GG overlay work on 国服 (Tencent client)? Which game-state source?
- Did augment win-rate data return to official API after 13.12? (check developer.riotgames.com/docs/tft directly; EN agent)
- Set 13 / Nov 2024 premise: verify what was removed (13.12 in 2023 vs Set 13 launch).
- 掌上英雄联盟/WeGame 助手 TFT features: no ZH source surfaced; needs app inspection.
