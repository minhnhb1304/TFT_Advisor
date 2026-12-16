"""Fast 9 theo so loi kinh te dang cam + nhip kinh te (nguoi choi 2026-12-13, config that).

  0 loi kinh te          -> loi kinh te (can it nhat 1 de len 9)
  1 loi kinh te          -> dung nhip: trung tinh; cham nhip: loi kinh te
  >= 2, hoac 4-2 > 70 Mau -> dung nhip: loi combat; cham nhip: loi kinh te
  Nhip: thieu < 10 vang so voi `need` = dung, >= 20 = cham, o giua tang dan.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from src.decision.scoring import PlanFitScorer, PlanSettings, ScoringConfig
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = PlanSettings.from_config(ScoringConfig.load(ROOT / "config" / "scoring_weights.yaml"))
PLANS = {p.key: p for p in SETTINGS.plans}

ECO = AugmentFeature(api_name="ECO", name="Eco", category="econ", categories=["econ"],
                     econ_value=3, econ_type=["gold"], tempo="immediate")
COMBAT = AugmentFeature(api_name="COMBAT", name="Combat", category="combat", categories=["combat"],
                        tempo="immediate")
HELD_ECO = AugmentFeature(api_name="HELD", name="Held", category="econ", categories=["econ"],
                          econ_value=3, econ_type=["gold"])


def state(gold: int, hp: int = 60) -> GameState:
    # 4-2, da cap 8: can con 40 vang -> thieu = 40 - gold
    return GameState(stage="4-2", level=8, xp=0, xp_needed=68, gold=gold, hp=hp)


def fit(feature: AugmentFeature, s: GameState, held: int = 0, plan: str = "fast9", gold_now: int = 0,
        tiers: tuple[int, ...] = ()):
    """`held` loi eco bac vang (2 diem) hoac `tiers` = bac tung loi eco da cam."""
    eco = [replace(HELD_ECO, tier=t) for t in tiers] or [replace(HELD_ECO, tier=2)] * held
    return PlanFitScorer(SETTINGS)(feature.api_name, feature, s, PLANS[plan], held=eco, gold_now=gold_now)


def test_committed_fast9_rule_values():
    f9 = PLANS["fast9"]
    assert f9.eco_min == 1 and f9.pace == (10, 20)
    assert f9.combat_turn.eco_cap == 3.5 and f9.combat_turn.tier_points == {1: 1, 2: 2, 3: 3}
    assert f9.combat_turn.hp_above == 70 and f9.combat_turn.hp_stage == 4
    assert SETTINGS.shortage_min == 10


@pytest.mark.parametrize("gold,slow", [(38, 0.0), (30, 0.0), (25, 0.5), (20, 1.0), (5, 1.0)])
def test_slowness_ramps_from_10_to_20_gold_short(gold, slow):
    assert SETTINGS.slowness(state(gold), PLANS["fast9"]) == pytest.approx(slow)


def test_unread_gold_is_half_slow_and_plans_without_pace_keep_old_behaviour():
    unread = GameState(stage="4-2", level=8, gold=0, hp=60, unread=("gold",))
    assert SETTINGS.slowness(unread, PLANS["fast9"]) == 0.5
    assert SETTINGS.slowness(state(38), PLANS["fast8"]) == 1.0


def test_no_eco_held_keeps_eco_priority_even_on_pace():
    assert fit(ECO, state(38)).score > 0.5
    assert "nên có ít nhất 1 lõi kinh tế" in fit(COMBAT, state(38)).reason


def test_one_eco_held_eco_counts_only_when_behind():
    on, mid, behind = (fit(ECO, state(g), held=1).score for g in (38, 25, 15))
    assert on == pytest.approx(0.5) and on < mid < behind
    assert "giờ ưu tiên sức mạnh hơn" in fit(ECO, state(38), held=1).reason


def test_two_eco_held_turns_to_combat_only_on_pace():
    on = fit(COMBAT, state(38), held=2)
    behind = fit(COMBAT, state(15), held=2)
    assert on.score > behind.score
    assert "nên thêm sức mạnh" in on.reason
    assert "cần thêm sức mạnh giao tranh" not in on.reason          # khong lap cau cua luat no suc manh
    assert "nên thêm sức mạnh" not in behind.reason


@pytest.mark.parametrize("tiers,turns", [((1, 1), False), ((1, 2), False), ((3,), False), ((2, 2), True),
                                         ((3, 1), True)])
def test_held_econ_by_tier_turns_to_combat_from_3_5(tiers, turns):
    """Nguoi choi 2026-12-16: bac 1 / vang 2 / KC 3; held_econ = bac x econ_value / 3 (econ_value 3); 1 moc 3,5, het vung phan van."""
    on = fit(COMBAT, state(38), tiers=tiers)
    assert (on.score > 0.5) is turns
    assert ("nên thêm sức mạnh" in on.reason) is turns


def test_high_hp_at_4_2_turns_to_combat_on_pace():
    assert fit(COMBAT, state(38, hp=80)).score > fit(COMBAT, state(38, hp=60)).score
    assert "Còn 80 Máu" in fit(COMBAT, state(38, hp=80)).reason
    assert fit(COMBAT, state(15, hp=80)).score == fit(COMBAT, state(15, hp=60)).score


def test_shortage_bonus_starts_at_10_gold_short():
    # F8 4-2 can cap 8 + 30 vang
    assert fit(ECO, state(25), plan="fast8", gold_now=32).detail["shortage_bonus"] == 0           # thieu 5
    assert fit(ECO, state(20), plan="fast8", gold_now=32).detail["shortage_bonus"] > 0            # thieu 10
