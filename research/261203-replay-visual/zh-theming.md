# zh-theming: light/dark theme switching, Chinese sources (rule -> evidence -> API/pattern)

## A. QFluentWidgets mechanism
1. Single global state + signal. `qconfig.theme` (computed), `qconfig.themeMode` (persisted pref), `qconfig.themeChanged = pyqtSignal(Theme)`. Theme enum LIGHT/DARK/AUTO. AUTO resolved via `darkdetect.theme()` fallback LIGHT; AUTO resolved at set-time, not live-tracked.
   - https://raw.githubusercontent.com/zhiyiYo/PyQt-Fluent-Widgets/master/qfluentwidgets/common/config.py
   - https://pyqt-fluent-widgets.readthedocs.io/zh-cn/latest/theme.html
2. QSS per theme file: `StyleSheetBase.path(theme)` -> `qss/{light|dark}/x.qss`; `isDarkTheme()` helper. Same URL as above.
3. Registry w/ weakrefs: `StyleSheetManager.widgets = WeakKeyDictionary()`; `register(source, widget)`; per widget `StyleSheetCompose([source, CustomStyleSheet(widget)])`; `CustomStyleSheet.setCustomStyleSheet(lightQss, darkQss)` for per-widget overrides. On `setTheme()` -> `updateStyleSheet()` re-applies all. https://raw.githubusercontent.com/zhiyiYo/PyQt-Fluent-Widgets/master/qfluentwidgets/common/style_sheet.py
4. QSS variable substitution: `QssTemplate(qss).safe_substitute({"--ThemeColorPrimary": hex,...})` from `ThemeColor` enum. Variants derived in HSV; in dark `s *= 0.84` (desaturate accent in dark). Same source.
5. Lazy update: invisible widgets get property `dirty-qss`; `DirtyStyleSheetWatcher.eventFilter` re-applies on `QEvent.Paint`. Cuts switch cost for hidden tabs.
6. Icons: subclass `FluentIconBase`, `path(theme)` returns `..._{getIconColor(theme)}.svg` (black icon for light, white for dark). https://pyqt-fluent-widgets.readthedocs.io/en/stable/icon.html
7. Custom-painted widgets: read `isDarkTheme()` inside paintEvent each paint (no cached colors) + connect `qconfig.themeChanged` -> `update()`. (Inferred from API docs; not verified in a specific widget source.)

## B. Other Chinese Qt practice
- PyQtDarkTheme: `qdarktheme.setup_theme("dark"|"light"|"auto", custom_colors={"primary": "#D0BCFF"}, additional_qss=...)`; "auto" syncs OS live; `load_palette()` gives QPalette. https://pyqtdarktheme.readthedocs.io/en/latest/how_to_use.html (mirror zh: pyqtdarkthemecn.readthedocs.io)
- Qt 6.5+: `QGuiApplication.styleHints().colorScheme()` -> Qt.ColorScheme.Light/Dark/Unknown; signal `colorSchemeChanged`; `setColorScheme()` (6.8) override, Unknown resets to follow system. https://doc.qt.io/qt-6/qstylehints.html ; https://www.qt.io/blog/dark-mode-on-windows-11-with-qt-6.5 (EN official; no good Chinese blog found). Beats darkdetect for a PyQt6 app.
- QSS pitfalls (CN blogs, generic): property-selector changes need `style().unpolish(w); style().polish(w)`; re-calling setStyleSheet to recompute; parent QSS overrides/ordering conflicts when setStyleSheet scattered in many places; custom QWidget subclass ignores QSS unless paintEvent uses QStyleOption+`style().drawPrimitive(PE_Widget,...)`. https://cnblogs.com/SwiftChocolate/p/15310960.html ; https://developer.cloud.tencent.com/article/2622955 (snippets only; csdn fetch 521)

## C. Dark/light token rules (Chinese design systems)
1. Not inversion; dark palette = mix pattern color INTO dark background. Ant `@ant-design/colors generate(primary,{theme:'dark',backgroundColor:'#141414'})`: each step = `mix(bg, patterns[index], amount)`; darkColorMap amounts 15,25,...98 (index 7..1). Steps: hueStep 2, saturationStep 0.16 (light side), 0.05, brightnessStep1 0.05, step2 0.15. https://github.com/ant-design/ant-design-colors/blob/master/src/generate.ts
2. Dark base bg `#141414`; elevation by lighter surfaces, not shadows (Ant dark spec). https://ant.design/docs/spec/dark-cn
3. Avoid high-contrast (pure white on pure black) to cut fatigue; keep hierarchy parity with light. Same spec.
4. Functional/brand color = 12 base palettes x 10 steps with alpha/transparency rules so color blends on varying surface depth. Same spec; also juejin algorithm history https://juejin.cn/post/6844903543321657351
5. Semi: switch = attribute `body[theme-mode='dark']` swapping CSS variable set; only tokens (not hardcoded hex) switch. https://semi.design/zh-CN/advanced/dark-mode (mechanism detail not fetched). Qt analogue: one dict per theme.
6. TDesign: no usable content found (unresolved).

## D. Apply to TFT replay window (my synthesis)
- Make `theme.py` a function `palette(mode)` -> dict; QSS as string.Template with `$BG $SURFACE_1 ...`; render per theme (QFluentWidgets QssTemplate pattern). Single `ThemeManager(QObject)` with `changed = pyqtSignal(str)`; app.setStyleSheet(render) once instead of 60 widget setStyleSheet calls (or register widgets in WeakSet, re-run builder on `changed`).
- Custom QPainter widgets: fetch colors from theme at paint time, connect `changed -> update()`. No module-level color constants cached at import.
- Follow OS: `styleHints().colorScheme()` + `colorSchemeChanged`; store pref "system|light|dark".
- Fixed semantic colors (Wong, bands) must stay constant across themes; verify 4.5:1 against BOTH SURFACE tones; if one fails in light (#F0E442 yellow on white ~1.2:1) use text-on-chip or outline/dark-text-on-fill, not hue change. Accent (ACCENT) may desaturate in dark (~0.84 s) but semantic ones should not shift (colorblind coding).
- Video area: keep dark frame/letterbox in both themes (footage is dark); only chrome around it themes.
- Dark neutrals: tinted surfaces ~#141414..#1f1f1f ladder, text rgba white ~85%/65% (Ant style) not #FFF.

## Unresolved
- TDesign/Semi explicit saturation rules not found. Ant exact darkColorMap array middle values not retrieved.
- QFluentWidgets custom-paint widget exact code unverified.
- Contrast of Wong yellow/orange on light surfaces needs test run (not research).
