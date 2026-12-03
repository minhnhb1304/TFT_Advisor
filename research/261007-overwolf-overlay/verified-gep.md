# Verified: Game data and client support (Overwolf x TFT)

Adversarial cross-check of EN/ZH/RU findings. Checked 2026-10-07 by raw `curl` of primary pages (not summariser) plus the local Overwolf game list.
Status legend: P = confirmed-primary, S = confirmed-secondary, X = contradicted, U = unverifiable, ST = stale.

## Verdict

| Question | Answer | Status |
|---|---|---|
| GEP for TFT alive today? | Overwolf self-reports all green on 21570 / 28164 / 28162 | P (self-reported, not measured) |
| Augments exposed? | Yes technically (offered + picked, state 1); display forbidden by doc warning | P |
| Overlay injection supported on Unreal TFT exe? | Game list entry 281641, `InjectionDecision=Supported` | P (declared, not tested) |
| Works on STANDALONE client? | Nobody says. No Overwolf statement exists | U |
| Overlay-only app (no GEP) allowed? | Documented as a separate support level + separate manifest fields | P (declared, not tested on TFT) |
| Standalone launch date | Riot contradicts itself: Oct 9 (news) vs Nov 3 (support) | X - unresolved |

## Claim table

| # | Claim | Status | Evidence | Note |
|---|---|---|---|---|
| 1 | Status JSON green for 21570, 28164, 28162; all features state 1 | P | [21570](https://game-events-status.overwolf.com/21570_prod.json), [28164](https://game-events-status.overwolf.com/28164_prod.json), [28162](https://game-events-status.overwolf.com/28162_prod.json) | Last-Modified 2026-10-07. Green = Overwolf's own flag, not proof events arrive |
| 2 | Repo's `215701 = TFT PBE` is dead | P | [215701](https://game-events-status.overwolf.com/215701_prod.json) | state 3, Last-Modified 2026-08-12. Doc now says PBE = 28162 |
| 3 | **21570 is NOT an overlay game ID** | P | local `%LOCALAPPDATA%\Overwolf\GamesList.8963648.xml` ([remote](http://gamelist.overwolf.com/gz.0.294.3/GamesList.8963648.xml.gz), 2026-09-16) | In the game list ID 215701 = "Tom Clancy's The Division 2". 21570 is a status-lookup pseudo-ID only. Overlay class for TFT = **28164** (PBE 28162). EN finding blurred this |
| 4 | Info/event surface: me{gold,xp,health,rank,summoner_name}, match_info{round_type,...}, roster, store{shop_pieces}, board, bench, carousel, augments, match_stats; events round/battle/match start+end, picked_item, shop_visible | P | [TFT doc](https://dev.overwolf.com/ow-native/live-game-data-gep/supported-games/teamfight-tactics/) | No level key (xp only), no reroll-count, no augment-reroll-button state |
| 5 | Doc has Set 18 samples (`DA_18_Varus`) | P | same | ZH said "page mentions no Set 18" - wrong (summariser artefact) |
| 6 | Augments: offered since GEP 197.1, picked since 222.0; warning "DO NOT include augment data support" still present | P | same | In 21570/28164 status JSON the keys sit under feature `me` (`augments`, `picked_augment`); in 28162 under feature `augments`. Doc/JSON naming mismatch |
| 7 | GEP 311.0.0 "TFT PBE - Added support for TFT set 18 events and UE5" | P | [changelog](https://dev.overwolf.com/ow-native/getting-started/changelog/ow-changelog/) | Verbatim |
| 8 | "At Set 18 launch board/bench/picked_augment were disabled" | X (partly) | same, v312.0.1 / 312.0.2 | The "temporarily disabled" line sits under **TFT Set 17**, not Set 18. Set 18 line just says "Fixed events". Fixed one release later |
| 9 | 309.2.0 "Restored game events" for Valorant, LOL, TFT, 2XKO | P | same | Riot-wide outage happened; duration not stated |
| 10 | TFT gets a fix line in almost every GEP release | P | same | ~150 TFT entries; latest 315.0.1 has both "TFT Set 17" and "TFT Set 18" |
| 11 | Unreal TFT entry: ID 281641, `TFTClient-Win64-Shipping.exe`, launcher `LeagueClient.exe`, D3D11/D3D12, Supported, `OOPOElevated=True` | P | local game list | Launcher field is the only League coupling. List is 3 weeks old; newer may exist |
| 12 | TFT-queue detection goes through LoL Launcher 10902 `lobby_info.queueID` (1090/1100/1130) | P | TFT doc | Breaks if lobby leaves LeagueClient. No migration note in doc |
| 13 | Riot support FAQ: dedicated client "November 3rd", client PBE "September 14th", "Until then, the client remains Hextech" | P | [Riot support](https://support.riotgames.com/en-us/tft/client/tft-unreal-engine-migration-faq) | Raw HTML. No "October" anywhere on page |
| 14 | Riot news FAQ: "four patches later on October 9th" | P | [Riot news](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/faq-tft-unreal-migration/) | Raw HTML, still unedited |
| 15 | Repo fact "standalone launches ~2026-10-09" | ST | 13 vs 14 | One of two official dates. No delay announcement found. "Oct 7" (tftsense) not verified |
| 16 | Riot blocks game-memory access for unknown apps from 2026-10-06, all titles incl. TFT; grace to April 2027 for "known and currently approved tools" | P | [Riot support](https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps) | EN page matches RU. Overwolf not named. "This change does not result in bans by itself" |
| 17 | RU: "block targets memory reads, overlay-only is untouched" | U | same | Too soft. Text says apps that "read from **or write to** game memory ... trackers, **overlays**, or mods". An injected overlay is arguably in scope. Riot: "we don't want to promise that any specific application will remain functional" |
| 18 | Overwolf GEP reads game memory / Overwolf is on the approved list | U | - | No source. Status still green one day after the block is weak evidence only |
| 19 | Overlay-only app is a documented configuration | P | [games-ids](https://dev.overwolf.com/ow-native/guides/dev-tools/games-ids), [manifest](https://dev.overwolf.com/ow-native/reference/manifest/manifest-json/) | "Overlay support" vs "Game events support" are distinct; `game_targeting` and `game_events` are separate manifest fields |
| 20 | ow-electron: `registerGames(gameIds: number[])`, `forceOOPO` | X (detail) | [IOverwolfOverlayApi](https://dev.overwolf.com/ow-electron/reference/Overwolf-electron-APIs/overlay/interfaces/IOverwolfOverlayApi/) | Signature is `registerGames(filter: GamesFilter)`; `requestGameInjection(classId)` confirmed; `forceOOPO` not on this page |
| 21 | No Overwolf statement on standalone TFT client | U (absence) | changelog to 315.0.1; blog Aug-Oct changelog URLs 404 | Forum/Discord not searchable. Absence, not denial |
| 22 | MetaTFT shows live augment stats despite warning | U | - | No primary source opened by anyone. PTT 2023 thread is ST |
| 23 | wbLoki/tft-coach-overwolf, CN vision tools | S | GitHub READMEs | Weak; not evidence anything works |

## Contradictions

| Between | Resolution |
|---|---|
| Riot news (Oct 9) vs Riot support (Nov 3) | Both live today. Unresolved. Plan for both |
| EN "Set 18 keys disabled at launch" vs changelog | Changelog attributes it to Set 17 line |
| ZH "doc has no Set 18" vs EN "DA_18_* samples" | EN right |
| Repo "TFT game ID 21570" vs game list | 21570 = status ID; overlay/targeting ID = 28164 |
| Overwolf augment warning vs status JSON `published:true` | Exposed by platform, forbidden by policy text |

## Still unknown

- Exe name, launcher and window class of the standalone client; whether entry 281641 still matches.
- Whether Overwolf injection survives the Oct 6 memory block, now and after April 2027.
- Whether an unapproved dev-mode app can inject into TFT under Vanguard at all.
- Whether augment keys really arrive on patch 18.x (irrelevant if CV stays the data source).

## One-day spike that settles it

| Step | Pass criterion |
|---|---|
| 1. Overwolf dev app, `game_targeting` = [28164], NO `game_events`, one transparent window | Window draws over a live TFT match today (post Oct 6) |
| 2. Feed it from Python over `ws://127.0.0.1` | Advice text updates in-game |
| 3. Repeat on PBE (28162) with the standalone client build | Overwolf detects game + injects; note exe/launcher from Task Manager |
| 4. Read Overwolf log for `game-launched` / injection error | No Vanguard block, no injection error |

Fail on step 1 or 3 = Overwolf overlay is not viable before the deadline; keep the Python topmost-window overlay.

## Related

- [zh-gep.md](zh-gep.md), [ru-gep.md](ru-gep.md)
- [en-platform.md](en-platform.md), [ru-platform.md](ru-platform.md)
- [en-policy.md](en-policy.md), [ru-policy.md](ru-policy.md)
- [../vanguard-risk.md](../vanguard-risk.md), [../prior-art.md](../prior-art.md)
