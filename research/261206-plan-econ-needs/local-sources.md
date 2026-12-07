# Local sources: per-plan economy needs at 3-2 and 4-2

Read-only extraction, 2026-12-06. Nothing under `src/` or `config/` was modified.
Paths are relative to `D:\workspace\TFT_Agent`.

Short names for sources:

- **EN** = `research/261113-tft-leveling-rules/en-leveling.md`, row names in quotes (BM = BunnyMuffins Set 18, Moba = Mobalytics).
- **ZH** = `research/261113-tft-leveling-rules/zh-leveling.md`.
- **VI** = `research/261113-tft-leveling-rules/vi-leveling.md`.
- **SUM** = `research/261113-tft-leveling-rules.md` (summary: level table lines 14-21, HP table lines 30-37).
- **PDF** = `local_docs/economy_in_tft/TFT_Economy_Report_EN.pdf` (52 pages, text read with pdftotext).
- **YAML** = `config/scoring_weights.yaml`.

## 0. What the PDF does and does not contain

- It is an interest-tax model for 1-1 to 4-1. It has **no per-plan thresholds**.
- No per-plan level, gold or HP rules appear in it. It does not mention fast 8, fast 9 or reroll as plans.
- Usable numbers from it:
  - p3 quotes the folk rule "Level 6 at 3-2, level 7 at 3-5, level 8 at 4-2". This is the standard curve, not a derived result.
  - p14-15: leveling to 4 at 2-1 (4g, from G=10) costs 8g true (shadow price 2.0). Leveling to 5 at 2-2 (8g) costs 17g true.
  - p47-50 (Appendix 1): from 10g at 2-1 with no spending, 50g is reached in 5 rounds (2-7, 53g). Any spending delays it. The 3-5 "stalled" case is on p49.
  - p50: 50g is the "economic safety line". Spending that keeps gold at or above 50 costs zero interest tax.
  - p46: the report itself says health and placement are the real objective, and it gives no HP rule.
- Page numbers are the printed numbers. The TOC is on PDF page 1.

## 1. Plan x stage requirements (best local source per cell)

Level is the level the player should have reached at that checkpoint. "Roll" is the gold floor or roll amount.
Plan names map to the YAML `plan_fit.plans`: `fast9` = "F9", `fast8` = routes `fast8`+`standard`, `reroll` = `reroll1/2/3`.

### fast9

| Stage | Level | Gold | HP floor | Roll amount | Source |
|---|---|---|---|---|---|
| 3-2 | 6 (win streak: 6 at 3-1). Lose streak: 6 at 3-2. | none given | none | none (no manual roll) | EN "Standard / Fast 8-9, win streak" and "...lose streak" rows (lines 18, 20); SUM line 14-15. VI line 35: "never manually roll with gold" (FPT Shop) |
| 4-2 | 8 (win streak: 8 at 4-2; lose streak: 8 at 4-1). Level 9 only at 4-5 with an econ augment, else 5-2 (or 5-5). | keep gold high after leveling to 8. Snippet "40 or 50 gold leftover" (EN "Which plan am I on" table, source unclear). Interest cap 50 (PDF p50). | **> 40** at level 8 before pushing 9 (VI line 36, FPT Shop). **>= 60** to save for 8/9, **< 40** drop the idea (ZH line 29; SUM line 32). ">= 50 for 9" (ZH line 32, snippet). | none. Roll "only if needed to stabilize" (VI line 36) | as listed |
| 4-5 | 9 with econ augment (win or lose streak) | econ augment | none | none | EN lines 19, 21 |
| 5-2 | 9 (default) | none | none | none | EN line 18 |

- Also for 4-2 under fast 9 with a lose streak: "~50-60 HP deficit" (EN line 20). That is a description, not a floor.

### fast8 (standard curve)

| Stage | Level | Gold | HP floor | Roll amount | Source |
|---|---|---|---|---|---|
| 3-2 | 6 (win streak: 6 at 3-1; "aggressive": 6 at 3-1) | none | none | none | EN lines 18, 20; Moba "Aggressive leveling" row |
| 3-5 | 7 (win streak needs 30g+; lose streak needs 40g+) | **30g+ (win), 40g+ (lose)** | none | ~30g left to roll at 7 (ZH line 26) | EN lines 18, 20; ZH line 26 |
| 4-2 | 8 (lose streak: 8 at 4-1; mixed: 4-2 or 4-5) | none | **< 40**: forced to stay 7 and roll (ZH line 27). **>= 60**: save for 8 (ZH line 29). Stage 4: "not allowed to take 20 damage a fight" (EN line 18). | "roll a little to stabilize" at 4-2 (EN line 18). Number: after L8 roll 20-30g (ZH line 24, comp guide). Standard "roll to 32 so you still reach 40" (VI line 31). | as listed |
| Older curve (pre-18.2) | 7 at 4-1, 8 at 5-1 | none | none | none | EN "Standard (older curve)" row; superseded by patch 18.2 XP cut (SUM line 44 table) |

