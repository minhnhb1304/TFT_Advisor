# Overwolf Overlay - Platform, Approval, Tech Stack (EN raw notes)

Fetched 2026-10-07. Scope: platform/approval/stack only. Overwolf docs carry no page dates -> "undated, live on fetch day".
`gh` CLI not installed on this machine -> GitHub read via WebFetch only. Old dev forum `discuss.developers.overwolf.com` is dead (DNS fail).

## Verdict (platform layer only)

| Question | Answer | Confidence |
|---|---|---|
| Can I run an unpacked app on my own machine today? | No. Needs whitelisting (Native) or "Approved" developer status + `OW_DEV_KEY` (ow-electron dev mode) | high |
| How long does whitelisting take? | No SLA published anywhere. Zero dated developer reports found | not found |
| 10-20 playtesters without store approval? | Native: Testing Channels give a public tester link and are exempt from version review - but only after the app exists in the Console (post-whitelist). ow-electron: needs a signed build = own code-signing cert + Console App UID | medium |
| Python backend integration? | Trivial in both. Native has first-class localhost WebSocket/HTTP APIs; ow-electron is plain Node | high |
| Mandatory ads? | For store (public) approval yes. Private/test-channel apps: not stated | medium |

## Approval and distribution

| Fact | Source |
|---|---|
| "To develop, load or run unpacked or unreleased apps, you have to get whitelisted first." | [setting-up-dev-environment](https://dev.overwolf.com/ow-native/getting-started/onboarding-resources/setting-up-dev-environment) |
| "Only whitelisted Overwolf developer accounts can load or install apps that are not available on the Overwolf store (including unreleased beta versions)." | [ow-sdk-introduction](https://dev.overwolf.com/ow-native/reference/ow-sdk-introduction) |
| Whitelist "only given to app ideas submitted and approved using the App proposal process"; DevRel reviews; form at `/app-idea-form` | [project-roadmap](https://dev.overwolf.com/ow-native/getting-started/project-roadmap) |
| Private app = "personal/small scale/private use, not planned to be published on the Overwolf Appstore" | same |
| "Overwolf won't approve any app that doesn't integrate Overwolf ads or Overwolf subscriptions." | same |
| Softer wording elsewhere: "For apps with monetization plans, Overwolf won't approve any 3rd party monetization." | [monetization/overview](https://dev.overwolf.com/ow-native/monetization/overview) |
| QA: "will try to finish as quickly as possible, but be patient as they are quite thorough". No number of days | [release-your-app](https://dev.overwolf.com/ow-native/getting-started/release-your-app) |
| Testing channels: "Public link for testers"; "Test channels are always exempt from mandatory version review." No tester cap stated | [console/testing](https://dev.overwolf.com/ow-native/developers-console/releases-management/testing) |
| Sample app README: "In order to load an app as 'unpacked', you'll first have to be whitelisted as an Overwolf dev." | [overwolf/sample-app](https://github.com/overwolf/sample-app) |

Search snippets (page now 404, NOT fetched, treat as stale): private apps "not tested by Overwolf's QA team, only granted access to the Test Channels", "no commercial elements". Matches a thesis demo, but unverified.

## Native vs ow-electron

| | Overwolf Native | ow-electron |
|---|---|---|
| Runtime | CEF wrapper, needs Overwolf client, Windows only | Electron fork, standalone, "Coupled with Overwolf Client: No" |
| Overlay | Yes ("1500+ games") | Yes, `overlay` package, injection-based (`event.inject()`, `game-injected`) |
| Local dev gate | Whitelisted account | Dev mode: `OW_DEV_KEY` (status "Approved") or Console email+API key; Windows only; "can't activate on a distributed or packaged app" |
| Tester distribution | Test channel public link | Signed build: own CA certificate + `OW_BUILD_KEY` + Console App UID; "Without both ... the gaming packages will not load at runtime" |
| Click-through | manifest `clickthrough`, `transparent`, `in_game_only`, `topmost` | `passthrough`: `noPassThrough` / `passThrough` / `passThroughAndNotify`, `zOrder`, `ignoreKeyboardInput` |
| Hotkeys | manifest `hotkeys` + `Hotkeys` permission | `overlay.hotkeys` (`IOverlayHotkeys`) |
| Unsupported games | not found | `GamesFilter.includeUnsupported` (default false) |
| Rev share | Ads 70/30, subs 85/15 | same |
| Maturity signal | long-standing | signing became mandatory at `ow-electron@39.8.10` / `builder@26.9.0`; overlay pkg 2.0.9 fixed admin-visibility bug |

Sources: [framework-overview](https://dev.overwolf.com/ow-native/getting-started/onboarding-resources/framework-overview),
[dev-mode](https://dev.overwolf.com/ow-electron/guides/dev-tools/dev-mode/), [app-signing](https://dev.overwolf.com/ow-electron/guides/dev-tools/app-signing),
[manifest](https://dev.overwolf.com/ow-native/reference/manifest/manifest-json), [IOverwolfOverlayApi](https://dev.overwolf.com/ow-electron/reference/Overwolf-electron-APIs/overlay/interfaces/IOverwolfOverlayApi/),
[GamesFilter](https://dev.overwolf.com/ow-electron/reference/Overwolf-electron-APIs/overlay/interfaces/GamesFilter/), [changelog](https://dev.overwolf.com/ow-electron/getting-started/changelog/ow-changelog), [ow-electron FAQ](https://dev.overwolf.com/ow-electron/getting-started/onboarding-resources/ow-electron-faq).

## Fullscreen

| Fact | Source |
|---|---|
| LoL = "standard mode" overlay (cursor visible, no exclusive mode needed) | [exclusive-mode-overlay](https://dev.overwolf.com/ow-native/guides/general-tech/exclusive-mode-overlay) |
| Exclusive mode disabled in non-borderless fullscreen only for CSGO, Warzone, Destiny 2 | same |
| Third-party FAQ says exclusive fullscreen "can also break Overwolf overlays", fix = Borderless | [th.gl FAQ](https://www.th.gl/faq/overlay-not-visible-fullscreen) (undated, not Overwolf) |

No Overwolf primary source states whether the LoL/TFT overlay renders in exclusive fullscreen. Must be tested.

## Python backend integration

| Route | Detail | Source |
|---|---|---|
| Native -> localhost WS | `overwolf.web.createWebSocket`: "Creates a WebSocket client to localhost/127.0.0.1"; permission `Web` | [ow-web](https://dev.overwolf.com/ow-native/reference/web/ow-web) |
| Native -> localhost HTTP | `sendHttpRequest` to localhost/127.0.0.1; `createServer(port)` also exists | same |
| Native CORS | manifest `externally_connectable` "Enables CORS requests and postMessage() with iframes" | [manifest](https://dev.overwolf.com/ow-native/reference/manifest/manifest-json) |
| Native spawn exe | Process Manager plugin "allows your app to run executable (external program, EXE file)"; x64 .NET DLL; downloaded DLL must be unblocked | [process-manager plugin](https://dev.overwolf.com/ow-native/guides/dev-tools/plugins/the-process-manager-plugin), [overwolf-plugins](https://github.com/overwolf/overwolf-plugins) |
| Custom plugin | ".NET class library (DLL)"; review/signing policy for custom DLLs not stated | [plugins overview](https://dev.overwolf.com/ow-native/guides/dev-tools/plugins/ow-plugins-overview) |
| ow-electron | "full support for native node.js modules" -> `child_process` + `ws` as in any Electron app (inferred, not quoted) | [framework-overview](https://dev.overwolf.com/ow-native/getting-started/onboarding-resources/framework-overview) |

## Cost

| Item | Value |
|---|---|
| Platform fee | none found |
| Rev share | ads 70/30, subscriptions 85/15 |
| Payout | NET 60, min $200, USD via Payoneer |
| ow-electron hidden cost | own code-signing certificate from a trusted CA (price not on Overwolf docs) |

## Unresolved

- Whitelist turnaround time: no number anywhere. Only way to know = submit the form now.
- Do testers on a Test Channel of a never-published private app need whitelisted accounts? Docs conflict (public tester link vs "only whitelisted accounts can install apps not on the store").
- Will DevRel approve a TFT app that shows augment advice, given Overwolf's own TFT compliance text? (sibling sub-topic)
- Exclusive-fullscreen behaviour for TFT, and overlay game detection after the standalone client (sibling sub-topic).
- No dated developer effort report (time to first overlay window) found; the one dev.to post (2023, stale) gives no timeline.

## Related

- [../prior-art.md](../prior-art.md)
- [../vanguard-risk.md](../vanguard-risk.md)
- [../set-data.md](../set-data.md)
- [../open-questions.md](../open-questions.md)
