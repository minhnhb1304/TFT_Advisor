# ZH — Overwolf game data and client support

Scope: Chinese-language sources only (one EN primary doc re-fetched to verify a repo fact). Fetched 2026-10-07.
Verdict: **Chinese web has almost nothing on Overwolf TFT GEP or on Overwolf + standalone client.** Unique yield
is (1) dated ZH confirmation of the standalone timeline incl. PBE, (2) how CN-built TFT tools behave around it.

## Standalone client timeline (ZH sources)

| Fact | Source | Date | Confidence |
|---|---|---|---|
| TFT moves to standalone client from 10-09; until then PC runs under the LoL Hextech launcher | [IT之家](https://www.ithome.com/0/963/838.htm) | 2026-06-13 | high |
| Unreal engine switch landed with Set 18 on 08-12 | [IT之家](https://www.ithome.com/0/963/838.htm) | 2026-06-13 | high |
| PBE already ships the first standalone TFT PC client; "runs as an independent game program", with zh-CN text + voice | [Bilibili 墨白云坊](https://www.bilibili.com/video/BV1qNe76aER2/) | 2026-09-15 | medium (uploader, not Riot) |
| 10-09 client "leaves the LoL launch framework"; no LoL download needed; account data inherited | [TapTap](https://www.taptap.cn/moment/844220050809294815) | 2026-09-02 | medium (community post) |
| Original announcement only said "within several patches after Set 18" | [游民星空](https://www.gamersky.com/news/202606/2156561.shtml) | 2026-06-13 | high |

None of these state the new process name, exe, window class, launcher (Riot Client?) or anti-cheat. **Still unknown.**

## Overwolf TFT GEP (verification of repo fact, EN primary doc)

| Item | Value today | Note |
|---|---|---|
| Game ID | 21570 | unchanged vs repo |
| PBE ID | fetch summary said **28162**; repo says 215701 | **discrepancy — re-check by hand**, summariser may be wrong |
| Info | `me` (gold, xp, health, rank), `match_info` (round_type, battle_state…), `roster`, `board`, `bench`, `carousel`, `store`, `augments` (`me`, `picked_augment`), `match_stats` | augments ARE exposed technically |
| Events | round_start/end, battle_start/end, match_start/end, picked_item, shop_visible | |
| Augment compliance | "DO NOT include augment data support in your apps…" still present | contradiction unresolved |
| Standalone / Unreal / Set 18 | **not mentioned** | no migration notice |

Source: [Overwolf TFT GEP](https://dev.overwolf.com/ow-native/live-game-data-gep/supported-games/teamfight-tactics/) (GEP ver 308.0, page undated).

## Augment data in practice (Traditional-Chinese forums)

| Claim | Source | Date | Flag |
|---|---|---|---|
| User: MetaTFT reads game data but in-game augment winrate not shown; reply: Riot "把海克斯的api關掉不開放" | [巴哈姆特](https://forum.gamer.com.tw/C.php?bsn=38053&snA=1471) | unknown | **stale?** date not recovered |
| MetaTFT / Blitz / TFT Tools apps show augment winrate live in game | [PTT LoL](https://www.ptt.cc/bbs/LoL/M.1681930526.A.57A.html) | 2023-04 | **STALE** (>12 mo) |

So augment display through Overwolf apps has been switched on and off over time. Do not depend on GEP `augments`.

## What CN developers actually build (prior art, no Overwolf)

| Project | Approach | Standalone-client status | Source |
|---|---|---|---|
| WJZ-P/TFT-Hextech-Helper (737 stars, Electron+React, OpenCV.js+Tesseract.js) | pure vision, connects by detecting LoL client; CN server only | "十月份更新适配云顶最新架构S18，目前暂不可用" — **broken on S18, waiting for October** | [GitHub](https://github.com/WJZ-P/TFT-Hextech-Helper) |
| 13882121449/tft-pool-counter (0 stars, 2 commits) | screen pixels read-only + own desktop overlay window; self-classifies as same category as "Overwolf 平台上 MetaTFT / Blitz 等只读辅助插件"; targets Set 18 | n/a | [GitHub](https://github.com/13882121449/tft-pool-counter) |
| V2EX thread on pure-vision AFK bot | repliers: bans come from behaviour analytics + LCU API use, periodic sweeps; "腾讯的游戏，不要碰" | n/a | [V2EX](https://v2ex.com/t/1186873) (01-19, year not shown) |

Takeaways for the thesis:
- A 737-star vision tool went dark on the S18/Unreal change and is waiting for the standalone client — window/process coupling is the real breakage point, same risk as ours.
- CN community builds overlays as plain desktop topmost windows, not Overwolf. No ZH tutorial found on "Overwolf overlay fed by external process".
- V2EX ban talk concerns **input automation + LCU**, not read-only overlays; not evidence against an advisor overlay.

## Not found in Chinese

| Sub-question | Result |
|---|---|
| Overwolf statement on standalone TFT client / support timing | nothing |
| GEP reliability / post-patch outages for TFT | nothing |
| Overlay-only Overwolf app without GEP | nothing (only auto-generated CSDN repo promos; page returned HTTP 521) |
| New process name / window class / launcher / anti-cheat of standalone client | nothing |
| Overwolf on 国服 (Tencent ACE/TP) | nothing retrievable |
| 国服 standalone date | "国服官方暂未发布公告" (search snippet only, not fetched) |

Blocked fetches: news.qq.com (552), zhuanlan.zhihu.com (403), blog.csdn.net (521). `gh` CLI not installed — no GitHub search run.

## Related

- [../prior-art.md](../prior-art.md)
- [../set-data.md](../set-data.md)
- [../vanguard-risk.md](../vanguard-risk.md)
- [../open-questions.md](../open-questions.md)
