# EN theming findings: light/dark for PyQt6 replay window

Format: rule -> evidence -> concrete API/values. Contrast numbers computed locally (WCAG 2.x relative luminance).

## A. Qt mechanisms

1. QStyleHints.colorScheme (Qt 6.5+) follows OS; `setColorScheme(Qt.ColorScheme.Dark|Light)` and `unsetColorScheme()` since 6.8; `Unknown` reverts to system. Signal `colorSchemeChanged`; when it fires the OLD palette is still active -> repaint on PaletteChange/ApplicationPaletteChange, not in the signal slot. https://doc.qt.io/qt-6/qstylehints.html
2. setColorScheme reliable on Windows/macOS from Qt 6.9; no-op on KDE (plugin lacks requestColorScheme); fallback = own QPalette. https://forum.qt.io/topic/163228/switching-between-a-light-and-dark-color-scheme
3. Use Fusion: leaves app palette unmodified, works with light/dark palettes; default windowsvista style always light. Don't hardcode colors in QSS if you want OS-native flow; window frame follows palette on Win11. https://www.qt.io/blog/dark-mode-on-windows-11-with-qt-6.5
4. QSS caveat (official): "Set the application style sheet once... Changing the style sheet at runtime can lead to inconsistent results where only some parts of the previous style sheet are reverted." QSS wins over palette/setFont. Stylesheet wraps style (`widget.style()` is a proxy). https://doc.qt.io/qt-6/stylesheet.html
5. Custom-paint widgets: handle `changeEvent` for `QEvent.StyleChange`/`PaletteChange`, invalidate caches, `update()`; draw via `self.palette()` roles. A widget with its own explicit palette blocks PaletteChange propagation (forum report). https://doc.qt.io/qt-6/style-aware-widgets.html ; https://forum.qt.io/post/810981
6. Libraries:
   - PyQtDarkTheme (qdarktheme, ~758 stars): ships both `load_palette()` + `load_stylesheet()`; `setup_theme("dark"|"light"|"auto", custom_colors={"primary": "#..."}, additional_qss=...)`; overrides `QStyle.standardIcon` for theme-colored icons. https://github.com/5yutan5/PyQtDarkTheme , https://pyqtdarktheme.readthedocs.io/en/latest/how_to_use.html
   - QFluentWidgets: central `StyleSheetManager` (weak-ref registry of widgets) + QSS templates with placeholders (`--ThemeColorPrimary`) rendered by `renderQss()`; `setTheme()` -> re-applies per-widget QSS, emits `themeChangedFinished`; `lazy=True` marks invisible widgets `dirty-qss`. Accent is re-derived in HSV per theme (dark: lower S, max V). https://github.com/zhiyiYo/PyQt-Fluent-Widgets/blob/master/qfluentwidgets/common/style_sheet.py
7. Apple HIG: don't offer app-specific appearance setting (follow system) - but "in rare cases" permanently dark for immersive media. Counter: user asked for switchable; so offer System/Light/Dark with default System. https://developer.apple.com/design/human-interface-guidelines/dark-mode.md

### Implication for this repo (inference, not sourced)
- Replace import-time constants with a `Theme` object + `theme_changed` signal. Palettes already named -> add `scheme` field.
- Avoid repeated `app.setStyleSheet` swaps of different files. Pattern: ONE QSS template with `{TOKEN}` placeholders (QFluentWidgets-style) re-rendered and re-set on switch (QSS replaced wholesale, same selectors -> avoids "partially reverted" mix) + `app.setPalette(light/dark QPalette)` so unstyled/native bits (scrollbars, dialogs, menus, QPainter via palette) match. Then broadcast signal; QPainter widgets read `theme.tokens` at paint time, call `update()`.
- "Follow system": connect `QGuiApplication.styleHints().colorSchemeChanged`; read `colorScheme()` at start. Don't rely on `setColorScheme` for forcing (cross-platform flaky; unnecessary on Win with own palette).
- Test switching with windows already open and with a screen-cached QPixmap/QImage (stale-color source).

## B. Token design for dual themes

1. Semantic tokens, not hues: Primer uses inverted neutral scales (light starts white, dark starts black) so the same functional token names (fgColor/bgColor/borderColor) resolve per mode. https://primer.style/foundations/color/base-scales ; https://primer.style/foundations/color/overview
2. Radix 12-step roles (same in light/dark): 1 app bg, 2 subtle bg, 3 element bg, 4 hover, 5 active/selected, 6 subtle border, 7 border/focus ring, 8 hover border, 9 solid bg (highest chroma), 10 hover solid, 11 low-contrast text, 12 high-contrast text. Steps 11/12 guarantee APCA Lc60/Lc90 on step 2. Sky, Mint, Lime, Yellow, Amber step 9/10 are designed for DARK foreground text. https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale
   -> Rule: saturated hue gets two roles: "solid" (chip fill, same hue both themes, label black/white chosen by contrast) and "text/ink" (re-derived per theme, step 11).