### reroll

| Variant | 3-2 | 4-2 | Gold / roll amount | HP | Source |
|---|---|---|---|---|---|
| reroll1 (1-cost) | level 4, or natural 5. No XP bought. | level 4-5 (EN line 27: 6 at 3-5, 7 early stage 4) | Roll down at 3-1 to **>= 32g** (BM) or **~20g** (Moba). Then slow roll. | stage 2: don't fall to 60 HP; **60-80 HP ideal** (VI line 23) | EN lines 26-27; VI lines 21-25; ZH line 36 |
| reroll2 (2-cost) | **6**, "level to 6 on 3-2 and roll to stabilize". Roll to 2-star the board. | level 6 stays through stage 4. 7 by 4-5. 3-star carry hunted at 4-2 (ZH line 37). | slow roll: hold > 50, spend only the excess (EN line 38) | greedy 3-5 only "if ahead on life" (EN line 32) | EN lines 31-32; SUM line 17; ZH lines 37-38 |
| reroll3 (3-cost) | 6, roll to 2-star the carry (Moba) | **7** (7 at 3-5 with 40g+ or an econ augment, else 4-1). 8 only at 5+. | roll above 50 for the 3-cost (ZH line 43, snippet) | none | EN lines 34-36; SUM line 18 |

### HP rules that apply to every plan (general)

| Rule | Value | Source |
|---|---|---|
| Hold-gold line | "bank as much gold as you have HP" | EN line 40 (BlogOfLegends 2020, summarized fetch) |
| Slow roll floor | > 70 HP: roll to ~30g. < 50 HP: roll to ~10g. < 20 HP: abandon slow roll. | EN line 39 |
| Standard stage 4-5 | > 50 HP build econ. ~30 HP spend and roll to 30g. | EN line 40 |
| Set 18 generic | > 50 HP greedy. < 30 HP roll. | EN, metabot row (low authority) |
| Stage-4 roll floor | healthy (40+): ~40-50g. Low: ~20-30g. | EN, dtgre row (snippet only, S16) |
| ZH thresholds | >= 60 save for 8. < 40 give up 8, keep rolling. Entering stage 4 under 50 = nearly lost. 30 = error margin. | SUM lines 30-37; ZH lines 10, 29-30 |
| Hyper roll | "above 60 health with a real board is fine; at 20 it is a coin flip" | EN, metabot slow-vs-hyper row |
| Cash floor | keep >= 10g (interest) | ZH line 32 (snippet) |

None of the HP rules is a Set 17/18 number from a high-authority source. SUM line 7 and "Câu hỏi mở" 1 say this explicitly.

## 2. Numbers already in code (`config/scoring_weights.yaml`)

| Key | Value | YAML line | What it does |
|---|---|---|---|
| `econ_fit.stage_curve` | [1.0, 1.0, 0.8, 0.5, 0.25, 0.1] (index 0 = stage 1) | 66 | decay of econ value by stage |
| `econ_fit.interest_cap_gold` | 50 | 69 | `$` chip shows only when gold < 50 (`research/261206-open-plan-questions/evidence.md` line 35) |
| `econ_fit.poor_gold` | 20 | 70 | "poor" cut-off in `econ_fit.py:56` |
| `econ_fit.gold_swing` | 0.10 | 71 | gold-state adjustment |
| `econ_fit.loss_streak` / `loss_streak_bonus` / `loss_streak_min_hp` | 3 / 0.08 / 40 | 72-74 | loss-streak bonus only if HP >= 40 |
| `tempo_fit.low_hp` / `high_hp` | 35 / 70 | 82-83 | scaling penalty under 35, greed bonus over 70 |
| `tempo_fit.level_pace` | [3, 5, 6, 7, 8, 9] (index 0 = stage 1) | 85 | level cap per stage: 3-2 -> 6, 4-2 -> 7, 5 -> 8. This is one curve for all plans. |
| `tempo_fit.pace_weight` | 0.15 | 86 | weight |
| `plan_fit.plans.fast9` | eco +0.20, power 0.0, `min_hp: 40` | 105-112 | only per-plan HP floor in code (matches FPT Shop / ZH "40") |
| `plan_fit.plans.fast8` | eco -0.10, power +0.20, routes `fast8`, `standard` | 113-119 | no gold, level or HP threshold |
| `plan_fit.plans.reroll` | eco 0.05, power 0.05; from stage 4: eco -0.10, power +0.20 | 120-129 | "from stage 4 the reroll deck has rolled out" |
| `plan_fit.plans.cash` | eco +0.20; `short_on_cash: true` | 130-137 | situation plan, no thresholds |

