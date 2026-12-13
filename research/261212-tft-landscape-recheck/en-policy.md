# Riot TFT policy + API recheck (access date 2026-12-12 for all URLs)

Method: WebFetch returns model-summarised markdown, quotes are as relayed by the tool (not raw HTML diff). 3 iterations.

## Q1 Policy quotes
| Claim | Verbatim quote | URL | Status |
|---|---|---|---|
| (a) recommendations in real time | "Issues arise when the recommendations adjust in real time based on the player's actions in game and give direct prescriptions of what to do." | https://developer.riotgames.com/docs/tft | CONFIRMED, identical |
| (b) no real-time data | "Apps and overlays during the game may not include any real-time data that would improve a player's performance immediately by altering player behavior, such as 'go here now' versus altering it upon reflection, learning and coaching the player game over game." | same | CONFIRMED, identical |
| (c) unapproved list | "Scouting - tracking the champions opponents have on their boards. Products that bypass a skill test for the player. Skill tests can include the tracking of diverse information over a short period of time. Apps that provide dynamic, real-time information. Apps that dictate player decisions." | same | CONFIRMED (list as relayed; bullet formatting lost) |
| (d) registration | "If your product serves players, you must register it with us regardless of whether or not your product uses official documented APIs." | https://developer.riotgames.com/policies/riftbound (heading "Registration"; also surfaced by search on /docs/2xko, /docs/valorant, /docs/lor, /policies/general) | NOT FOUND on /docs/portal (tool relayed instead: "Even if your product doesn't use the Riot Games API, you'll find it beneficial to register your product."). Quote exists verbatim on other Riot policy pages; /policies/general fetch said it is absent, giving "All products must be registered in, and audited by Riot Games through the Developer Portal". => Cite policies page, not /docs/portal. Not verified on a TFT-specific page. |
| (e) augment metadata | "An app can provide metadata on augment statistics as this information is available prior to the game and is not based on in-game activity." | https://developer.riotgames.com/docs/tft | CONFIRMED |
| extra | "The following files will no longer be generated: `tft-anomalies.json` `tft-hero-augments.json`" (data-file removal notice on same page; date not shown) | same | NEW note, relates to Q2 |

- No "last updated" date on /docs/tft or /docs/portal. /docs/portal footer shows (c) 2021; tool also reported an announcement dated "December 2026" on portal, contents not retrieved (unverified).
- /policies/general (search snippet title): "LAST UPDATED: MARCH 11, 2025".
- Could not fetch support-developer.riotgames.com article 22698732381587 (TFT "Developer API Policy") - 403.
- Wording changes: none detected for (a),(b),(c),(e).

## Q2 Augments in match API / end-of-game
| Claim | Evidence | URL | Status |
|---|---|---|---|
| Augments removed from end-of-game screen + match history from Into the Arcane (Set 13, patch 14.23, Nov 2024) | Mortdog X post 2024-11-13: "I'd like to talk to you today about removing Augments from the end of game and match history, and, therefore, from stats sites." (snippet only, not fetched) | https://x.com/Mortdog/status/1856785428852216007 | CONFIRMED (snippet) |
| Still hidden "since patch 14.23" | search summary of a 2026 TFT replay guide ("augments hidden since patch 14.23"), secondary | https://clip.dor.gg/en/blog/tft-replay-guide | Weak evidence of no restoration; not fetched |
| Any Riot statement restoring augment data 2025-2026 | None found in 3 searches | - | NOT FOUND |
| tft-match-v1 participant `augments` field state | Not directly checked (field doc/live response not fetched) | - | UNVERIFIED |
| Earlier history | 13.12 API restriction on augment stats later reverted at Set 9.5 (dotesports, 403 on fetch; search snippet only) | https://dotesports.com/tft/news/mortdog-admits-tfts-ban-on-augment-stats-sites-was-naive-as-riot-changes-course | context only |

## Q3 Game-memory access support page
URL: https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps
Status: CURRENT, fetched 2026-12-12, no update note visible.
- "begin proactively preventing game memory access by default for all unknown third-party applications, for all titles, including League, TFT, and VALORANT." (from 2026-10-06)
- "they will need to have switched to the official APIs" - known approved tools, grace until April 2027.
- Search-result summary (not page-fetch): "Overlays and internal tools using the API, game client, and in-game APIs should continue to function, but external tools reading memory will no longer work." Not confirmed in the fetched summary - verify wording if quoting.
- "this change does not result in bans by itself - it just blocks unauthorized tools from interacting with the game client."
- Developers can move to "approved API mechanisms, formally request new API data in support of them, or sunset those features".
- No mention of screen capture. Page lists "trackers, overlays, or mods" as the prior memory-reading use cases.

## Unresolved
1. Registration sentence on a TFT/portal page specifically (only found on riftbound policy; re-check raw HTML of /docs/portal and /policies/general).
2. Live tft-match-v1 `augments` field (participant.augments empty/absent for post-14.23 matches?) - needs API call or Riot docs/GitHub issue.
3. Riot-originated post confirming 14.23 removal still in force in 2026 (only secondary source).
4. "December 2026" announcement on /docs/portal - contents unknown.
5. Whether the support-page "overlays continue to function" sentence is verbatim.
