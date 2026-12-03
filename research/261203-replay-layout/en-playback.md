# Playback controls cluster + timeline: best-practice layout (EN)

Scope: transport cluster + timeline only. 4 iterations. Honest note: web search gave thin px data; marked [unverified] where from general knowledge, not a fetched page.

## 1. Verified findings (with source)

| # | Finding | Source |
|---|---------|--------|
| 1 | Kinovea (sports analysis) transport = 5 buttons L-to-R: go-to-start, step back 1 frame, PLAY, step fwd 1 frame, go-to-end. Play sits in the MIDDLE, symmetric. | [Kinovea playback UI](https://kinovea.readthedocs.io/en/latest/observation/playback_ui.html) |
| 2 | Kinovea timeline: markers = small colored rectangles IN the timeline gutter, color = annotation color; special red marker = time origin. Speed control separate, range 0-200% of real-world speed, shown as %. | same |
| 3 | Kinovea keys: Left/Right = 1 frame; PgUp/PgDn = bigger jump; Home/End = start/end; wheel or Alt+drag = scrub. | same |
| 4 | mpv stock OSC order (box/bottombar): menu, playlist nav, title, playback controls (play, skip back, skip fwd), SEEKBAR + time displays, tracks, volume, fullscreen. Time sits at/around the seekbar, not between buttons. | [mpv osc.rst](https://github.com/mpv-player/mpv/blob/master/DOCS/man/osc.rst) |
| 5 | mpv seekbar: left-click = seek; right-click = snap to NEAREST chapter; wheel = seek. Chapter prev/next = skip buttons, right-click opens chapter list. => event navigation is a first-class button pair, plus snap-to-marker on the bar. | mpv osc.rst; [ModernX](https://github.com/cyl0/ModernX) |
| 6 | ModernX (popular mpv OSC): skip buttons = prev/next CHAPTER; separate "jump" buttons = +/-5 s (configurable). Two distinct pairs: event-skip vs time-jump. Same split we want. | [ModernX](https://github.com/cyl0/ModernX) |
| 7 | uosc: chapters drawn as timeline RANGES/ticks; hover preview via thumbfast thumbnail; scroll over timeline = seek `timeline_step` s; thin always-visible progress mode available. | [uosc README](https://raw.githubusercontent.com/tomasklaen/uosc/main/README.md) |
| 8 | MS Fluent MediaTransportControls: 2-row layout RECOMMENDED when space allows ("more space, timeline easier to operate"); row 1 = seek slider + times, row 2 = command buttons; single-row (IsCompact) only for inline/compact. Buttons drop out in a defined order (DropoutOrder) when narrow; extras go to overflow "...". Dark theme preferred. | [Media players](https://learn.microsoft.com/en-us/windows/apps/design/controls/media-playback), [Custom transport](https://learn.microsoft.com/en-us/windows/apps/design/controls/custom-transport-controls), [MTC search](https://learn.microsoft.com/en-us/windows/apps/design/controls/custom-transport-controls) |
| 9 | Fluent default seek slider = 100 steps; make finer (0.1%) for long media. Our 24 min video: 1 s granularity needed, so use ms/frame-based range, not 100 steps. | custom-transport-controls |
| 10 | Hit-target numbers: WCAG 2.2 SC 2.5.8 min 24x24 CSS px (or 24 px spacing circle); SC 2.5.5 enhanced 44x44. Apple 44x44 pt, Material 48x48 dp (touch; desktop pointer can go smaller). Visual can be smaller than hit area (pad the click area). | [WCAG 2.5.8](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html), [search result Android/Apple](https://developer.android.com/design/ui/desktop/guides/interaction/pointer-interactions) |
| 11 | Timeline marker UX: segments/markers visible without hover; hover shows the chapter/event NAME; click jumps; watched markers can fade partial-transparent to full color; large hit targets. | [Mux hover previews](https://www.mux.com/docs/guides/create-timeline-hover-previews), [Dolby chapter markers](https://optiview.dolby.com/docs/theoplayer/knowledge-base/playback/what-are-chapter-markers/), [Vimeo chaptering](https://vimeo.com/product/video-chaptering-and-timestamps) |
| 12 | Esports replay viewers: LoL replay = "annotated timeline" with kills/dragons/barons/towers as event icons; speed controls; Dota 2 = colored event markers on bottom timeline, speed 0.25x to 8x; CS2 demo UI = bottom bar with scrub, pause/play, speed, round-skip; `demo_ui_mode` 1 = timeline only, 2 = full bar. Pattern: timeline + typed/colored markers + round/event skip. | [LoL replay guide](https://clip.dor.gg/en/blog/league-of-legends-replay-guide), [Dota replay (search)](https://hawk.live/posts/dota-2-replay-guide), [CS2 replay controls](https://blog.cs2.ad/?p=864) |
| 13 | Chess review (lichess/chess.com): move nav = row of prev/next buttons under board; keyboard arrows are the primary path; chess.com Review leads with "key moment" (event) navigation, i.e. next-event is the main action, not time. | [chess.com Game Review](https://support.chess.com/en/articles/9363826-game-review-redesign), [lichess forum](https://lichess.org/page/blind-mode-tutorial) |

## 2. Not verified (gaps, be honest)
- VLC/IINA exact px and order: not fetched. VLC (from memory [unverified]): play, prev, stop, next, then fullscreen/ext/playlist, seek bar ABOVE the buttons, time at both ends of the bar.
- YouTube px (track ~3-5 px, grows on hover, scrubber dot, chapter gaps ~2 px) [unverified]; search returned only userscripts.
- Hudl/Dartfish/Nacsport: only marketing listicles, no UI layout docs. Do not cite.
- No source gave a canonical button px for desktop analysis tools; sizes below are derived from WCAG 24/44 + common Qt practice.

## 3. Consensus patterns (cross-source)
1. Two-tier grouping: [time-jump / frame] vs [event-jump] are SEPARATE pairs (ModernX, mpv chapter, Kinovea start/end).
2. Play/pause is the visual anchor: Kinovea centers it between steps; Fluent/mpv put it leftmost. Either works; do not bury it.
3. Seekbar gets the full remaining width and tall hit area; on 2-row layouts it is its own row (Fluent, VLC, YouTube).
4. Markers are visible always, tinted by type, named on hover, snap on click/right-click (mpv, Dota, LoL).
5. Time readout hugs the seekbar (ends or right), speed is a compact secondary control at far right (Kinovea, mpv).
6. Icons for transport, text only for rare/ambiguous controls; speed uses text ("1.0x") (Fluent, ModernX).

## 4. Recommended layout for our bar (PyQt6, video ~16:9 left, ~24 min)

Two rows (Fluent recommendation; seekbar needs to be easier to hit with ~dozens of markers).

```
Row 1 (timeline, full width):
[11:04] ====o===|====|==^==|===========[24:25]
        progress fill + playhead + event markers (dots) 

Row 2 (controls):
 [|< prev event] [-5s] [ PLAY ] [+5s] [next event >|]   (frame step optional)      [1.0x v]
 \_________ left/center cluster, play centered-ish ____/                           right
```

Concrete numbers (px at 100% DPI; hit area >= visual):
- Row heights: timeline row 28 px hit area (track 4 px, 6 px on hover, markers 8-10 px dots); controls row 40 px.
- Buttons: icon buttons 32x32 px hit (WCAG min 24; target 32 for mouse, 40 if touch matters); Play 40x40 filled primary; icons 18-20 px.
- Gaps: 8 px within cluster; 16 px between event-pair and time-jump pair.
- Order (left to right): prev event, -5s, PLAY, +5s, next event. Event buttons OUTSIDE the time jumps (Kinovea start/end analog; chapter skip in mpv). Frame step (|< >|) only if needed: put as `,` `.` keys, no buttons (YAGNI; our events are screens, not frames).
- Speed: right-aligned combo/text button "1.0x", 56-64 px wide, secondary style.
- Time: "11:04 / 24:25" tabular-nums, at the right end of row 1 or left of speed; fixed-width so layout doesn't jitter. Prefer current time left of bar, total right (mpv/VLC style) OR combined text at right; pick one, not both.
- Labels: icons + tooltips with the key ("Next event (N)"). Drop "Phat/Play" text; use icon, change to pause icon when playing. Keep the "-5s/+5s" text-in-icon or short text label (ambiguous otherwise).
- Marker: 8-10 px circle/rounded rect, centered ON the track, type color + 2 px ring to survive overlap; hit area 16-20 px wide; hover = tooltip "11:04 augment screen #2 (band)"; click = seek to that marker; current event marker larger (12 px) + outlined. Right-click or shift-click = snap to nearest (mpv).
- Playhead: 2 px vertical line, 16-18 px tall, or 12 px circle handle; visible only on hover/drag when paused is not needed since it is a review tool: keep always visible. Progress fill = accent at 60% opacity.
- Keys (already N/Shift+N, Space): add Left/Right = +/-5 s, Shift = 1 s? (Kinovea uses arrows for frame; we use seconds), `[`/`]` speed, Home/End. Show key in tooltips.
- Narrow window: DropoutOrder = hide speed text first, then +/-5s, never hide play/event buttons (Fluent).
- Hover preview thumbnail: nice-to-have, costs a frame extractor; skip v1 (YAGNI) but keep tooltip with time + event label.

## 5. Unresolved questions
- DPI scaling target (125/150%): px above assume 100%.
- Are event markers typed (different band colors only) or also grouped by round? Affects ring/shape need (shape should not be the only cue; color+label for accessibility).
- Is frame-step ever needed? No source says analysis of screens needs it; only Kinovea-like motion analysis.
- Hover preview: did not find evidence it matters for ~20 sparse markers.

## Sources
See inline links. Core: Kinovea docs, mpv osc.rst, ModernX, uosc README, MS Learn media-playback + custom-transport-controls, W3C WCAG 2.5.8, Mux/Dolby/Vimeo chapter docs, LoL/Dota/CS2 replay guides, chess.com Game Review support.
