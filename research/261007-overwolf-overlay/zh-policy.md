# ZH Policy Notes - Riot / Vanguard vs Overwolf Overlay

> Raw notes, 2026-10-07. Language: Chinese (Simplified + Traditional). 6 iterations.
> Scope: Riot + Vanguard policy only. Quotes came through a summarising fetcher -
> treat wording as near-verbatim, re-fetch before citing in the thesis.
> `gh` CLI not installed on this machine - GitHub phase skipped (one repo read via web).

## Bottom line

- ZH adds **history and community practice**, not policy text. No Chinese source quotes Riot's
  TFT developer policy or Overwolf's compliance page. Policy verdicts must come from EN.
- One real correction for the repo: `vanguard-risk.md` says the "augment win rates banned"
  claim is stale (Set 9 / 2023). ZH sources show a **second removal in Nov 2024 (Set 13)** -
  from match history, API and stat sites. Current Set 18 state not confirmed in ZH.
- Zero ZH reports of a ban/block for a passive overlay or screen reading. Every ban
  discussion is about input automation or LCU API misuse. Still absence of evidence.

## Augment data history

| When | What | Source | Stale? |
|---|---|---|---|
| Set 9 (2023) | API rules: no Legend data at all; specific augment stats blocked for the first month. Mort: stats "hurt players' learning" | [掌盟/NGA](https://mlol.qt.qq.com/go/mlol_news/varcache_article?docid=17486511600278804286&gameid=245) | Yes (~3 y) |
| 2024-11-14 | "為了遊戲的健康和競技公平，他們要再次移除增幅裝置的數據" - from match history and data sites. PBE players could not even see own past augments | [巴哈 snA=1306](https://forum.gamer.com.tw/C.php?bsn=38053&snA=1306) | Yes (23 mo) |
| 2024-11-15 | Set 13 (live 2024-11-20): augment records removed from end-of-game, match history, API, stat sites. Reasons: players chase "conclusions"; regional data-access inequity. Permanence not stated | [udn](https://game.udn.com/game/story/122089/8361951) | Yes (23 mo) |
| 2026-07-28 | Riot DevRel: LoL **Classic mode** data "不得以任何形式彙整或向使用者顯示", no API. Commenter links it to the augment precedent | [PTT](https://www.ptt.cc/bbs/LoL/M.1785268755.A.D00.html) | Current |
| Set 18 (now) | ZH data sites (datatft, MaomiTFT) advertise S18 "强化符文排名" - **search snippets only, not fetched** | - | Unverified |

Reading: Riot's direction over 3 years is tighter, not looser, on aggregated stats. The repo
already crawls datatft augment data, so data exists somewhere - but whether it is
API-sourced and Riot-sanctioned in Set 18 is **open**.

## What apps show in-game (community evidence)

| Date | Observation | Source |
|---|---|---|
| 2024-11/12 | User of a "Best TFT" plugin: comp win rate stopped showing in-game, "海克斯勝率" still shows - i.e. **after** the Set 13 removal | [巴哈 snA=1309](https://forum.gamer.com.tw/C.php?bsn=38053&snA=1309) |
| 2024-12-31 | User asks how to enable MetaTFT in-game augment win rate. Reply: "那個是別人評的分數 只能參考用" - a rating/tier, not a raw win rate | [巴哈 snA=1471](https://forum.gamer.com.tw/C.php?bsn=38053&snA=1471) |
| 2025-04-30 | MetaTFT silently dropped a per-champion comps view | [巴哈 snA=1789](https://m.gamer.com.tw/forum/C.php?bpage=1&bsn=38053&ltype=&snA=1789) |
| 2025-03-11 | CN server: first-party WeGame TFT assistant, F2 in-game overlay with "阵容推荐". Augment content not described | [游侠](https://gl.ali213.net/html/2025-3/1630901.html) |

Hypothesis (not proven): apps replaced raw augment win rates with curated ratings/tiers.
That would reconcile "MetaTFT advertises augment stats" with "Overwolf says no augment data".
All four rows are >12 months old or CN-server-only - weak for Set 18.

## Vanguard / anti-cheat vs vision tools

| Claim | Evidence | Caveat |
|---|---|---|
| Vision-only TFT bot: community says ban risk = behaviour analytics + LCU API misuse ("这 Api 是给客户端用的") + periodic sweeps. Nobody names screen capture as a vector | [V2EX 2026-01-19](https://v2ex.com/t/1186873) | CN server = ACE, not Vanguard. Tool automates input |
| Largest ZH vision tool (737 stars, Electron, "纯视觉识别，不读取内存") is CN-only ("暂不支持外服"), down since S18: "十月份更新适配云顶最新架构S18，目前暂不可用" | [WJZ-P/TFT-Hextech-Helper](https://github.com/WJZ-P/TFT-Hextech-Helper) | Confirms Unreal migration broke vision templates; author waits for standalone client |
| "Vanguard不會偵測AHK戰棋腳本" + "使用腳本有封鎖帳號之風險" | [巴哈 creation 5883679](https://home.gamer.com.tw/artwork.php?sn=5883679), 2024-02..09 | Stale; input automation, single author |
| TW Vanguard megathread: blocks come from macros/scripts, keyboard-mouse drivers, virtual audio mixers. No overlay / Overwolf / capture ban report | [巴哈 snA=698789](https://forum.gamer.com.tw/C.php?bsn=17532&snA=698789) | Absence of evidence |
| Overwolf zh-Hant platform terms: "您對您電腦系統的安全和您賬戶上的所有活動負全責"; platform "現狀" as-is; no affiliation with third-party apps. **No clause on screen capture or publisher bans** | [legal.overwolf.com](https://legal.overwolf.com/zh-Hant/docs/overwolf/platform/platform-terms-of-use/) | Date not shown |

## Standalone client timing

| Fact | Source |
|---|---|
| Standalone PC client 2026-10-09 (TW reports 10-10), 4th patch of Set 18 | [腾讯新闻 2026-06-13](https://news.qq.com/rain/a/20260613A08PUZ00), [Ludens 2026-06-15](https://www.ludens.com.tw/tft-unreal-engine-standalone-client-release/) |
| Mortdog announced departure before the standalone launch | [17173 2026-07-09](https://news.17173.com/content/07092026/113229093.shtml) |
| None of these mention Vanguard, third-party apps, overlays or API impact | same |
| Date conflict: these say Set 18 starts 08-12/13; `prior-art.md` says patch 18.1 shipped 08-26 | check |

## Not found in ZH

- Riot's TFT third-party policy text (real-time recommendation, "dictate decisions") in Chinese.
- Overwolf TFT compliance rules, or whether Overwolf apps may capture the screen.
- Any Riot/Overwolf distinction between CV-based and GEP-based apps.
- Any Vanguard ban/block of an Overwolf overlay or a custom topmost transparent window.
- Whether augment data is back in the Riot API for Set 18.
- Post-standalone-client status of MetaTFT/Overwolf (client not launched yet).
- Consequences for developers of small non-commercial tools.
- Failed fetches: 知乎 652732409 (403), 电鸭 overlay post (login wall), lol.qq.com 15.1 notes (reset).

## Related

- [Ban risk and Riot policy](../vanguard-risk.md)
- [Vanguard detection surface](../vanguard/detection-surface.md)
- [Prior art and overlay UI](../prior-art.md)
- [Set 18 status and data sources](../set-data.md)