3. Material 3 (color_spec_2025): accent is re-toned per scheme, not reused; special-case yellow: primary light tone cap 25 when hue is yellow (else up to 98). https://raw.githubusercontent.com/material-foundation/material-color-utilities/main/typescript/dynamiccolor/color_spec_2025.ts
4. Apple HIG: custom colors need bright+dim variants; min 4.5:1, aim 7:1 for small text; dark mode colors "aren't necessarily inversions". https://developer.apple.com/design/human-interface-guidelines/dark-mode.md
5. Okabe-Ito yellow #F0E442 is known to fail on light bg; R `see` package ships darker yellow in default palettes, original only as `*_original`. https://search.r-project.org/CRAN/refmans/see/html/scale_color_okabeito.html

### Computed contrast (WCAG) of your Wong colors
| color | on #FFF | on #F6F7F9 | on dark #12151C | black(#111) on chip | white on chip | 4.5:1 ink on light (HSL-darkened) |
|---|---|---|---|---|---|---|
| orange #E69F00 | 2.25 | 2.10 | 8.11 | 8.38 | 2.25 | #976800 |
| pink #CC79A7 | 3.06 | 2.86 | 5.97 | 6.17 | 3.06 | #B94786 |
| sky #56B4E9 | 2.31 | 2.15 | 7.92 | 8.18 | 2.31 | #1777AE |
| yellow #F0E442 | 1.32 | 1.23 | 13.81 | 14.28 | 1.32 | #7B730A (olive, hue drifts) |
| green #009E73 | 3.42 | 3.19 | 5.34 | 5.52 | 3.42 | #007F5D |
| red #D55E00 | 3.87 | 3.61 | 4.72 | 4.88 | 3.87 | #BB5300 |
Takeaways: on light bg NONE passes 4.5:1 as text/thin glyph; all pass with black label on filled chip (>=4.88). So: (a) light theme = chip fill keeps Wong hue + near-black text (Radix step-9 rule), (b) text-colored uses (band labels, plan names as text) use darkened ink variants, (c) non-text graphics (timeline bands) need only 3:1 -> green/red/pink OK on white, orange/sky/yellow need dark 1px outline or fill+border. Yellow ink drifts olive - prefer chip-only for yellow, or text in neutral + yellow swatch dot.
Identity risk: darkened inks lose hue distinctness for CVD users; keep shape/label/position as redundant cue (existing Wong intent).

## C. Video / canvas area in light themes

1. Evidence is thin on a formal rule; consistent practice: media well stays dark. Apple HIG endorses permanently dark for immersive media (cite A7) and says photo/video apps use dark UIs "to see content with clarity". https://developer.apple.com/design/human-interface-guidelines/dark-mode.md
2. Video-editor community: neutral mid-gray UI preferred for color work; blue-tinted UI shifts perceived footage temperature (chromatic adaptation). Adobe light-mode threads show users ask for light UI but preview area is separate. Low-quality source (forums). https://community.adobe.com/feature-requests-730/light-mode-ui-1329361
3. Recommendation (inference): in Light theme keep a dedicated "media well" token set (`MEDIA_BG` neutral near-black ~#0E0E10 or mid-gray, `MEDIA_FG`, overlay chip colors) NOT swapped by scheme; game frame is dark footage with its own HUD, so a white surround causes glare + simultaneous-contrast distortion. Overlay boxes drawn over video (augment boxes, band borders) should use the DARK-theme tokens always (they sit on footage, not on UI surface). Frame the well with a 1px border + radius so it reads as a deliberate "screen".
4. Apple HIG "soften white backgrounds" for images in dark; the converse for light: dark game footage in white window needs the well border/shadow.

## D. Pitfalls checklist
- Import-time constants (`from theme import BG`) freeze -> use `theme.current().BG` or palette roles at paint time.
- QPixmap/QImage caches of rendered glyphs/icons (key cache by theme id).
- Icons: tint SVG per theme (qdarktheme overrides standardIcon) or use monochrome mask + QPainter CompositionMode_SourceIn with text color.
- rgba TEXT strings in QSS fine; in QPainter convert to QColor once per theme change.
- Disabled-state text uses relative lightness in Fusion; verify disabled button text in both palettes (Qt blog).
- Windows title bar follows palette on 6.5+/Win11 only; on Win10 may stay light/dark independently.
- Add contrast unit test over (token pairs x scheme) - existing contrast check just needs a scheme loop.

## Unresolved
- M3 tone numbers for non-yellow dark/light primary not verified in source (m3.material.io is JS-rendered; ts file delegated). Commonly tone 80 dark / 40 light - unverified.
- QTBUG-124490 content not retrievable (Jira); unknown if relevant.
- No authoritative doc found for "dark media well in light UI" beyond Apple HIG sentence + community.
- setColorScheme behavior with QSS active on Windows untested; verify on this machine (Qt version used in repo?).
- APCA vs WCAG: Radix guarantees APCA; user spec says 4.5:1 (WCAG) - the two disagree on some colors.