- The YAML comment at line 90 says every plan number is a prior from a player's rules, not fitted (only 15 dev screens).
- `docs/directional-augment/implementation-plan.md` line 63 lists "A: read from HUD (gold left after buying XP to the plan's target level vs a threshold)" as **needs research**. It names the 4-2 dev gold values 29, 28, 6, 14, 25 and says gold at 4-2 depends on each player's interest habit.
- `docs/directional-augment/plan-conditioned-advice.md` line 12 says fast 8 and fast 9 look the same at 4-2 (level 7, > 50 gold). They differ only by rolling at 8 vs 9 after 4-2. Line 52: fast 9 "keeps interest, goes to 8 with the gold above 50, then straight to 9, usually after 4-4".
- `docs/directional-augment/plan-conditioned-advice.md` line 53: "going to 9 at 4-2 needs 2 very strong econ augments + a long streak".

## 3. Observed HUD at 3-2 and 4-2 (labeled games)

Source: `data/eval/playtest/*.json`, `screens[].hud` for `stage` 3-2 and 4-2. `plan.route` from the same file.
Status `verified` means the label was reviewed. `draft` means no review yet, and none of the draft files has a `plan.route`.
`xp` is current/needed. `st` is the streak (negative = loss streak). `n/a` = field missing.

### Verified games with a route (the usable set)

| Game | plan.route | Place | 3-2: gold / level / xp / HP / st | 4-2: gold / level / xp / HP / st |
|---|---|---|---|---|
| dat_01 | fast9 | 2 | 40 / 5 / 6 of 20 / 96 / +2 | 53 / 7 / 34 of 56 / 76 / -2 |
| minh_03 | fast9 | 1 | 50 / 5 / 18 of 20 / 100 / +6 | 80 / 7 / 6 of 56 / 88 / -1 |
| minh_05 | fast9 | 1 | 46 / 5 / 2 of 20 / 87 / -1 | 62 / 7 / 8 of 56 / 66 / +3 |
| minh_11 | fast9 | 8 | 50 / 5 / 2 of 20 / 75 / -3 | 81 / 7 / 18 of 56 / 35 / -3 |
| minh_06 | fast8 | 4 | 30 / 5 / 6 of 20 / 87 / -2 | 53 / 7 / 30 of 56 / n/a / +1 |
| minh_12 | fast8 | 4 | 50 / 5 / 18 of 20 / 62 / -6 | 54 / 7 / 46 of 56 / 53 / +4 |
| minh_04 | reroll1 | 4 | 55 / 4 / 8 of 10 / 73 / +1 | 62 / 7 / 2 of 56 / 53 / +2 |
| minh_14 | reroll1 | 1 | 52 / 4 / 8 of 10 / 79 / -1 | 46 / 5 / 10 of 20 / 62 / +2 |
| chien_01 | reroll3 | 4 | 52 / 5 / 14 of 20 / 71 / +1 | 59 / 7 / 16 of 56 / 40 / +1 |
| minh_13 | reroll3 | 8 | 55 / 5 / 2 of 20 / 65 / +1 | 52 / 7 / 6 of 56 / 20 / -1 |

- No labeled game has route `reroll2`. No labeled game has route `standard`.
- `minh_04` (reroll1) reached level 7 at 4-2. This does not match the "level 4-5" rule for 1-cost reroll. It looks like a plan switch (`plan.since` is `null` in the file, so the switch is not recorded).

### Draft games without a route (HUD only, plan unknown)

| Game | 3-2: gold / level / HP / st | 4-2: gold / level / HP / st |
|---|---|---|
| Screen-recorder_..17-43-52 | 55 / 4 / 88 / -1 | 62 / 6 / 78 / +3 |
| Screen-recorder_..22-26-36 | 53 / 5 / 73 / +1 | 57 / 7 / 73 / +6 |
| maris_01 | 40 / 5 / 94 / +4 | 30 / 7 / 74 / -1 |
| maris_02 | 30 / 5 / 91 / +1 | 52 / 7 / n/a / +1 |
| maris_03 | 40 / 5 / 81 / -3 | 15 / 5 / 61 / -2 |
| maris_04 | 41 / 6 / 93 / +5 | 51 / 7 / 83 / +1 |
| maris_05 | 50 / 6 / 59 / -6 | 20 / 8 / n/a / +1 |
| maris_06 | n/a / n/a / 36 / -1 | 20 / 8 / 17 / +1 |
| maris_07 | 41 / 4 / 94 / +1 | 50 / 5 / 65 / -2 |
| maris_08 | 53 / 5 / 59 / -6 | 3 / 8 / n/a / +1 |
| minh_07 | 50 / 5 / 81 / -1 | 56 / 7 / 69 / +4 |
| minh_08 | 34 / 6 / n/a / +6 | 51 / 7 / 100 / +11 |

