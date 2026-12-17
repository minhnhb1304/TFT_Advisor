"""Nhip len cap chuan: MOT nguon (config tuning.tempo_fit.level_ups), diem va chu cung mot moc."""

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


def test_round_start_levels_are_the_measured_ones() -> None:
    """Cap DAU vong (man chon loi) suy ra tu bang vong len cap; khop 7/7 moc do duoc o video dev."""
    at = level_pace.round_start_level
    assert [at(2, 1), at(2, 5), at(3, 2), at(3, 5), at(4, 1), at(4, 2), at(4, 5), at(5, 1)] == [3, 4, 5, 6, 7, 7, 8, 8]
    assert at(1, 4) == 3


def test_config_is_the_only_copy() -> None:
    raw = yaml.safe_load(open("config/scoring_weights.yaml", encoding="utf-8"))["tuning"]["tempo_fit"]
    assert "level_pace" not in raw and "level_milestones" not in raw
    assert level_pace.shipped_level_ups()["fast"] == level_pace.parse(raw["level_ups"]["fast"])
    assert TempoFitScorer(CONFIG).level_ups == level_pace.shipped_level_ups()["fast"]
    assert TempoFitScorer(ScoringConfig.default()).level_ups == level_pace.shipped_level_ups()["fast"]
    assert not hasattr(state_effect, "NEUTRAL_LEVEL_PACE") and not hasattr(rules_engine, "LEVEL_TARGETS")
    assert not hasattr(level_pace, "HOLD_ROUND")
    assert set(raw["level_ups"]) == {"fast", "reroll1", "reroll2", "reroll3"}


def test_level_up_rounds_gold_and_deadline() -> None:
    assert level_pace.level_up_at(2, 1) == level_pace.LevelUp(4, "")
    assert level_pace.level_up_at(3, 2) == level_pace.LevelUp(6, "40–50")
    assert level_pace.level_up_at(3, 5) == level_pace.LevelUp(7, "40")
    assert level_pace.level_up_at(3, 3) is None
    assert level_pace.deadline() == level_pace.Deadline((4, 1), 7, 50)


def test_level_3_at_2_1_is_on_pace() -> None:
    """2-1 vao o cap 3 (9/9 video): khong cham, khong cong cap bach, khong chu "cham cap"."""
    scorer = TempoFitScorer(CONFIG)
    comp = scorer("DA_X", FEAT, state("2-1", 3))
    assert comp.detail["pace_delta"] == 0 and "chậm" not in comp.reason
    assert level_pace.pace_gap(2, 1, 3) == 0 and level_pace.pace_gap(2, 2, 3) == 1
    assert "level" not in state_effect._notable(state("2-1", 3))


def test_slow_phrase_and_score_use_the_same_gap() -> None:
    scorer = TempoFitScorer(CONFIG)
    for stage, level, gap in (("2-5", 3, 1), ("3-2", 3, 2), ("4-2", 5, 2), ("4-1", 6, 1)):
        comp = scorer("DA_X", FEAT, state(stage, level))
        assert f"chậm {gap} cấp" in comp.reason, (stage, level)
        assert comp.detail["pace_delta"] == round(scorer.pace_weight * min(gap, 2), 3)


def test_state_effect_neutral_level_follows_the_same_milestone() -> None:
    assert state_effect.neutral_state(state("3-2", 3)).level == 5
    assert state_effect.neutral_state(state("2-1", 3)).level == 3
    assert "level" in state_effect._notable(state("3-2", 3))
    assert "level" not in state_effect._notable(state("3-2", 5))


def level_advice(stage: str, level: int):
    return rules_engine.EconomyRules._level_advice(state(stage, level))


def test_level_advice_names_this_rounds_level_up_and_the_deadline() -> None:
    a = level_advice("2-1", 3)
    assert "cấp 4" in a.message and "mua Kinh nghiệm 1 lần" in a.message and a.message.kind == "advice_level_up"
    a = level_advice("3-2", 5)
    assert str(a.message) == "Nên lên cấp 6 vòng này, giữ 40–50 vàng"
    assert "cấp 7" in level_advice("3-5", 6).message and "giữ 40 vàng" in level_advice("3-5", 6).message
    late = level_advice("3-6", 6)
    assert late.message.kind == "advice_level_deadline"
    assert str(late.message) == "Muộn nhất 4-1 phải lên cấp 7 và còn 50 vàng"
    assert level_advice("3-6", 7).message.kind == "advice_level_ok"
    assert level_advice("3-2", 6).message.kind == "advice_level_ok"
    assert level_advice("3-3", 4).message.kind == "advice_level_catchup"
    assert level_advice("1-3", 2).message.kind == "advice_level_none"


def test_reroll_score_does_not_count_low_level_as_slow() -> None:
    """Reroll giu cap thap co y: diem huong Reroll khong bi cong phan cham nhip, huong Fast van bi."""
    from src.decision.augment_advisor import AugmentChoice
    table = FeatureTable({"DA_X": FEAT})
    advisor = AugmentAdvisor(table, config=CONFIG)
    # Du vang (60 >= moc 50): thieu vang thi calm_tempo bo dung phan cap bach nay, hai tong bang nhau
    # (truoc day test chi "khac" nho sai so dau phay dong).
    low, ok = state("3-2", 3, gold=60), state("3-2", 5, gold=60)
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
    strip = StripVM(shared=["Vì chậm 2 cấp, X được đánh giá cao hơn khi không xét trạng thái trận", "khác"])
    assert plan_strip(strip, "reroll").shared == ["khác"] and plan_strip(strip, "fast9") is strip


def test_unread_level_is_not_slow_pace() -> None:
    """Cap chua doc duoc (mac dinh 1) khong phai 'dang cham 4 cap' (audit B3)."""
    unread = state("3-2", 1, unread=("level",))
    assert TempoFitScorer(CONFIG).pace_urgency(unread) == (0.0, "")
    assert TempoFitScorer(CONFIG).pace_urgency(state("3-2", 1))[0] > 0
    advice = rules_engine.EconomyRules._level_advice(unread)
    assert advice.message.kind == "advice_level_unread"


def test_reach_round_uses_given_table():
    """B12: bang len cap truyen vao (config da nap) thang bang mac dinh."""
    assert level_pace.reach_round(5, "fast", [(2, 1, 5)]) == (2, 1)
    assert level_pace.reach_round(5, "fast") == level_pace.reach_round(5)
