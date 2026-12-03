# Button hierarchy, grouping, shortcut display (EN) - 261203

Scope: header/toolbar actions, emphasis levels, shortcut display. Not playback, not panel content order.
4 iterations. "fetched" = doc đọc đầy đủ; "snippet" = chỉ search snippet.

## 1. Findings (rule + source)

### Primary count / emphasis
| Rule | Src |
|---|---|
| 1 primary per layout; put it first (left/top) | [Fluent 2 Button](https://fluent2.microsoft.design/components/web/react/core/button/usage) (fetched) |
| 1 primary per screen (exempt header/modal/side panel); secondary never alone; avoid mixing >3 button types, else menu button | [Carbon](https://carbondesignsystem.com/components/button/usage/) (fetched) |
| >2 equal-priority buttons -> ALL neutral bg; many minor actions -> outline/subtle/transparent on all | Fluent 2 (fetched) |
| Filled=high, tonal/outlined=medium, text=low; too many buttons disrupts hierarchy | [Android/M3 buttons](https://developer.android.com/develop/ui/compose/components/button) (snippet) |
| Apple: ONE prominent (tinted) action, trailing side, only for Done/Submit-type | [Apple HIG Toolbars](https://developer.apple.com/design/human-interface-guidelines/toolbars.md) (fetched) |
| Grouped buttons same width (longest label) | Carbon |

### Where rare actions go (Open / Rescan / Re-read)
| Rule | Src |
|---|---|
| Order by importance; least important -> More menu; "include all in toolbar if possible, add More only if really needed" | Apple HIG |
| Quick-action icons only for primary contextual actions; overflow (...) for secondary; don't add multiple icon quick actions | [VS Code editor actions](https://code.visualstudio.com/api/ux-guidelines/editor-actions.md) (fetched) |
| Document-level commands (Duplicate, Rename, Export) = menu next to title, leading edge | Apple HIG |
| macOS: every toolbar item must ALSO exist in menu bar (toolbar can be hidden); not every menu item deserves a toolbar slot | Apple HIG |
| All commands findable in Command Palette | [VS Code UX](https://code.visualstudio.com/api/ux-guidelines/overview) (snippet) |
| Command bar: primary commands + "see more" [...]; primary moves to overflow when narrow; max 4 primary at 320px | [MS command bar](https://learn.microsoft.com/en-us/windows/apps/design/controls/command-bar) (fetched) |
| Hiding ALL actions "could confuse users" | MS command bar |

### Grouping / spacing
| Rule | Src |
|---|---|
| Group by function AND frequency; max 3 groups; navigation + critical actions in own visually distinct section | Apple HIG |
| Adjacent text-label buttons read as one -> insert fixed space; don't put text button next to symbol button in same group | Apple HIG |
| Separators between logical groups | MS command bar |
| Content/title LEFT, commands RIGHT, overflow far right | MS command bar |
| Recurring command keeps a consistent location | MS command bar |

### Icon-only vs labelled
| Rule | Src |
|---|---|
| Prefer recognizable symbols over text, EXCEPT actions symbols represent badly (e.g. "edit") | Apple HIG |
| Icon-only only for standard actions / space-constrained toolbars; ALWAYS tooltip; never for destructive | Carbon |
| Labels short, 1 word preferred | MS command bar |
| No borders on toolbar symbols; container gives affordance | Apple HIG |

### Shortcut display
| Rule | Src |
|---|---|
| Shortcuts only for most frequent commands; document in menus, toolbar tooltips, ONE help article | [MS Win32 keyboard](https://learn.microsoft.com/en-us/windows/win32/uxguide/inter-keyboard) (fetched) |
| Shortcut must never be the only way to do a task | MS Win32 |
| Context menus: do NOT show shortcuts | MS Win32 |
| Show near action or in tooltip; ONE shortcut shown per action; symbols for modifiers; not every action needs one | [GitLab Pajamas](https://design.gitlab.com/patterns/keyboard-shortcuts) (fetched) |
| Right-align in menus; DISTINCT styling vs label; just-in-time hints; don't expose all at once; prioritize frequent | [NN/g UI accelerators](https://www.nngroup.com/articles/ui-accelerators/) (fetched) |
| Format `Ctrl+A`, plus sign, no spaces | MS Win32 |

### Toggle (theme)
| Rule | Src |
|---|---|
| Toggle = 2 states; use text AND visible indicator change (icon/color) | Fluent 2 |
| Persistent header toggle minimal, theme is tangential to task; 2 states enough (2nd click returns to system) | [Lea Verou](https://lea.verou.me/blog/2026/dark-mode-toggles/) (fetched) |
| Quick toggle in header + full config in Settings; rarely-switched -> constant button is annoying | [Chrome dev](https://developer.chrome.com/docs/modern-web-guidance/guides/ui-components/dark-mode-toggle) (snippet) |

### Proximity (Next near content?)
| Rule | Src |
|---|---|
| Controls near the content they affect; scope must read clearly (row / section / page / global); page-level near title/toolbar | [NN/g closeness](https://www.nngroup.com/articles/closeness-of-actions-and-objects-gui/) (snippet only) |
| Icons too far from content were missed in tests | [NN/g contextual menus](https://www.nngroup.com/articles/contextual-menus-guidelines/) (snippet) |

### Analysis-app examples
- chess.com Game Review: one green primary CTA; Next/Retry/Hint stay with the board; settings behind gear / three-dot ([support](https://support.chess.com/en/articles/9363826-game-review-redesign), snippet). Coach text pinned at top ([news](https://www.chess.com/news/view/game-review-design-update), fetched, no button/shortcut detail).
- DaVinci Resolve / OBS / Figma: NOT verified. Do not cite.

## 2. Gaps / honesty
- M3 and Atlassian pages JS-rendered; M3 only via Android doc snippets.
- NN/g primary-vs-secondary URL 404.
- No source gives numeric "max N buttons in header"; closest: Apple max 3 groups, MS 4 primary at narrowest.
- Nothing specific on Next/Explain panel-vs-timeline beyond generic proximity.

## 3. Recommendation for our buttons (derived, not verbatim from sources)

Problem: 6 equal outlined buttons + filled Play = no hierarchy; maintenance actions as loud as review actions.

1. ONE primary: `Tiep [N]` filled, in the panel under the conclusion bubble (Fluent/Carbon: 1 per layout). If Play is also filled, demote one (Next filled, Play tonal/outlined) or accept Play as a different control family (out of scope).
2. `Giai thich` = secondary (outlined/tonal), same row, AFTER Next (primary left per Fluent). Same width (Carbon).
3. Header: move `Mo video khac`, `Quet lai video`, `Doc lai the` into ONE "..." overflow menu (or File menu). Shortcut right-aligned in menu rows (F3). Exception: empty state (no video loaded) shows one big Open button there only.
4. If something must stay visible in header: ghost/text style, not outlined (Fluent: many minor actions -> subtle).
5. Theme: icon-only ghost (sun/moon), tooltip "Theme [T]", far right, separated by space. 2-state click, 2nd click back to system.
6. Header max 3 groups: [file name left] | [overflow] | [theme right]. No row of 4 identical outlined buttons.
7. Shortcuts: drop inline `[N]`/`[F3]` text in labels. Show in tooltip (hover + focus), overflow-menu rows, and `?` overlay as the single cheat sheet. Exception: one muted `kbd` chip on Next (core loop key).
8. Keep Next/Explain next to the conclusion they act on (proximity); not in header.
9. Pill tabs are navigation: style distinct from action buttons so they are not a second "primary".
10. Every header action reachable by keyboard/menu (Apple menu-bar rule; Win32 "shortcut never only way").

## Unresolved
- Real menu bar (File/View) vs just "..." button? Menu bar lists shortcuts best; costlier in PyQt.
- How often are Rescan / Re-read used in demo? If often, keep Re-read visible.
- Resolve/OBS/Figma patterns unverified.
