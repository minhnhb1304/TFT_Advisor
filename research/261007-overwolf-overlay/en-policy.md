# Overwolf Overlay - Riot and Vanguard Policy (EN raw notes)

> Fetched 2026-10-07. EN only, 6 iterations. Quotes came through a fetch summariser -
> re-verify verbatim before citing in the thesis. `gh` CLI not installed: no GitHub issue sweep.

## Bottom line

| Question | Answer | Confidence |
|---|---|---|
| Does Vanguard block/ban an overlay (Overwolf or custom)? | No evidence of either. Riot: overlays "should continue to function" | High (absence of evidence for bans) |
| Is a board-aware augment recommender allowed by Riot TFT policy? | No - "dynamic, real-time", "dictate player decisions" are unapproved | High |
| Would it pass Overwolf store review? | No - needs Riot approval; OW bans augment win rate / avg placement | High |
| Does reading the screen instead of GEP change the policy answer? | No. Policy governs what is shown, not how it is read | Medium (inference, no explicit text) |
| Does Overwolf add policy safety for an unpublished thesis app? | No. It adds a second rulebook, not a shield | Medium |

## Riot policy

| Claim | Source | Date |
|---|---|---|
| "recommendations adjust in real time based on the player's actions in game and give direct prescriptions" = problem; "Apps that dictate player decisions" unapproved | [docs/tft](https://developer.riotgames.com/docs/tft) | undated page |
| Augment *metadata* allowed "as this information is available prior to the game" | same | undated |
| Must register "regardless of whether or not your product uses official documented APIs" | same | undated |
| General policy LAST UPDATED May 29, 2025; penalty = "suspension or cancellation of your API access or legal recourse" | [policies/general](https://developer.riotgames.com/policies/general) | 2025-05-29 (>12 mo, still live) |
| Personal key = "just the developer or a small private community", no verification step | [docs/portal](https://developer.riotgames.com/docs/portal) | undated |
| Player-facing: prohibited apps include those that "provide real-time gameplay analysis"; "permanent suspension for consistent, blatant use" | [support](https://support.riotgames.com/en-us/riot/events/third-party-applications) | 2025-02-10 (STALE >12 mo) |

## Augment stats history

| Date | Event | Source |
|---|---|---|
| 2023-06 (13.12) | First ban on augment win rate / avg placement | dotesports (search snippet; page 403) |
| 2023-08-09 | Mortdog: "naive"; reverted at Set 9.5 | same |
| 2024-11-13 | Augments removed from end-of-game + match history from Set 13 | [Manifold market](https://manifold.markets/Cy/tft-augment-stats-return-before-may) |
| 2024-11-29 | Overwolf: "no longer accessible via Riot's or Overwolf's APIs" | [OW newsletter](https://blog.overwolf.com/developers-november-newsletter-user-reviews/) |
| 2026-05-02 | Market resolved NO - stats had not returned | Manifold |
| 2026-09-01 | Repo measurement: `augments` absent from `tft-match-v1` | [set-data.md](../set-data.md) |

**Correction for `vanguard-risk.md`:** its "REFUTED - augment win rates are banned" row calls the
Overwolf text stale (13.12, 2023). It missed the **second** removal (Nov 2024), still in force.
Riot's policy sentence permits augment metadata, but Riot removed the data source. Overwolf's
"DO NOT include augment data" is consistent with Riot's current stance, not a relic.

## Overwolf rules

| Claim | Source |
|---|---|
| Apps must not display Legend win rates, Augment win rates, Augment avg placements (cites 13.12) | [OW TFT compliance](https://dev.overwolf.com/ow-electron/guides/game-compliance/teamfight-tactics) |
| "DO NOT include augment data support... can result in banning"; yet GEP still lists `augments/me`, `augments/picked_augment`; game ID 21570, no standalone-client notice | [GEP TFT](https://dev.overwolf.com/ow-native/live-game-data-gep/supported-games/teamfight-tactics/) |
| Riot approval demanded at "publication phase"; "hold even if you do not intend to use the Riot API itself". Silent on unpublished/dev apps | [OW Riot compliance](https://dev.overwolf.com/ow-native/guides/game-compliance/riot-games) |
| Screen capture is a first-class API (`overwolf.media`, Media permission, 30/s rate limit), no per-game block documented | [ow-media](https://dev.overwolf.com/ow-native/reference/media/ow-media) |
| Riot banned third-party in-game ads 2025-05-29 (irrelevant to a non-commercial thesis) | [OW blog](https://blog.overwolf.com/supporting-creators-in-riots-ecosystem-our-response-and-commitment/) |

## What live apps do (marketing copy, in-game behaviour NOT verified)

| App | Platform | Augment claim | Date |
|---|---|---|---|
| MetaTFT | Overwolf | "live augment stats, up-to-date comp recommendations, win chance estimates" | store page, build 2026-10-06 |
| MetaBot | Overwolf | No augment advice listed; augments only in "board search". Claims "Riot Approved" | 2026-10 |
| TFT Academy | Overwolf (per tftsense) | "recommended augments" per comp (static, curated); augment setting toggle | changelog 2026-09-28 |
| Mobalytics | Overwolf | "automatic augment suggestions" - search snippet only, page 403 | unknown |
| TFTSense | standalone, CV | "computer vision on your own screen. It never reads game memory" | 2026-09-27 |

Contradiction (b) stays **unresolved**: MetaTFT still advertises live augment stats on Overwolf's own store.

## Vanguard

| Claim | Source | Date |
|---|---|---|
| "Overlays and internal tools using the API, game client, and in-game APIs should continue to function"; "absolutely no allow list" | [Vanguard FAQ](https://www.riotgames.com/en/DevRel/vanguard-faq) | 2024-04-01 (STALE) |
| Transparent topmost window vs approved DLL - asked, closed "unsuitable", no Riot answer | [dev-relations #1071](https://github.com/RiotGames/developer-relations/issues/1071) | 2025-05-06 (STALE) |
| Plain always-on-top windows not targeted; no documented Discord-overlay bans | [backgrind](https://backgrind.com/overlay-anticheat-checker/league-of-legends/) | 2026-07-03, SEO blog, low weight |
| CV overlay vendor: "we will not promise that any tool is safe from account action" | [tftsense](https://tftsense.gg/study-hall/tft-overlay-without-overwolf/) | 2026-09-27, vendor |

No Overwolf allow-list exists, so Overwolf gives no formal Vanguard advantage over a custom window.
Overwolf's injected overlay is the more invasive mechanism technically; its safety is by precedent only.

## Unresolved

- Do MetaTFT / Mobalytics actually render augment tiers on the Set 18 augment screen? Needs a live check.
- Standalone client (2026-10-09, patch 18.5): no Riot or Overwolf statement on overlay compatibility found.
- Whether a sideloaded/unpublished Overwolf app is ever reviewed for Riot compliance.
- Whether a 10-20 player playtest counts as "small private community" - only Riot can answer.
- 403: Riot DevRel Vanguard support article, Riot TFT support article, Mobalytics pages, dotesports.

## Related

- [Ban risk and Riot policy](../vanguard-risk.md)
- [Vanguard detection surface](../vanguard/detection-surface.md)
- [Prior art](../prior-art.md)
- [Set data](../set-data.md)
