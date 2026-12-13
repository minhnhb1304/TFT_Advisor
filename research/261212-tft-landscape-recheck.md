# TFT Landscape Recheck (2026-12-12)

> Low mode, EN + ZH, 3 researcher agents. Details: [en-policy](261212-tft-landscape-recheck/en-policy.md),
> [en-tools](261212-tft-landscape-recheck/en-tools.md), [zh-tools-policy](261212-tft-landscape-recheck/zh-tools-policy.md).
> Purpose: re-verify thesis section 1.3 (tools survey, publisher constraints). Access date for every URL: 2026-12-12.
> Fetches pass through a summariser: wording is as relayed, not a raw HTML diff.

## Recommendation for the thesis

| Change | Why |
|---|---|
| Add a sub-section on **Riot's TFT developer policy** next to Vanguard | Policy text (unchanged since 2026-08) disallows apps that "dictate player decisions" in real time. The thesis is an unpublished single-user research artifact, so the policy binds distribution, not the build ([SPEC §11](../SPEC.md)); replay web matches the permitted "reflection, learning and coaching game over game" form |
| Add **TFTSense** to the tools survey | CV-based, no Overwolf, lists "Augment take / avoid guidance"; closest competitor. Whether it conditions on comp/plan is unverified |
| Update numbers | MetaTFT 8.74M downloads; Questie $19.99/month (shown discounted to $15); Alune still active (push 2026-08-31) |

## Verified facts

| Claim | Status | Source |
|---|---|---|
| "Issues arise when the recommendations adjust in real time based on the player's actions in game and give direct prescriptions of what to do." | confirmed, identical | [docs/tft](https://developer.riotgames.com/docs/tft) |
| "Apps and overlays during the game may not include any real-time data that would improve a player's performance immediately by altering player behavior, such as 'go here now' versus altering it upon reflection, learning and coaching the player game over game." | confirmed | docs/tft |
| Unapproved: "Apps that provide dynamic, real-time information. Apps that dictate player decisions." | confirmed | docs/tft |
| "An app can provide metadata on augment statistics as this information is available prior to the game and is not based on in-game activity." | confirmed | docs/tft |
| "An app cannot make suggestions based on the player's current game state as that information is dynamic and not readily available prior to the game start." Also: static pre-game recommendation acceptable even if shown all game; no win rates for Legends / Legend augments | verbatim (curl, 2026-12-13) | docs/tft |
| "All products must be registered in, and audited by Riot Games through the Developer Portal." | confirmed (general policies; page shows LAST UPDATED: MAY 29, 2025 on 2026-12-13 recheck) | [policies/general](https://developer.riotgames.com/policies/general) |
| Memory access blocked for unknown apps from 2026-10-06; "does not result in bans by itself"; screen capture not mentioned | confirmed, no update note | [Riot support](https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps) |
| Augments removed from end-of-game and match history (patch 14.23, Nov 2024); no restoration statement found | secondary (Mortdog post snippet) | earlier: [OW newsletter](https://blog.overwolf.com/developers-november-newsletter-user-reviews/) |
| Separate earlier restriction: patch 13.12 (Jun 2023) API policy removed augment win-rate data | secondary (ZH, dotesports snippet) | [dotesports](https://dotesports.com/tft/news/riot-shuts-down-unhealthy-win-rate-data-through-updated-api-policy-in-tft-patch-13-12) |
| MetaTFT Overwolf: 8.74M downloads, updated 2026-12-07 | confirmed | [Overwolf](https://www.overwolf.com/app/metatft.com-metatft) |
| Questie.ai: $19.99/month shown discounted to $15; "real-time screenshare vision" | confirmed | [questie](https://questie.ai/gaming-ai/teamfight-tactics) |
| TFTSense: "Reads Your Screen", "No Overwolf", $3/month (price not rechecked). Augment guidance = curated take/avoid list per comp (comp auto-picked from board or pinned); "deliberately does NOT read or display the live augment offer on screen"; on-screen augment marker removed "to stay within Riot's terms" | verbatim (curl /features /docs /patch-notes, 2026-12-13) | [tftsense docs](https://tftsense.gg/docs) |
| OP.GG Desktop: Vietnamese overlay page lists TFT "Lõi Nâng Cấp" avg placement / top-4 per augment | secondary (agent fetch 2026-12-13) | [op.gg vi overlays](https://op.gg/desktop/vi/overlays) |
| RyoPg/mac-tactician: open source, macOS, created 2026-12-05, Vietnamese README; OCR (Apple Vision) of the 3 augment cards, shows S–F tier + win rate; not plan-conditioned | confirmed (gh api + README, 2026-12-13) | [GitHub](https://github.com/RyoPg/mac-tactician) |
| NatureTao/TFT-OCR-BOT fork requires Chinese client (so "all require English" is false) | secondary (agent) | GitHub |
| CoachingTFT: static editorial tier badges during augment selection | confirmed (store page) | Overwolf store |
| OP.GG Desktop overlay: per-augment avg placement / win rate in TFT | medium | [op.gg overlays](https://op.gg/desktop/sc/overlays) |
| jfd02/TFT-OCR-BOT archived, last push 2024-04-18; Kyrluckechuck/TFT-Bot archived, last push 2024-04-20; Alune active | confirmed (gh) | GitHub |
| No notable open-source augment recommender 2025–2026 | confirmed (gh search) | GitHub |

## Cross-language tensions

- EN dates the removal to Nov 2024 (14.23); ZH found only the Jun 2023 (13.12) API restriction. Both happened: 13.12 cut win-rate data from the API policy, 14.23 removed augments from match history.
- ZH frames read-only advice as a grey zone (OP.GG ships augment stats overlays; no explicit ban found). EN primary text is explicit that real-time prescriptions are unapproved. Thesis wording: the policy disallows it for registered products; no enforcement case against a read-only overlay was found.

## Unresolved

- ~~Whether TFTSense's augment calls depend on board/plan~~ resolved 2026-12-13: per comp, curated, does not read the offer.
- VN server publisher change (VNG → Riot) date: no source found; do not claim.
- Mobalytics (403), Blitz, tactics.tools augment behaviour in game.
- Live `augments` field in tft-match-v1 (repo measured absent 2026-09-01).
