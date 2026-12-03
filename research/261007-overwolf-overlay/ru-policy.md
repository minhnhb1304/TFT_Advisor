# RU Policy Notes — Riot and Vanguard

Raw notes, Russian-language pass, 2026-10-07. Scope: Riot / Vanguard policy only. 6 iterations,
~20 searches, 13 fetches. Sources fetched only; nothing argued from snippets unless marked LEAD.

## Yield

Russian **community** (Habr, DTF, 4PDA, cyber.sports.ru, cybersport.ru) = nothing on TFT overlay
policy, Overwolf+Vanguard, or augment-stat bans. Unique value came only from **Riot's ru-ru
localized support pages**, which surfaced one new and current primary source (memory-access block).

## Findings

| # | Claim | Source | Date | Conf |
|---|---|---|---|---|
| 1 | From 2026-10-06 Riot blocks game-memory access by default for all **unknown** third-party apps in LoL, TFT, VALORANT. Known/approved tools: grace period to April 2027, then official API only | [Riot support ru-ru](https://support.riotgames.com/ru-ru/riot/performance/game-memory-access-removed-for-third-party-apps) | 2026-09-29 | high |
| 2 | Same page: change alone causes **no bans** — it only prevents unauthorized tools interacting with the client | same | 2026-09-29 | high |
| 3 | Same page: "many third-party tools do not access game memory"; official API becomes "the only permitted way to obtain game data". Screen capture / CV is **not mentioned** either way | same | 2026-09-29 | high |
| 4 | Same page: Riot "cannot guarantee any specific app keeps working"; devs must migrate, request new API data, or drop features | same | 2026-09-29 | high |
| 5 | Riot's general third-party stance (ru): prohibited = showing deliberately hidden info, acting for the player (bots/scripts), doing in-game calculations for the player. API-built apps = minimal risk. Penalties up to permanent ban + ranked reward revocation | [Riot support ru-ru](https://support.riotgames.com/ru-ru/riot/events/third-party-applications) | 2025-02-10 **STALE >12mo** | medium |
| 6 | Vanguard FAQ (ru): Vanguard required for TFT on PC; can block loading of objects; no list of blocked apps, nothing on overlays or screenshots | [Riot support ru](https://support.riotgames.com/ru/league-of-legends/performance/riot-vanguard-faq-league-of-legends) | 2026-06-02 | high |
| 7 | TFT Unreal migration FAQ (ru + en both fetched): standalone PC client dated **3 November**, not 9 October. Page silent on third-party apps / overlays / Vanguard / API | [ru](https://support.riotgames.com/ru-ru/tft/client/tft-unreal-engine-migration-faq), [en](https://support.riotgames.com/tft/client/tft-unreal-engine-migration-faq) | 2026-06-19 | medium |
| 8 | Riot Client FAQ (ru): "TFT is moving to its own separate client"; until then Riot Client redirects to TFT section of LoL client. No date | [Riot support ru-ru](https://support.riotgames.com/ru-ru/riot/client/riot-client-faq) | 2026-05-27 | high |
| 9 | Habr Q&A, dev folk-wisdom: reading game memory for an overlay "looks very much like cheat behaviour"; log files suggested instead. Nothing on CV | [qna.habr 1192516](https://qna.habr.com/q/1192516) | >3y **STALE** | low |
| 10 | Riot ru 2020 statement "driver does not collect or send any information" still live — already flagged in repo as contradicted by 2024 screenshot admission; do not cite | [riotgames.com/ru](https://www.riotgames.com/ru/news/soobshenie-nashej-sluzhby-bezopasnosti-i-zashity-konfidencial-no) | 2020-05-15 **STALE** | high |

## Key quotes (verbatim, ru)

| # | Quote |
|---|---|
| 1 | "Начиная с 6 октября 2026 года Riot начнет проактивно блокировать доступ к памяти игры по умолчанию для всех неизвестных сторонних приложений во всех своих играх, включая LoL, TFT и VALORANT." |
| 2 | "Это изменение само по себе не приводит к блокировкам – оно лишь предотвращает взаимодействие неавторизованных инструментов с клиентом игры." |
| 3 | "полностью запретить доступ к памяти и перевести все оставшиеся сторонние приложения на официальное API как единственный разрешенный способ получения игровых данных" |
| 3 | "Многие сторонние инструменты не получают доступ к памяти игры" |
| 7 | "Новый отдельный клиент для ПК должен выйти через несколько недель после переноса – 3 ноября." |

## Reading for this project

| Point | Implication |
|---|---|
| Memory block went live **yesterday** (2026-10-06) | Overwolf GEP for LoL/TFT, if memory-based, now lives on a grace period ending April 2027 — after the thesis deadline (2027-01-20), so demo window is probably covered. Whether GEP is memory-based: NOT verified here (other sub-topic) |
| Python CV pipeline reads pixels, not memory | Untouched by this change. Strengthens SPEC decision #5 (CV over GEP), does not weaken it |
| "API is the only permitted way to obtain game data" | Literal reading could be stretched to cover screen-reading. Page does not say so; Riot text targets memory read/write. Ambiguity, not a prohibition |
| "Unknown" vs "known and approved" | A thesis Overwolf app is "unknown" to Riot, but only matters if it touches memory. An Overwolf window used purely as UI shell over a Python backend touches none |
| Client date conflict | Repo context says ~2026-10-09; Riot FAQ (June) says 3 Nov. Sentence is ambiguous in EN ("a few weeks after the migration on November 3rd"); ru dash reads as client = 3 Nov. Needs the client-support sibling to settle |

## Not found in Russian

- Any Russian text of Riot's TFT developer policy (developer.riotgames.com/docs/tft is EN only)
- Any Russian discussion of augment-stat removal (Set 9 or later), or Set 18 state
- Overwolf TFT compliance rules in Russian; Overwolf support `?locale=ru` serves English
- Whether MetaTFT / Blitz / Mobalytics / TFTactics show augment advice in-game now
- Riot or Overwolf position on screen-reading (CV) apps vs GEP apps
- Any ban/block report: Overwolf overlay or custom topmost window under Vanguard
- EyeAuras (ru CV-overlay tool) "Обход обнаружения" page: JS-rendered, body not retrievable

## Leads for other agents (snippet only, NOT fetched — out of language scope)

| Lead | Why it matters |
|---|---|
| Overwolf blog, November developer newsletter: Riot removed augment data from end-of-game + match history in Set 13; devs had to drop augment support (`blog.overwolf.com/developers-november-newsletter-user-reviews/`) | May explain the Overwolf "DO NOT include augment data" text, and challenges `vanguard-risk.md` "REFUTED" row. Verify current Set 18 state in EN |
| Mobalytics landing "GET AUGMENT RECOMMENDATIONS AND COMP GUIDES IN-GAME" (`moba.lol/3PxSdbz`) | Suggests an approved app ships in-game augment recommendations |
| EN mirror of finding 1 (`support.riotgames.com/riot/performance/game-memory-access-removed-for-third-party-apps`) | Check for dev-facing companion post on DevRel with overlay / GEP specifics |

## Related

- [Ban risk and Riot policy](../vanguard-risk.md)
- [Vanguard detection surface](../vanguard/detection-surface.md)
- [Prior art](../prior-art.md)
- [Set data](../set-data.md)
