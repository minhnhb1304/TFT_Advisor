# RU - Overwolf platform, approval, tech stack (raw notes)

Date: 2026-10-07. Language: Russian only. 6 iterations, 17 searches, 8 fetches. `gh` CLI not installed -> no GitHub pass.

## Verdict

Russian web has **no unique developer-side content on Overwolf** (no Habr/DTF/vc.ru/4PDA post-mortems, no tutorials,
no approval-time reports). Every Russian query about dev access, unpacked apps, QA, ow-electron, plugins returned
only English `dev.overwolf.com` pages. Those are the EN agent's job - not fetched here, not cited as findings.

Only usable RU signal: (1) generic Python-overlay-vs-fullscreen constraint, (2) translated monetization news.

## Fetched sources

| # | URL | Date | Type | What it gives |
|---|-----|------|------|---------------|
| 1 | https://habr.com/ru/articles/1049004/ | "18 июн", year not shown; article ID implies 2026 (inferred) | blog | Python tkinter overlay: `WS_EX_LAYERED` + `WS_EX_TRANSPARENT` + `-topmost`; built "за пару вечеров"; exclusive fullscreen abandoned |
| 2 | https://qna.habr.com/q/1301922 | "более трёх лет назад" - STALE | forum | Exclusive fullscreen: Python window cannot be shown, only injection; borderless: StayOnTop is enough |
| 3 | https://qna.habr.com/q/978105 | >3 yrs - STALE | forum | tkinter transparent window tracking target HWND, only buttons clickable, rest click-through |
| 4 | https://qna.habr.com/q/853543 | >3 yrs - STALE | forum | Plain Electron `setAlwaysOnTop(true)` window disappears when game is maximised; no real answer |
| 5 | https://qna.habr.com/q/104381 | >3 yrs - STALE | forum | Delphi "overlay like Overwolf" question, zero answers |
| 6 | https://games.gg/ru/news/overwolf-creator-payouts-достигли-300-млн/ | 2026-06-09 | news (translated) | Apps/overlays monetised by "ненавязчивой рекламы"; premium mods 50% share; 178k creators |
| 7 | https://www.gaming.net/ru/uri-marchand-ceo-and-co-founder-of-overwolf-interview-series/ | 2020-09-18, upd 2026-05-25 - STALE content | interview (translated) | Two monetisation tools: premium subscriptions, in-app ads. No rev-share %, no tech |
| 8 | https://skyeng.ru/magazine/wiki/it-industriya/chto-takoe-overwolf/ | 2025-10-30 | blog | User-facing only, zero dev content |

## What the RU sources actually support

| Claim | Source | Confidence |
|-------|--------|------------|
| Ordinary top-most window (tkinter/Electron) does NOT render over exclusive fullscreen; works in borderless/windowed | 1, 2 | high (two independent, matches Windows behaviour) |
| Click-through transparent overlay in pure Python = 2 extended styles + topmost; MVP in a couple of evenings | 1 | medium (single author) |
| Plain Electron always-on-top is not a reliable game overlay | 4 | low (unanswered question, old) |
| Overwolf apps are monetised by ads / subscriptions; 50% figure applies to premium MODS, not app ad share | 6, 7 | medium (translated PR) |

Implication for the thesis (my reading, not sourced): the existing `scripts/demo_overlay.py` approach is the same class
as source 1 - works in borderless, which is the mode an Overwolf-less demo needs anyway. RU sources give no evidence
that Overwolf buys anything for a 10-20 player playtest beyond exclusive-fullscreen rendering.

## Search-snippet leads only (EN official docs, NOT fetched, unverified here)

| Lead | Snippet said |
|------|--------------|
| dev.overwolf.com `setting-up-dev-environment` | "To develop, load or run unpacked or unreleased apps, you have to get whitelisted first" |
| dev.overwolf.com `submitting-an-app-proposal` / `submit-your-app` | After initial submission passes QA, access to developer console is granted; no durations |
| dev.overwolf.com `ow-web`, `websocket` | `overwolf.web` can open a local HTTP server and WebSocket; localhost WSS cert checks bypassed |
| dev.overwolf.com `the-process-manager-plugin` | Plugin lets app run an external EXE; plugins are .NET DLLs, x64 only since v116.2 |
| dev.overwolf.com `exclusive-mode-overlay` | A dedicated exclusive-mode overlay guide exists for ow-native |
| th.gl FAQ | Overlay invisible in exclusive fullscreen -> switch to borderless |

## Not found in Russian

- Dev whitelisting / approval duration
- Unpacked app on playtesters' machines without store approval
- Store QA duration
- ow-native vs ow-electron comparison, maturity, League/TFT support
- Python backend integration reports (localhost WS, plugin, bundled exe, CSP)
- Rev share % for apps, mandatory ads, academic/non-commercial terms
- Time-to-first-overlay reports for Overwolf specifically
- Any RU discussion of Vanguard vs third-party overlays from a developer angle

## Unresolved questions

- Does a whitelisted dev account let 10-20 OTHER accounts load the unpacked app, or is each tester whitelisted separately?
- Is habr 1049004 really 2026? Year not printed on page.

## Related

- [../vanguard-risk.md](../vanguard-risk.md)
- [../prior-art.md](../prior-art.md)
- [../vanguard/detection-surface.md](../vanguard/detection-surface.md)
- [../open-questions.md](../open-questions.md)
