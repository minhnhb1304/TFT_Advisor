# Non-Injected Web-Rendered Overlay Stacks (EN)

Researched 2026-10-07, English only, 4 iterations + 1 partial. **Web-search budget ran out in
iteration 5** (session cap), so several sub-questions are "not searched", not "no evidence".
Confidence: C = official doc / issue tracker / repo page fetched; D = developer report;
I = my inference; NF = not found.

## Bottom line

| Rank | Stack | Verdict |
|---|---|---|
| 1 | QtWebEngine inside the existing PyQt6 windows | Least integration work, zero IPC. Transparency is documented as supported but field reports are mixed and old. Decide with a 1-hour spike on a real match |
| 2 | Electron + Python over 127.0.0.1 WebSocket | Most field-proven for game overlays. Costs a second runtime, packaging of two processes, and one open black-background bug |
| 3 | Tauri v2 | Works, but no mouse-forwarding equivalent, Rust toolchain, no benefit for a Python backend |
| - | pywebview | Ruled out: official docs say `transparent` is "Not supported on Windows" |

All stacks share one hard limit: a topmost window does not draw over exclusive fullscreen.

## Claims

| # | Claim | Source | Type | Date | Version | Conf |
|---|---|---|---|---|---|---|
| 1 | `QWebEnginePage.backgroundColor`: "You can set the background color to Qt::transparent or to a translucent color to see through the document" | [Qt docs](https://doc-snapshots.qt.io/qtwebengine/qwebenginepage.html) | official doc | current snapshot | Qt 6.x | C |
| 2 | Frameless translucent `QMainWindow` + `QWebEngineView`: transparent area "filled with black"; the usual 3-line recipe did not help; thread unsolved | [Qt forum](https://forum.qt.io/post/669052) | developer report | 2021-07 (stale) | not stated, OS not stated | D |
| 3 | Hardware-rendered Qt Quick surface in a translucent Qt 6 window on Windows rendered grey; software rendering was correct; workaround was setting the surface colour to `QColor(0,0,0,0)` after first paint | [Qt forum](https://forum.qt.io/post/749590) | developer report | 2023-03 (stale) | Qt 6, Windows | D |
| 4 | `PyQt6-WebEngine-Qt6` win_amd64 wheel is 132.4 MB (v6.11.2, 2026-08-23) | [PyPI](https://pypi.org/project/PyQt6-WebEngine-Qt6/#files) | package index | 2026-08 | 6.11.2 | C |
| 5 | `runJavaScript` callback must not run long work ("might block the rendering"); `setWebChannel` exposes `qt.webChannelTransport` | [Qt docs](https://doc-snapshots.qt.io/qtwebengine/qwebenginepage.html) | official doc | current | Qt 6.x | C |
| 6 | Electron `setIgnoreMouseEvents(true, {forward: true})` forwards mouse-move so the page can toggle click-through on hover; Windows + macOS only | [Electron docs](https://www.electronjs.org/docs/latest/tutorial/custom-window-interactions) | official doc | current | latest | C |
| 7 | Electron `transparent: true` shows black/grey on a subset of Win10/11 machines with hardware acceleration on; **open** since 2023-11, reported across Electron 25-37; workaround is disabling hardware acceleration; not tied to GPU type, scaling or monitor count | [electron#40515](https://github.com/electron/electron/issues/40515) | issue tracker | 2023-11, still open | 25-37 | C |
| 8 | CrossOver (Electron crosshair overlay, 1.3k stars, v3.4.5 on 2026-08-25, installer 90 MB): "Most games require Windowed or Borderless Fullscreen mode... Exclusive Fullscreen usually hides it"; "not bannable in normal use" with listed exceptions (Tarkov, Sea of Thieves, Vulkan titles); stutter reports with V-Sync/G-Sync; has a hardware-acceleration toggle for latency | [repo](https://github.com/lacymorrow/crossover), [releases](https://github.com/lacymorrow/crossover/releases) | repo README (vendor claim) | 2026-08 | 3.4.5 | C for text, D for ban claim |
| 9 | Awakened PoE Trade (Electron + Vue, Path of Exile, 2.6k stars, latest v3.29.108 on 2024-09-09 - stale) is the largest non-injected Electron overlay found | [repo](https://github.com/SnosMe/awakened-poe-trade), [releases](https://github.com/SnosMe/awakened-poe-trade/releases) | repo | 2024-09 | 3.29.108 | C |
| 10 | `electron-overlay-window` (243 stars, same author): finds target window by title, keeps overlay size/position in sync, emits lifecycle events; Windows 7-10 + X11; one overlay per process | [repo](https://github.com/SnosMe/electron-overlay-window) | repo README | date not captured | - | C |
| 11 | Tauri `setIgnoreCursorEvents(true)` on a transparent webview window did not click through on Windows 10; closed "not planned", no maintainer fix | [tauri#11461](https://github.com/tauri-apps/tauri/issues/11461) | issue tracker | 2024-10 | v2, exact not given | C |
| 12 | Tauri has no hover forwarding; JS cursor detection only works while the window has focus; cursor-position API was added instead (PR #9297) | [tauri#9250](https://github.com/tauri-apps/tauri/issues/9250) | issue tracker | 2024-03 (stale) | v2 beta | C |
| 13 | Tauri v2 transparent always-on-top window on Windows: hover handled by a Rust thread polling the cursor every 50 ms; `hide()`/`show()` flickers so the window is parked off-screen; installer 5.6 MB | [dev.to](https://dev.to/devrayat000/building-a-transparent-drag-and-drop-shelf-for-windows-with-tauri-the-engineering-war-stories-3c8c) | developer report | June, year not shown on page | v2 | D |
| 14 | Overlayed (Tauri + React, Discord voice overlay, 680 stars, v0.6.2 on 2024-09-22 - stale) ships a click-through "pin" mode | [repo](https://github.com/overlayeddev/overlayed), [releases](https://github.com/overlayeddev/overlayed/releases) | repo | 2024-09 | 0.6.2 | C |
| 15 | pywebview `transparent`: "Create a transparent window. Not supported on Windows." No click-through API documented. `on_top` and `focus=False` exist | [pywebview API](https://pywebview.flowrl.com/api/) | official doc | current | current | C |
| 16 | TFT-Overlay (WPF, League/TFT): "Overlay does not stay on top while Fullscreen (Play in Windowed/Borderless)" | [fork](https://github.com/kllin3/TFT-Overlay) | repo README | date not captured; pre-Vanguard era | - | C |
| 17 | TH.GL Companion App (window overlay, lists League of Legends among 60+ games): "Windows does not allow other windows to draw on top of a game running in exclusive fullscreen"; fix is borderless | [th.gl FAQ](https://www.th.gl/faq/overlay-not-visible-fullscreen) | vendor FAQ | undated, footer 2026 | - | C |
| 18 | Fullscreen Optimizations run exclusive-fullscreen games as an optimized borderless window; when an overlay is present "the DWM reassumes control of the display, and a slight performance overhead is incurred" | [Microsoft DirectX blog](https://devblogs.microsoft.com/directx/demystifying-full-screen-optimizations) | official blog | 2019-12 (stale, mechanism unchanged as far as I know) | Win10+ | C |

## Comparison

| | QtWebEngine in PyQt6 | Electron + WS | Tauri v2 | pywebview |
|---|---|---|---|---|
| Transparent over desktop | Documented (#1); mixed reports (#2, #3) | Yes; black on some machines (#7) | Yes (#13) | No (#15) |
| Click-through | Qt window flag already used in repo; untested with WebEngine (NF) | Built-in + forwarding (#6) | Flag exists, one unresolved failure (#11), no forwarding (#12) | None |
| Real game overlays found | None found (NF) | CrossOver, Awakened PoE Trade (#8, #9) | Overlayed - Discord, not game-specific (#14) | None |
| Added download | +132 MB wheel (#4) | ~90 MB installer for a comparable app (#8) + Python bundle | ~6 MB + Python bundle (#13) | - |
| Python integration | In-process, no IPC | 2 processes, WS, 2 build pipelines | 2 processes + Rust | In-process |
| Riot/Vanguard/TFT reports | NF | NF (CrossOver README names no Riot title among exceptions) | NF | NF |

## Inference, not evidence

- The repo's existing two-window design (one click-through, one interactive) removes the need
  for hover forwarding, which is the main thing Electron has and Qt/Tauri lack.
- Black-background reports for both Chromium embedders (#2, #7) point at GPU compositing; a
  software-rendering fallback switch is worth shipping with either. Not verified for QtWebEngine.
- #18 implies a topmost window should show over an FSO "fullscreen" game at a small DWM cost.
  I found no report confirming this for TFT's Unreal client specifically.

## Not found / not searched

| Question | Status |
|---|---|
| Any report of topmost overlays over the new TFT Unreal client (borderless or FSO) | NF |
| Vanguard reaction to Electron / Qt / Tauri topmost windows | NF - search budget ended before the dedicated query ran |
| Measured CPU/GPU/latency cost of any stack while a game runs | NF - only qualitative notes (#8, #18) |
| CEF Python, NW.js, WPF + WebView2 overlay adoption | Not searched |
| Electron + PyInstaller packaging guidance and combined size | Not searched |
| QWebChannel vs `runJavaScript` throughput comparison | Not searched; only #5 |
| QtWebEngine + `WindowTransparentForInput` behaviour, DPI issues | NF |
| Overlayed installer size (fetch returned 178 MB, implausible for Tauri) | Unverified, not used |

## Related

- [../261007-overwolf-overlay.md](../261007-overwolf-overlay.md) - why the injected route is closed
- [../vanguard/detection-surface.md](../vanguard/detection-surface.md) - window-style heuristics, capture of composited output
- [../vanguard/testing-protocol.md](../vanguard/testing-protocol.md)
