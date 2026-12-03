# Verified: Riot and Vanguard Policy for an Overwolf Overlay

> Adversarial cross-check of [en](en-policy.md) / [zh](zh-policy.md) / [ru](ru-policy.md), 2026-10-07.
> Every row re-fetched today unless marked. Fetches pass through a summariser: re-check wording
> before quoting in the thesis. `gh` CLI absent, so no GitHub issue sweep.

## Verdict

| Question | Answer | Basis |
|---|---|---|
| Board-aware augment ranking shown on the augment screen: allowed by Riot? | **No**, on any platform | Riot primary text |
| Does reading the screen instead of GEP change that? | **No evidence it does.** No Riot text draws the distinction | Inference from silence |
| Does Overwolf add policy cover? | **No.** It adds a second rulebook and a publication gate | Overwolf primary text |
| Does Vanguard ban or block a passive overlay? | **No report found**, in 3 languages. Absence of evidence | Riot FAQ is from 2024 |
| Is an unpublished 10-20 player playtest covered or exempt? | **Unknown.** Neither Riot nor Overwolf says | Silence |

## Claims checked

| # | Claim | Status | Evidence |
|---|---|---|---|
| 1 | Real-time recommendations that adjust to in-game actions and "dictate player decisions" are unapproved; static pre-game data is the approved overlay form | confirmed-primary, undated page | [docs/tft](https://developer.riotgames.com/docs/tft) |
| 2 | Player-serving products "must register ... regardless of whether or not your product uses official documented APIs" | confirmed-primary, but see contradiction A | [docs/tft](https://developer.riotgames.com/docs/tft) |
| 3 | Personal product tier = "just the developer or a small private community", no verification | confirmed-primary. Does not waive content rules | [docs/portal](https://developer.riotgames.com/docs/portal) |
| 4 | Player-side page lists apps that "provide real-time gameplay analysis" | **quote not reproduced.** Page lists "Drawing conclusions for you during gameplay" and "permanent suspension for consistent, blatant use". Substance holds and fits a ranker more closely. Stale (2025-02-10) | [support](https://support.riotgames.com/en-us/riot/events/third-party-applications) |
| 5 | Riot removed augments from end-of-game and match history for Set 13 (Nov 2024) | confirmed-secondary: Overwolf's own newsletter relays it; Mortdog's post not opened | [OW newsletter 2024-11-29](https://blog.overwolf.com/developers-november-newsletter-user-reviews/) |
| 6 | The field is still absent in Set 18 | confirmed by repo measurement 2026-09-01 only; no Riot statement | [set-data.md](../set-data.md) |
| 7 | "So augment stats are gone and Overwolf's ban reflects Riot's current stance" (EN) | **overreach - contradicted in part.** See contradiction B | [tactics.tools](https://tactics.tools/augments) |
| 8 | Overwolf GEP page: "DO NOT include augment data support ... violation of Riot TOS", ID 21570, still documents `augments/me` and `picked_augment`, no standalone-client notice | confirmed-primary, undated | [GEP TFT](https://dev.overwolf.com/ow-native/live-game-data-gep/supported-games/teamfight-tactics/) |
| 9 | Overwolf TFT compliance forbids Legend win rates, augment win rates, augment average placements; cites Patch 13.12; silent on screen capture and on recommendations without numbers | confirmed-primary, undated, cites a 2023 patch | [OW TFT compliance](https://dev.overwolf.com/ow-electron/guides/game-compliance/teamfight-tactics) |
| 10 | Riot approval demanded at "publication phase", even without the Riot API; silent on unpublished apps | confirmed-primary | [OW Riot compliance](https://dev.overwolf.com/ow-native/guides/game-compliance/riot-games) |
| 11 | Overwolf apps can screenshot the game (`overwolf.media`, Media permission, 30/s per app) | confirmed-primary for the mechanism. **Not tested on TFT Set 18** | [ow-media](https://dev.overwolf.com/ow-native/reference/media/ow-media) |
| 12 | From 2026-10-06 Riot blocks game-memory access for unknown apps in LoL, TFT, VALORANT; approved tools until April 2027; "does not result in bans by itself"; screen capture and Overwolf not mentioned | confirmed-primary, current (2026-09-29) | [Riot support](https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps) |
| 13 | Vanguard FAQ: overlays "should continue to function", memory readers will not, "absolutely no allow list" | confirmed-primary but **stale** (2024-04-01, predates Unreal client and claim 12) | [Vanguard FAQ](https://www.riotgames.com/en/DevRel/vanguard-faq) |
| 14 | Riot never answered the transparent-topmost-window question | confirmed-primary, stale (2025-05-06), closed "unsuitable" | [issue 1071](https://github.com/RiotGames/developer-relations/issues/1071) |
| 15 | MetaTFT store page advertises "live augment stats"; builds dated 2026-10-06 | confirmed-secondary: marketing copy, in-game behaviour not observed | [OW store](https://www.overwolf.com/app/metatft.com-metatft) |
| 16 | TFT Academy overlay has an augment toggle | confirmed-secondary. Entries are from 2026-06-07 ("augment hide button"), not 09-28 as EN dated them. Page does not say it is an Overwolf app | [changelog](https://tftacademy.com/overlay/updates) |
| 17 | TFTSense is a CV-based, non-Overwolf overlay live on 18.3 and refuses to promise safety | confirmed-secondary (vendor). Page lists shop/level/item calls, **not augments** | [tftsense](https://tftsense.gg/study-hall/tft-overlay-without-overwolf/) |
| 18 | Riot support article: "an app cannot make suggestions based on the player's current game state" | unverifiable: page returns 403, search snippet only | [support-developer](https://support-developer.riotgames.com/hc/en-us/articles/22698732381587-Teamfight-Tactics) |
| 19 | Mobalytics / Blitz show augment advice in-game | unverifiable: no page opened by anyone | - |
| 20 | No ban attributable to a passive overlay | unverifiable by nature; only an SEO blog asserts it | - |
| 21 | Overwolf's TFT GEP is memory-based and so falls under claim 12 | unverifiable here. GEP changelog's last TFT entry is July 2025 ("DLL updates with string encryptions"), nothing for Set 18 | [GEP changelog](https://dev.overwolf.com/docs/riot-games-gep-changelogs) |

## Contradictions

| | Side 1 | Side 2 | Primary source supports |
|---|---|---|---|
| A | docs/tft: you "must register" even without the API | docs/portal: "you'll find it beneficial to register" | Neither wins; both are live Riot text. Treat registration as required for the playtest |
| B | EN + ZH: augment stats were removed again and are still gone; `vanguard-risk.md` "REFUTED" row is wrong | Riot docs/tft still says an app "can provide metadata on augment statistics"; tactics.tools today renders Games / Place / Top 4 / Win columns for Set 18 patch 18.4 (headers seen, rows not) | Both half right. Riot removed the **API field**; Riot's policy text does not ban **display**. Only Overwolf's docs call display a ToS violation. The repo row needs rewording, not reversal |
| C | Overwolf GEP page: augment display "can result in banning" | Overwolf store hosts MetaTFT advertising "live augment stats" | Unresolved. ZH forum hint (2024) that MetaTFT shows a curated score, not a win rate, is one stale reply |
| D | Brief + ZH press + VNG FAQ: standalone client 2026-10-09, "four patches later" | Riot support FAQ (2026-06-19): "a few weeks after the migration on November 3rd" | Two publisher-level sources disagree. Resolves itself on 10-09. [VNG](https://dtcl.vnggames.com/en-us/news/game-updates/faq-tft-unreal-migration) vs [Riot](https://support.riotgames.com/en-us/tft/client/tft-unreal-engine-migration-faq) |
| E | Set 18 start: ZH press 08-12/13 | VNG FAQ and repo: 08-26 | VNG FAQ supports 08-26 |
| F | Claim 12: official API is "the only allowed mechanism for retrieving game data" | Project reads pixels, not the API | Ambiguous wording, written about memory access. Not a stated ban on screen reading, not a blessing either |

## What this means for the thesis demo

| Element | Risk | Why |
|---|---|---|
| Showing a ranked "pick this" on the augment screen | High on policy, any platform | Claims 1, 4 |
| Showing the 3 offered augments with static pre-game stats, unranked | Lower; the documented permitted form | Claim 1; but Overwolf's rule 9 forbids the numbers inside an Overwolf app |
| Publishing on the Overwolf store | Blocked without Riot approval | Claim 10 |
| Unpublished Overwolf dev build for 10-20 testers | Not covered by any text | Claim 10 silence |
| Developer penalty | Loss of API access or legal recourse; the project holds no production key | [policies/general](https://developer.riotgames.com/policies/general) (2025-05-29, not re-fetched today) |
| Playtester penalty | Ceiling is permanent suspension; no case found for a read-only overlay | Claims 4, 20 |

## Still unknown, and the cheapest test

| Unknown | 1-day spike that settles it |
|---|---|
| What approved apps render on the Set 18 augment screen | Install MetaTFT and TFT Academy, play one normal game, screenshot the augment round |
| Does Overwolf detect the standalone client, and does `overwolf.media` return a non-black frame of it | After 10-09: load an unpacked Overwolf app on a throwaway account, log `getRunningGameInfo`, call `takeScreenshot` |
| Does Vanguard react to a custom topmost window on the Unreal client | Same session: run `scripts/demo_overlay.py`, watch for a Vanguard block dialog |
| Does Riot accept a thesis playtest as a personal product | Register it on the Developer Portal and state the playtest in the description; the reply is the only authoritative answer |

## Related

- [EN notes](en-policy.md) · [ZH notes](zh-policy.md) · [RU notes](ru-policy.md)
- [Ban risk and Riot policy](../vanguard-risk.md)
- [Vanguard detection surface](../vanguard/detection-surface.md)
- [Set data](../set-data.md) · [Prior art](../prior-art.md)
