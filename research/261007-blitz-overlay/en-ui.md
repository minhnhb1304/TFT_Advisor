# Blitz TFT overlay UI (EN)

Date 2026-10-07. Lang EN. 4 fetch cycles, but only 5 web searches ran: the session search cap was hit.
So no YouTube, Reddit, Blitz support or hotkey sources were found. Evidence = Blitz's own pages, CDN art, Wayback.
SAW = I viewed the image. TEXT = a page says so. Marketing art is zoomed crops, not full 1080p frames.

## Modules

| Module | Blitz copy (TEXT) | Listed 2026-10-07 | Confidence |
|---|---|---|---|
| Comps | "strongest unit comps and ideal items"; titled "TFT Set 18: Enchanted Wilds Comps Overlay" | yes | high |
| Leveling Info | "Monitor your XP and find out when it's a good time to level up" | yes | high |
| Matchup Tracking | "Keep track of opponents you've faced previously" | yes | high |
| Augment Info | "Get tier information on Augments offered in the game" | yes | high |
| Benchmarking, Champion Info, Item Combinations, Stream Info | listed until 2026-03-03 snapshot | no | medium: dropped from page, in-app state unknown |
| Opponent Tags | listed 2023-06 only | no | medium |
| Shop highlights, round timers, post-match overlay | not mentioned anywhere fetched | - | not found |

