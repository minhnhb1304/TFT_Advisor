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


def test_level_3_at_2_1_is_deliberate_hold_not_slow() -> None:
    """2-1 cap 3 la co y giu vang/Reroll: khong chu "cham cap" (the + cau trang thai); diem giu nguyen."""
    scorer = TempoFitScorer(CONFIG)
    comp = scorer("DA_X", FEAT, state("2-1", 3))
    assert comp.detail["pace_delta"] == round(scorer.pace_weight, 3) and "chậm" not in comp.reason
    assert level_pace.pace_gap(2, 1, 3) == 0 and level_pace.pace_gap(2, 2, 3) == 1
    assert "level" not in state_effect._notable(state("2-1", 3))
    assert level_pace.level_milestone(2, 1) == 4          # moc cho loi khuyen len cap van la cap 4


def test_slow_phrase_and_score_use_the_same_gap() -> None:
    scorer = TempoFitScorer(CONFIG)
    for stage, level, gap in (("2-2", 3, 1), ("3-2", 3, 2), ("4-2", 5, 2), ("4-1", 4, 1)):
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


def test_reroll_view_has_no_slow_level_text_but_other_plans_keep_it() -> None:
    """Chu tren the o huong Reroll khong con "dang cham N cap"; diem khong doi; huong khac van noi."""
    from src.decision.augment_advisor import AugmentChoice
    from src.replay.viewmodel import SlotVM, StripVM, _without_pace, plan_strip, with_plan_reasons
    advisor = AugmentAdvisor(FeatureTable({"DA_X": FEAT}), config=CONFIG)
    st = state("3-2", 3)
    advice = advisor.rank_by_plan([AugmentChoice(["DA_X"])], st)
    general = advisor.rank([AugmentChoice(["DA_X"])], st).entries[0]
    assert any("chậm 2 cấp" in r for r in general.reasons)

    def shown(plan: str) -> list[str]:
        return _without_pace(general.reasons, advice.rankings[plan].entries[0])

    assert any("Còn 90 Máu" in r for r in shown("reroll")) and not any("chậm" in r for r in shown("reroll"))
    assert any("chậm 2 cấp" in r for r in shown("fast9"))
    slot = SlotVM(slot=0, name="X", api_name="DA_X", reasons=list(general.reasons))
    assert not any("chậm" in r for r in with_plan_reasons([slot], advice.rankings["reroll"])[0].reasons)
    strip = StripVM(shared=["Vì chậm 2 cấp, X được đánh giá cao hơn so với khi không xét trạng thái trận", "khác"])
    assert plan_strip(strip, "reroll").shared == ["khác"] and plan_strip(strip, "fast9") is strip
