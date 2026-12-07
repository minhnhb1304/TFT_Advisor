# EN draft-overlay analogs (non-TFT) — 2026-12-05
Tags: [V]=verified from fetched page, [I]=inferred/snippet only. No screenshots taken (docs text sufficient; Cloudflare-prone sites).

## 1. Arena Tracker (Hearthstone) drafting tab
Src: https://triodo.gitbook.io/arena-tracker-documentation/en/drafting-tab
- [V] 3 scoring sources shown beneath each card (Firestone, HSReplay, HearthArena); user picks preferred in Config.
- [V] HSReplay shown as "(Included% - Played%)" i.e. 2 numbers; Firestone 1 number.
- [V] Best card per source "surrounded with spikes" = outline/burst on highest score (single global best).
- [V] Score background fill encodes data volume (<2000 plays = low confidence) -> confidence via fill, not extra text.
- [V] Synergies listed as text under card (Patreon); mechanics added by card shown separately.
- [V] Deck score = avg of all 3 providers shown on main tab.
- Archetype: NOT per-archetype; class fixed per run, synergy = "vs current deck".
Src2 (snippet [I]): HearthArena overlay: crown on best of three; number in circle = score in-deck, tier = isolated rank. https://github.com/rembound/Arena-Helper

## 2. MTGA Draft 17Lands (unrealities/bstaple1 fork) - MTG Arena overlay
Src: https://github.com/unrealities/MTGA_Draft_17Lands
- [V] Table of cards in pack, customizable columns (right-click header) of 17Lands stats.
- [V] Colour-pair filter: Manual (e.g. UB), Auto (switches to your colour pair once lane clear), "All Decks" aggregate.
- [V] => ONE archetype view at a time on the overlay; not small multiples. Per-archetype comparison needs switching filter.
- [V] "Bomb" star on elite cards; "Brain" 0-100 VALUE score blends power, synergy, colour commitment, curve.
- [I] 17lands itself publishes per-colour-pair GIH WR on its site (card pages), not overlay.
- Could not verify Untapped.gg MTGA Draftsmith per-pair display (page text only: ratings adapt to picks). https://mtga.untapped.gg

## 3. Firestone Battlegrounds (hero pick) - closest to "per-plan score per option"
Src: https://github-wiki-see.page/m/Zero-to-Heroes/firestone/wiki/Battlegrounds-Meta-Stats-for-Heroes
- [V] Per-hero "impact" per tribe = avg placement with tribe minus global avg; lobby tribes (known) applied additively -> single projected number per hero.
- [V] "True rank" = avgPos + 3*SE penalises low-sample heroes (confidence folded INTO the number).
- [V] Limitation: impacts additive, no cross-tribe synergy.
- Lesson: context (lobby tribes) collapses per-archetype data to ONE number per option; archetype tables live in a separate meta tab, not on the offer.
- [I] HSReplay BG: similar tribe tables off-overlay (not verified).

## 4. Slay the Spire 1/2 reward tools
- Metabot card advisor https://metabot.gg/en/slay-the-spire-2/card-advisor [V]: 1 score per card (edge vs Skip, pct pts), character chosen once, optional deck input adds pairwise synergy (>=40 samples), Take/Skip verdict, High/Med/Low confidence label, Skip = baseline 0.
- Untapped StS2 overlay (snippet [I]): pick rate + winrate on card reward. Article 403. https://sts2.untapped.gg/articles/everything-new-for-slay-the-spire-2-on-untappedgg
- CommunityAssistant-style mods [I]: Pick% and Win% per card. No per-archetype tags found.
- Balatro/Monster Train: nothing found (not pursued).

## Cross-cutting answers
| Q | Finding |
|---|---|
| Per-archetype display | None of the verified tools show N archetype scores per card simultaneously. Pattern = pick one context (class/colour pair/deck) then ONE score per card. 17Lands tool: filter switch. |
| Multi-source | Arena Tracker is only one showing multiple numbers/card (3 providers) - source diversity, not archetype. User config picks which. |
| Best-for-deck vs overall | Arena Tracker: best outlined (spikes); deck-contextual score separate from tier. 17Lands tool: Auto mode flips "All Decks" -> colour pair as lane emerges; Brain score blends. |
| Ties/agreement | No tool documents tie handling. [I] single-best marking implies tie = one or both marked. |
| Confidence | Fill intensity (Arena Tracker), label (Metabot), SE penalty (Firestone). |
| Clutter feedback | NOT FOUND: Reddit-targeted search returned no complaints. Only indirect: Arena Tracker gates synergies/mechanics text; 17Lands tool lets users hide columns (implies density concern) [I]. |

## Takeaways for 3-plan card marker (inference)
1. Prior art favors 1 number + 1 best marker per card; our 3-plan-on-card is novel. Nearest: Arena Tracker's 3 sources under card (stacked small numbers).
2. Encode agreement cheaply: when all plans agree, show single marker; show per-plan marks only on disagreement (no analog found; our design call).
3. Put confidence in fill/opacity, not extra text.
4. Auto-switch context (17Lands Auto) analog = default to plan once inferred; but memory says never infer plan.

## Unresolved
- Actual screenshots of Untapped MTGA / 17lands overlay per-pair UI not obtained.
- No clutter user feedback; try reddit.com/r/lrcast, r/hearthstone directly.
- HSReplay BG overlay tribe display unverified.