Sources: [overlays/tft](https://blitz.gg/overlays/tft), [tft/overlays](https://blitz.gg/tft/overlays), Wayback snapshots below.
Nothing fetched mentions the Unreal client. "Set 18" appears only in the Comps overlay title.

## Augment overlay timeline

| Date | Observation | Source | Confidence |
|---|---|---|---|
| 2023-06-05, 2024-09-21 | TEXT: "View live statistics on Augments offered in the game" | [WB 2023](https://web.archive.org/web/20230605231924/https://blitz.gg/overlays/tft), [WB 2024-09](https://web.archive.org/web/20240921144506/https://blitz.gg/overlays/tft) | high |
| 2024-11 | Riot removed augment data (Set 13) | repo: `research/261007-overwolf-overlay/verified-policy.md` (not re-fetched) | secondary |
| 2024-12-14, 2025-06-18 | Augment Info absent from the list | [WB 2024-12](https://web.archive.org/web/20241214065910/https://blitz.gg/overlays/tft), [WB 2025-06](https://web.archive.org/web/20250618054255/https://blitz.gg/overlays/tft) | high |
| 2025-12-29 | Back, reworded: "Get tier information on Augments" | [WB 2025-12](https://web.archive.org/web/20251229140406/https://blitz.gg/overlays/tft) | high |
| 2026-03-02 | New art `tft-augmentinfo-redux-v3.webp` uploaded (Last-Modified header) | CDN URL below | high |

## Augment card: before and after (SAW)

| | Old stats panel (`augment-info-overlay`, CDN 2023, OUTDATED) | Current tier badge (`redux-v3`, 2026-03) |
|---|---|---|
| Content | Header "RECOMMENDED WITH" + one round augment icon; 3 columns: 12% Pick Rate, 3.5 Avg Place, 33% Top 4 | Only: gold badge with "S" + the word "Tier" |
| Position | Own panel straddling the card's bottom edge, half on, half below | Inside the card, centred, in the empty band under the description |
| Size | About 80% of card width, aspect about 2.8:1 | About 1/3 of card width, one line, badge about 7% of card height |
| Surface | Translucent dark navy (card frame shows through), 1 gold border, small radius | No panel, no background, no border: sits on Riot's card art |
| Type | Header gold, uppercase, letter-spaced; value bold cyan (sampled `#30d6d3`) above bold white label | "Tier" bold white sans, about same cap height as the badge; "S" dark on gold |
| Badge shape | - | Square top, chevron-pointed bottom (shield), flat gold (sampled about `#feb32d`) |

No "recommended" label, win rate, pick rate or reason text in the current art. One card shown, so side-by-side emphasis across three cards is NOT evidenced.

## Other panels (SAW)

| Image | What is visible | Date |
|---|---|---|
| `composition-overlay` | Large centred dark panel, near-opaque, board faintly visible at top edge. Header: icon in circle + "Comps", button "View All Comps" top right. Comp row: red shield badge with "1", name "Vayne / Ashe", strip of 9 square unit icons with cost-coloured 1px borders, gold stars above, tiny item icons overlapping the bottom edge, rule-line labels "CORE" / "FLEX" under the strip, tabs "Highroll" / "Slowroll - Lvl8" top right, pin + collapse chevron. Tab bar: Overview (active = lighter filled pill), Units, Items, Augments, Leveling, each icon + label. Left: hex positioning board; rows "CARRIES", "LEVELING", "CAROUSEL" in small uppercase letter-spaced grey with gold icons. Right: chevron-shaped stepper Early / Lvl 8 (active, lighter) / Lvl 9 / Spatula, then board variants each labelled "Avg Place 3.3" | CDN 2025-04, art shows older set: possibly outdated |
| `mobi-blitz-overlay-2024` | Same panel, older: "BLITZ.GG" wordmark top left, gold "S" shield tier badge (same shape as the 2026 augment badge), extra tab "Early Comps", row "AUGMENTS" with 3 round icons, "PLAY CONDITIONS" row | 2024-02, OUTDATED |
| `leveling-info-overlay` | Small frosted-glass card docked left of the Buy XP button. 2 lines: coin icon + green "8" + small "/8" + "to level"; coin icon + "17 > 9". Light translucent grey, visible background blur, thin light border, rounded | CDN 2025-04 |
| `matchup-tracking-overlay` | Pills "Next Up" and "Last Played" hung under opponent portraits in the right-hand player list. Dark fill, thin gold border, bold white text, fully rounded | CDN 2025-04 |
| `benchmarking-overlay` | Frosted-glass panel over the board. Header "BLITZ.GG" + gear + collapse chevron. Section "VS LOBBY": "LVL 5 / 4", "BOARD VALUE 32 / 28"; hairline divider; "VS [rank icon]": "INTEREST 34 / 32". Own value bold cyan, comparison grey, labels uppercase grey | CDN 2025-04, delisted |
| `item-combinations-overlay` | Frosted-glass panel. Row of 9 component icons, selected one has a white outline. Row of 9 completed items, each with a small round component badge on its top edge. Below: bold white item name + grey description | CDN 2025-04, delisted |
| champion-info (not saved) | Dark card with champion splash fading in from the right, name with typed letters bold, 2 trait rows with hex icons, 5 item icons, angled corner tab "20%"; search bar below with gear and clear | delisted |
| stream-info (not saved) | Dark bar: rank emblem overhanging left edge, name, rank in rank colour, LP, divider, gold "1.4" over "Avg Place"; row of rounded squares for last placements, 1st gold, 2nd silver, 3rd bronze, rest dark | delisted |

Image URLs: `https://blitz-cdn.blitz.gg/blitz/ui/img/homepage/tft/<name>.webp`, and
`https://images.mobi.gg/uploads/2024/02/blitz-overlay.webp`. Local copies: `img/*.png` (8 files).

## Patterns a designer can take

| Pattern | Evidence |
|---|---|
| Two surface styles: opaque dark for the big comps panel, frosted glass for small HUD widgets | SAW, 5 images |
| Widgets dock next to the game element they explain (XP button, portrait, augment card) | SAW |
| Own value in cyan, comparison in grey; gold reserved for tier and headers | SAW |
| Micro-labels uppercase, letter-spaced, muted; values bold | SAW |
| Tier = small shield badge with a letter, not a coloured row | SAW 2024 + 2026 |
| Gear + collapse chevron in the widget header | SAW benchmarking only |

## Contrast

| Tool | Observation | Source | Confidence |
|---|---|---|---|
| TFT Academy | TEXT: overlay has "recommended augments and items", an "augment hide button" (v0.9.6, 2026-06-07), movable HUD elements (v0.9.21). Layout on the augment screen not described; its one in-game image is too small to read | [changelog](https://tftacademy.com/overlay/updates), [overlay](https://tftacademy.com/overlay) | medium |
| MetaTFT | TEXT: store page advertises "live augment stats", updated 2026-10-06. SAW: its 4 store screenshots are desktop windows from an older set; none shows the augment screen | [Overwolf store](https://www.overwolf.com/app/metatft.com-metatft) | low |

## Unresolved

- Hotkeys, hover/expand behaviour, animations: no source found.
- True size and position at 1920x1080: only zoomed marketing crops exist. Needs a real capture.
- How all three cards look together, and whether the best one gets extra emphasis.
- Whether tiers lower than S use other badge colours in the overlay.
- Whether delisted modules still ship in the app; which modules work on the Unreal client.
- No video or Reddit evidence: search cap. `support.blitz.gg` blocks automated fetch.
- mobi.gg article is dated 2026-07-28 but its content is Set 10 era; its Blitz feature list is stale.

## Related

- [Gamer UI palette (EN)](../260918-gamer-ui-palette/en-palette.md)
- [UI tokens](../../docs/playtest-fixes/ui-tokens.md)
- [Overwolf policy, verified](../261007-overwolf-overlay/verified-policy.md)