### What the observed data shows

| Plan | 3-2 level | 3-2 gold | 4-2 level | 4-2 gold | 4-2 HP |
|---|---|---|---|---|---|
| fast9 (4 games) | 5 in all four | 40-50 | 7 in all four | 53-81 | 35-88 |
| fast8 (2 games) | 5 | 30-50 | 7 | 53-54 | 53 (one n/a) |
| reroll1 (2 games) | 4 | 52-55 | 7 and 5 | 62 and 46 | 53-62 |
| reroll3 (2 games) | 5 | 52-55 | 7 | 52-59 | 20-40 |

- Every game is **below** the written standard curve at 3-2 (guides say 6; the games show 5) and at 4-2 (guides say 8; the games show 7).
  The code's `level_pace` [.., 6, 7, ..] for stage 3 and 4 matches the written curve. Players in the data are one level lower.
- fast9 and fast8 are indistinguishable by level at 4-2 (confirmed by `plan-conditioned-advice.md` line 12). Gold at 4-2 differs a little: fast9 53-81, fast8 53-54.
- The `docs/directional-augment/implementation-plan.md` line 63 dev numbers (29, 28, 6, 14, 25) are gold left after buying XP to the target level. They are not in the HUD data. Only the raw HUD gold is.

## 4. Gaps (cells with no local source)

| Cell | Gap |
|---|---|
| Any plan, 3-2, gold | Only the "50g interest cap" (PDF p50, YAML line 69) and BM "32g" (reroll1 roll-down floor at 3-1). No per-plan gold target at 3-2. |
| fast8, 3-2 / 4-2, HP floor | No number. Only ZH "< 40 stay at 7 and roll", "60+ save for 8" (Set 10.3 era, 2020). |
| fast8, 4-2, roll amount | Only ZH comp guide "after L8 roll 20-30g" and VI "32g". No Set 18 source. |
| fast9, 3-2 | No gold or HP rule. Level is inferred from the standard curve only. |
| fast9, 4-2, gold | Only an unverified snippet "40 or 50 gold left after leveling". A verified source for "level 9 needs X gold at 4-2" does not exist locally (Mobalytics fast-9 page returned 403, `en-leveling.md` "Unresolved"). |
| fast9, 4-2, level | Level 8 comes from BM tables. Level 9 at 4-2 is said to need 2 very strong econ augments (`plan-conditioned-advice.md` line 53), but there is no number. |
| reroll, 3-2 / 4-2, HP | The 60-80 HP and 70/50/20 HP rules are from 2020 or a Vietnamese 2021 guide. No Set 17/18 source. |
| reroll2, 4-2 | Level and gold are written (6, slow roll > 50), but no labeled reroll2 game exists to check them. |
| standard, any | No labeled game with route `standard`. |
| XP: "short on XP" | The HUD gives xp and xp_needed. The XP cost to the plan's target level is not stored anywhere as a per-plan table. Level 7 to 8 costs 56 XP and 8 to 9 costs 64 after patch 18.2 (EN "Patch context", summarized fetch). Level 5 to 6 costs 36 XP, 6 to 7 costs 56, 7 to 8 costs 68 in the HUD data (`maris_05` shows xp needed 36 at level 6, 68 at level 8; `minh_*` show 56 at level 7). These XP numbers conflict: the HUD shows 68 for level 8, the 18.2 note says 64. Check which is right before using either. |
| Gold cost to buy XP to the target | Never written as a formula anywhere local. Buying XP costs 4g per 4 XP (standard TFT), but no local file states this. |
| HP: Set 18 numbers | None from a high-authority source (SUM "Câu hỏi mở" 1). The only code value is `fast9.min_hp: 40` (YAML line 112), and it is a guess. |
| Roll amount at 3-2 / 4-2 per plan | No cell has a number backed by a labeled game. The labeled games record only the HUD at the augment screen, not what was rolled afterward. |

## Related

- [Leveling rules summary](../261113-tft-leveling-rules.md)
- [Open plan questions](../261206-open-plan-questions/evidence.md)
- [Plan-conditioned advice](../../docs/directional-augment/plan-conditioned-advice.md)
