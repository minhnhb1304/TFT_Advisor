# RU - Overwolf game data and client support (raw notes)

Scope: TFT GEP data, standalone-client support, overlay-only feasibility. Russian queries/sources only.
Date: 2026-10-07. 6 iterations, 17 searches, 11 fetches. `gh` CLI not installed -> no GitHub pass.

**Caveat:** all quotes came through WebFetch's summarizer model, not raw HTML. Re-open the page before citing in the thesis.

## Yield

Russian has **no developer-level content on Overwolf GEP for TFT** (no Habr/DTF/4PDA/VK article, no outage reports,
no statement on the standalone client). Unique value = Riot's own ru-ru pages, which carry two hard facts below.

## Findings

| # | Claim | Source | Date | Conf |
|---|-------|--------|------|------|
| 1 | Riot blocks game-memory access by default for unknown third-party apps from 2026-10-06, all titles incl. TFT | [Riot support ru-ru](https://support.riotgames.com/ru-ru/riot/performance/game-memory-access-removed-for-third-party-apps) | 2026-09-29 | high |
| 2 | Known/approved tools get a grace period to April 2027, then must be on official APIs only | same | 2026-09-29 | high |
| 3 | Same page says nothing about Overwolf, about overlays that do not read memory, or about the standalone TFT client | same | 2026-09-29 | high (absence) |
| 4 | Riot ru-ru news FAQ: Set 18 PBE from 14 July, standalone PC client "9 октября" | [TFT ru-ru news](https://teamfighttactics.leagueoflegends.com/ru-ru/news/game-updates/faq-tft-unreal-migration) | unknown (~June 2026) | medium |
| 5 | Riot ru-ru support FAQ gives DIFFERENT dates: Set 18 PBE 28 July, new-client PBE 14 Sept, standalone client "3 ноября" | [Riot support ru-ru FAQ](https://support.riotgames.com/ru-ru/tft/client/tft-unreal-engine-migration-faq) | 2026-06-19 | medium |
| 6 | Same support FAQ: install path unchanged for now - downloading LoL installs TFT; client stays on Hextech until the new client ships | same | 2026-06-19 | medium |
| 7 | Neither Riot FAQ mentions third-party apps, overlays, Vanguard, process name or whether TFT stays launchable from the LoL client | both FAQs | June 2026 | high (absence) |
| 8 | RU-language overlay roundup lists data paths as Live Client Data API (2999), LCU API, Overwolf GEP, memory reading (restricted); Blitz and OP.GG Desktop are the non-Overwolf apps with TFT support | [hexgate.app](https://hexgate.app/blog/lol-overlay-without-overwolf/) | 2026-09-16 | low (vendor blog, written before finding 1) |
| 9 | Habr Q&A consensus: reading game memory for an overlay "looks like cheat behaviour"; prefer official data channels | [qna.habr.com/q/1192516](https://qna.habr.com/q/1192516) | ~2022, STALE | low |
| 10 | RU blog: standalone client "around October, a few updates after Set 18 launch" | [tft-boost.net](https://tft-boost.net/blog/tft-revolution-set-18-transitions-the-game-to-unreal-engine-880) | 2026-06-23 | low |

## What this means for the overlay question

| Point | Reasoning | Status |
|-------|-----------|--------|
| GEP is exposed to finding 1 | GEP for Riot titles is widely believed to rely on memory reading; if so it now lives on the grace period to April 2027 | INFERENCE - no Overwolf statement found in RU; needs EN confirmation |
| Our pipeline is outside finding 1 | Screen capture + OCR does not touch game memory | holds by the page's wording; the page is silent on non-memory overlays |
| Overlay injection is a separate question | Finding 1 is about memory access; Overwolf's in-process overlay rendering is not addressed either way | open |
| Standalone-client date is unsettled | 9 Oct (ru news) vs 3 Nov (ru support) vs 7 Oct (EN snippet, tftsense, not fetched) | open - check launcher today |
| Thesis defence (Jan 2027) falls inside the grace period | April 2027 cutoff is after the deadline | holds if Overwolf is an "approved tool" |

## Not found in Russian

- Current TFT GEP field list (board, bench, store, gold, level, round, augments, HP) - only the EN Overwolf doc surfaces.
- GEP outage/reliability reports after patches.
- Whether augment data is withheld in GEP. One search snippet (unfetched Overwolf blog, EN) says augment data
  "is no longer accessible via Riot's or Overwolf's APIs"; not verified here.
- Any Overwolf / MetaTFT / app-developer statement on the standalone Unreal client.
- Game ID for the standalone client (repo fact: 21570 shared with LoL; search snippet confirms "TFT, TFT PBE and LOL share the same Game ID").
- Overlay-only Overwolf app fed by an external process: only EN Overwolf docs surfaced in snippets
  (`overwolf.web` local web server / WebSocket to 127.0.0.1, process-manager plugin). Not fetched - out of language.

## Dead ends

| Source | Result |
|--------|--------|
| rdy.gg/ru TFT Unreal article | HTTP 403 |
| riotgames.com/ru "novyj klient riot" | 2021 unified Riot Client, irrelevant |
| qna.habr.com/q/104381 | Delphi overlay question, 0 answers |
| DTF, 4PDA, cyber.sports.ru, VK | nothing indexed on Overwolf + TFT |

## Unresolved questions

1. Which standalone-client date is right: 9 Oct or 3 Nov? Two Riot ru-ru pages disagree.
2. Is Overwolf on Riot's "known and approved" list, and does GEP for TFT read memory?
3. Does the Unreal client keep game ID 21570 / still get an Overwolf overlay at all?
4. Does the memory-access block affect Overwolf's overlay injection, or only data reads?

## Related

- [../vanguard-risk.md](../vanguard-risk.md)
- [../prior-art.md](../prior-art.md)
- [../set-data.md](../set-data.md)
- [../vanguard/detection-surface.md](../vanguard/detection-surface.md)
