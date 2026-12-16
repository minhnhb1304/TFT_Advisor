# EN sources: per-patch TFT augment data (checked 2026-12-17)
| site | url pattern | past patch | evidence | fields | notes |
|---|---|---|---|---|---|
| Riot official notes | https://teamfighttactics.leagueoflegends.com/en-sg/news/game-updates/teamfight-tactics-patch-18-N (N=2,3,4; check 18.5/18.6 same pattern) | YES | .../teamfight-tactics-patch-18-3 and -18-4 fetched, AUGMENTS section | "Name stat: old => new" per augment; new/removed in prose | BEST. Deltas only, not full text/tier |
| CommunityDragon | https://raw.communitydragon.org/<ver>/cdragon/tft/en_us.json (ver 16.18..16.24) | YES (exists, >10MB) | 16.20 URL returned >10MB | full augment desc, effects, apiName | ground truth for numbers per patch; diff JSONs yourself |
| op.gg buff-and-nerf | https://op.gg/tft/buff-and-nerf/augments?version=18.3 | NO now | pages show Set19 only; selector 19.0-19.2; version=18.x ignored | before/after, buff/nerf tags | Search index shows 18.2/18.3/18.5 URLs existed; live gone. Wayback untested (fetch blocked) |
| seemeta | https://seemeta.com/en/tft/set-18/patch-notes | NO (now shows 19.2) | no selector | before/after | |
| Liquipedia | https://liquipedia.net/tft/Patch_TFT18.3 | likely (pages exist: 18.1,18.3) | search hit; WebFetch 403 | unknown (not verified augments) | MediaWiki api.php works via fetch (list=search) |
| Blitz.gg | https://blitz.gg/tft/articles/tft-patch-18-3-notes ; tierlist /nl/tft/set18/tierlist/augments | notes: probably; tierlist snapshot showed "Patch: 18.4" in search | 403 on fetch | tier S-D | tier list only current patch normally |
| MobaFire | https://www.mobafire.com/league-of-legends/news/tft-18-4 | likely | 403 | notes | |
| esports.gg | https://esports.gg/news/teamfight-tactics/teamfight-tactics-patch-18-3-notes-augment-buffs-wisp-nerfs-and-more/ | YES | search hit | summaries | |
| tactics.tools | /info/patch-notes/<ver> (e.g. 14.1) exists | notes yes | pattern in search | | Riot removed augment stats from 3rd-party sites; no placement stats |
| TFT Academy | none found | NO | | | |
| mobalytics | mobalytics.gg/tft/set18/augments | current only | | | |
Unresolved: Wayback availability (WebFetch blocks web.archive.org; try curl); 18.5/18.6 official URL slugs; lolchess, tftflow, datatft not checked.
