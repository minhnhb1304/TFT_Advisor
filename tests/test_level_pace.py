"""Nhip len cap chuan: MOT nguon (config tuning.tempo_fit.level_milestones), diem va chu cung mot moc."""

from __future__ import annotations

import yaml

from src.decision import level_pace, rules_engine, state_effect
from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import TempoFitScorer
from src.decision.scoring.types import ScoringConfig
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable

CONFIG = ScoringConfig.load("config/scoring_weights.yaml")
FEAT = AugmentFeature(api_name="DA_X", name="X", tier=2, category="combat", econ_value=0, tempo="immediate")


def state(stage: str, level: int, **kw) -> GameState:
    return GameState(stage=stage, level=level, hp=90, **kw)


def test_milestones_are_the_measured_ones() -> None:
    """2-1 cap 4, 3-2 cap 5, 4-2 cap 7 (so do van that cua nguoi choi); 5-1 cap 8, 6-1 cap 9 giu nhu cu."""
    at = level_pace.level_milestone
    assert [at(2, 1), at(2, 5), at(3, 1), at(3, 2), at(4, 1), at(4, 2), at(5, 1), at(6, 1)] == [4, 4, 4, 5, 5, 7, 8, 9]
    assert at(1, 4) == 3


def test_config_is_the_only_copy() -> None:
    raw = yaml.safe_load(open("config/scoring_weights.yaml", encoding="utf-8"))["tuning"]["tempo_fit"]
    assert "level_pace" not in raw
    assert level_pace.shipped_milestones() == level_pace.parse(raw["level_milestones"])
    assert TempoFitScorer(CONFIG).milestones == level_pace.shipped_milestones()
    assert TempoFitScorer(ScoringConfig.default()).milestones == level_pace.shipped_milestones()
    assert not hasattr(state_effect, "NEUTRAL_LEVEL_PACE")
    # Loi khuyen len cap doc cung bang (giai doan 2-5).
    assert rules_engine.LEVEL_TARGETS == {2: (4, "2-1"), 3: (5, "3-2"), 4: (7, "4-2"), 5: (8, "5-1")}


def test_level_4_at_2_1_is_on_pace_so_no_slow_phrase() -> None:
    scorer = TempoFitScorer(CONFIG)
    on_pace = scorer("DA_X", FEAT, state("2-1", 4))
    assert on_pace.detail["pace_delta"] == 0 and "chậm" not in on_pace.reason


def test_slow_phrase_and_score_use_the_same_gap() -> None:
    scorer = TempoFitScorer(CONFIG)
    for stage, level, gap in (("2-1", 3, 1), ("3-2", 3, 2), ("4-2", 5, 2), ("4-1", 4, 1)):
        comp = scorer("DA_X", FEAT, state(stage, level))
        assert f"chậm {gap} cấp" in comp.reason, (stage, level)
        assert comp.detail["pace_delta"] == round(scorer.pace_weight * min(gap, 2), 3)


def test_state_effect_neutral_level_follows_the_same_milestone() -> None:
    assert state_effect.neutral_state(state("3-2", 3)).level == 5
    assert "level" in state_effect._notable(state("3-2", 3))
    assert "level" not in state_effect._notable(state("2-1", 4))


def test_reroll_score_does_not_count_low_level_as_slow() -> None:
    """Reroll giu cap thap co y: diem huong Reroll khong bi cong phan cham nhip, huong Fast van bi."""
    from src.decision.augment_advisor import AugmentChoice
    table = FeatureTable({"DA_X": FEAT})
    advisor = AugmentAdvisor(table, config=CONFIG)
    low, ok = state("3-2", 3), state("3-2", 5)
    choices = [AugmentChoice(["DA_X"])]

    def totals(st):
        advice = advisor.rank_by_plan(choices, st)
        return {k: advice.rankings[k].entries[0].total for k in ("fast9", "reroll")}

    behind, on_pace = totals(low), totals(ok)
    # Lõi immediate: cham nhip lam diem tempo TANG (cap bach hon) o Fast; Reroll thi giu nhu luc dung nhip.
    assert behind["fast9"] != on_pace["fast9"]
    scorer = advisor.scorers["tempo_fit"]
    assert scorer("DA_X", FEAT, low, ignore_pace=True).score == scorer("DA_X", FEAT, ok).score
