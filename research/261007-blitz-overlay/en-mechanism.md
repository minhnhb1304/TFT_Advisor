# Blitz Overlay Mechanism (EN)

Researched 2026-10-07, English only, 4 iterations. Scope: technical mechanism only.
**Limit hit:** session WebSearch budget ran out during iteration 4; `blitz.gg` and `support.blitz.gg`
return 403 to the fetcher. No Blitz first-party statement was readable. Stale = older than ~12 months.

## Bottom line

Blitz is an independent Electron app whose overlay has historically been **injected** (DirectX-hook
DLL + Electron offscreen rendering), not a topmost window. Evidence for injection is strong but
partly old; nothing found describes the current League/TFT overlay path or its status after the
2026-10-06 Riot memory-access block.

## Confirmed from a primary source

| Claim | Source | Type | Date | Confidence |
|---|---|---|---|---|
| Blitz org keeps forks of Electron tooling: `electron-overlay`, `electron-build-env`, `electron-squirrel-startup`, `spectron`, `chromedriver`, `electron-devtools-installer`, `Squirrel.Windows`, `nuts` (update server) | [theblitzapp repos p1](https://github.com/orgs/theblitzapp/repositories?type=all&q=), [p2](https://github.com/orgs/theblitzapp/repositories?type=all&page=2) | GitHub org | forks 2019-2021 (stale) | High that desktop app was Electron in 2019-2021 |
| `theblitzapp/electron-overlay` = "fork of electron-overlay subpackage", C++ native addon (`binding.gyp`), forked from `nightshadecf/electron-overlay`; Blitz-side commits 2019-08 to 2020-08, incl. "disable building on mac" | [repo](https://github.com/theblitzapp/electron-overlay), [commits](https://github.com/theblitzapp/electron-overlay/commits/master) | GitHub | last commit 2020-08-07 (stale) | High for 2019-2020; unknown today |
| `electron-overlay` is the Node addon of `hiitiger/goverlay`: "DirectX hook, draw in game", "electron offscreen window overlay in game", "hardware acc osr bitmap transport"; DX9/10/11/12 + OpenGL; MIT. README lists OP.GG, FACEIT, Medal as users, **not Blitz** | [goverlay](https://github.com/hiitiger/goverlay) | GitHub README | undated | High on what the library does |
| Blitz job "Reverse Engineer" (LA): "process injection, packet interception and memory scanning"; "Engineering a templating system for overlays across multiple different game engines" | [Paylocity 639547](https://recruiting.paylocity.com/Recruiting/Jobs/Details/639547) | Job posting | undated | High that Blitz staffs injection/memory work; not game-specific |
| Blitz had a **Computer Vision team**: Senior C++ (C++17, Windows API, IPC, GPU model inference) "for our computer vision projects" | [BuiltIn](https://builtinhyderabad.in/job/senior-software-engineer-c-remote/4435803) | Job posting | removed 2025-08-07 (stale) | Medium; which game/feature unknown |
| Front End job stack: NodeJS, Express, React, Redux, GraphQL | [Paylocity 639540](https://recruiting.paylocity.com/Recruiting/Jobs/Details/639540) | Job posting | undated | Medium |
| Org also forks `lcu-connector` (LCU credentials via OS process list) and `Riven` (Riot API, Rust) | [lcu-connector](https://github.com/theblitzapp/lcu-connector), [org](https://github.com/theblitzapp) | GitHub | 2019-01 (stale) / 2026-08-04 | High that LCU + Riot API are data sources |
| Windows installer is NSIS, user scope, x64, own CDN `blitz-main.blitz.gg`; v2.1.630 released 2026-09-05 | [winget manifest](https://raw.githubusercontent.com/microsoft/winget-pkgs/master/manifests/b/Blitz/Blitz/2.1.630/Blitz.Blitz.installer.yaml) | Package manifest | 2026-09-05 | High. NSIS + user scope fits electron-builder, does not prove it |
| NetEase on Marvel Rivals: Blitz "injects itself into our game process, giving users confidential information like damage and healing statistics"; declared cheating software | [Shacknews](https://www.shacknews.com/article/143188/marvel-rivals-blitz-plugin-ban) | News quoting publisher | 2025-02-21 (stale) | High that Blitz injected in Rivals; a different game from TFT |
| Riot: from 2026-10-06 memory access blocked for unknown third-party apps on League/TFT/VALORANT; "known and currently approved tools" get grace until 2027-04. Names no app | [Riot support](https://support.riotgames.com/en-us/riot/performance/game-memory-access-removed-for-third-party-apps) | Official | 2026-09-29 | High |
| Riot 2024 Vanguard note: "External tools reading memory will not be allowed"; ~1% of third-party apps affected. Names no app | [Riot DevRel](https://www.riotgames.com/en/DevRel/vanguard) | Official | 2024-02-07 (stale) | High |

## Secondary only

| Claim | Source | Date | Confidence |
|---|---|---|---|
| "Blitz uses the League Client APIs to automatically identify your champion..." (reads like Blitz marketing copy) | [Lutris](https://lutris.net/games/blitz-app-for-league-of-legends/) | ~3 years old (stale) | Medium |
| "Blitz.gg and Porofessor are both third party applications approved by Riot" (author's words, not Riot's) | [RiftFeed](https://riftfeed.gg/lol-news/third-party-app-usage) | 2022-08-21 (stale) | Low-medium |
| Blitz "injects into the Marvel Rivals game process"; contrasted with Overwolf apps | [Counterwatch blog](https://www.counterwatch.gg/blog/counterwatch-vs-blitz-for-marvel-rivals-what-happened-and-wh-f69a118a) | 2026-09-04 | Low: competitor, restates NetEase |
| macOS build `com.blitz.app` v2.1.x is Intel-only | [rosettacheck](https://rosettacheck.com/apps/com.blitz.app) | 2026-06-11 | Medium; no framework info |

## Inference (mine, not sourced)

| Inference | Basis | Confidence |
|---|---|---|
| Blitz's overlay is in-process rendering (hook the game's swap chain, blit an offscreen Electron frame), so it can show in exclusive fullscreen where a topmost window cannot | goverlay design + injection job + NetEase statement | Medium for the design; **no source confirms exclusive fullscreen for League/TFT** |
| Blitz is independent of Overwolf: own installer, own CDN, own update server fork, own injection addon, and a competitor contrasts it with Overwolf apps | winget manifest, org forks, Counterwatch | Medium-high for today; "never on Overwolf" not verified |
| Blitz likely counts as a "known and currently approved tool" with grace to 2027-04 | Only the 2022 RiftFeed line | Low; Riot publishes no list |
| The polished look comes from web UI (React) rendered offscreen, not from the injection layer | Electron OSR design | Medium |

## Not found

| Question | Status |
|---|---|
| Current (v2.1.x) overlay component name, e.g. `blitz-core`; whether goverlay fork is still used | Not found. No installer teardown located; org has no newer overlay repo |
| `app.asar` / license-file evidence of Electron in the current build | Not found. Electron evidence is all 2019-2021 |
| Any Blitz statement on Vanguard, the 2026-10-06 block, or the TFT Unreal client | Not found (Blitz sites 403, search budget out) |
| Any period where Blitz's TFT overlay was disabled | Not found |
| Whether League/TFT overlay uses Live Client Data API, memory reading, or CV | Not found. CV team exists, target game unknown |
| Blitz engineering blog posts or talks on the overlay | Not found |
| Purpose of the 2026 `flutter-webview-windows` and `flutter-challenge` repos | Unknown; could be a hiring test or a Flutter client experiment |

## Unresolved questions

1. Does Blitz still inject into the Vanguard-protected League/TFT process today, or only draw outside it?
2. Did the Blitz TFT overlay survive the Unreal client and the 2026-10-06 block?
3. Cheapest test: install Blitz 2.1.630, list `resources/` for `app.asar` and native DLLs, and check
   with Process Explorer whether a Blitz DLL is loaded inside the TFT process during a game.

## Related

- [en-stack.md](en-stack.md)
- [../261007-overwolf-overlay.md](../261007-overwolf-overlay.md)
- [../261007-overwolf-overlay/verified-policy.md](../261007-overwolf-overlay/verified-policy.md)
- [../vanguard-risk.md](../vanguard-risk.md) · [../prior-art.md](../prior-art.md)
