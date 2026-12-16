"""Phat lech huong theo tung loi (`off_plan_penalty`, `penalty_by_plan` trong data/augment_plan_labels.json) + nhom Fast9."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import ScoringConfig
from src.decision.scoring.augment_combos import ComboTable
from src.decision.scoring.plan_label import FAST, FAST9, GROUP_LABELS, OFF_PLAN, REROLL, PlanLabelTable
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable
from src.replay.detail import _row, plan_parts, plan_summary

ROOT = Path(__file__).resolve().parent.parent


def feat(api, cats, econ_type=(), value=0):
    return AugmentFeature(api_name=api, name=api, category=cats[0], categories=list(cats),
                          econ_value=value, econ_type=list(econ_type))


BDAY = feat("BDAY", ["econ", "item"], [], 3)
XP = feat("XP", ["econ"], ["xp"], 3)
COMBAT = feat("COMBAT", ["combat"])
COMBOS = {"groups": {}, "risky": [{"api": "BDAY", "warning": "w", "only_plans": ["fast9"], "strength": "medium"}]}


def engine(labels=None, combos=None) -> AugmentAdvisor:
    config = ScoringConfig.load(ROOT / "config/scoring_weights.yaml")
    return AugmentAdvisor(FeatureTable({f.api_name: f for f in (BDAY, XP, COMBAT)}), config=config,
                          plan_labels=PlanLabelTable(labels), combos=ComboTable(combos) if combos else None)


def state() -> GameState:
    return GameState(stage="2-1", gold=10, hp=100)


def totals(advice):
    return {k: {e.api_name: e.total for e in r.entries} for k, r in advice.rankings.items()}


OFFER = ["BDAY", "XP", "COMBAT"]


# -- nhom Fast9 ------------------------------------------------------------

def test_fast9_group_label_plans_and_value():
    table = PlanLabelTable({"labels": {"BDAY": "fast9"}})
    assert table.group("BDAY", BDAY) == FAST9 and GROUP_LABELS[FAST9] == "Fast 9" and GROUP_LABELS[FAST] == "Fast 8/9"


def test_seeded_labels():
    features = FeatureTable.load(ROOT / "data/augment_features.json")
    table = PlanLabelTable.load(ROOT / "data/augment_plan_labels.json")
    assert table.group("DA_BirthdayReunion", features.get("DA_BirthdayReunion")) == FAST9
    assert table.group("DA_HedgeFund", features.get("DA_HedgeFund")) == FAST
    assert table.group("DA_InvestmentStrategy", features.get("DA_InvestmentStrategy")) == REROLL
    # bang roll duyet lai 2026-12-04
    for api in ("DA_InvestedPlusPlus", "DA_UpwardMobility", "DA_MaxBuild"):
        assert table.group(api, features.get(api)) == FAST9
    for api in ("DA_CommerceCore", "DA_RollingForDays"):
        assert table.group(api, features.get(api)) is None
    assert table.group("DA_CalculatedLoss", features.get("DA_CalculatedLoss")) == REROLL
    assert not hasattr(table, "factors")
    # phat rieng tung huong cua nguoi dung
    assert table.off_plan_penalties("DA_UpwardMobility", None) == {"fast8": 0.25, "reroll": 0.5}
    assert table.off_plan_penalties("DA_LevelUp", None) == {"fast8": 0.1, "reroll": 0.5}
    assert table.off_plan_penalties("DA_ExplosiveGrowth", None) == {"reroll": 0.25}
    assert table.off_plan_penalties("DA_RollingForDays", None) == {"fast9": 0.15}
    assert table.off_plan_penalties("DA_CalculatedLoss", None) == {"fast9": 0.15}


def test_fast9_card_shows_only_when_a_card_belongs_to_it():
    got = {c.group: c for c in engine({"labels": {"BDAY": "fast9"}}).rank_by_plan(OFFER, state()).cards}
    assert got[FAST9].entry.api_name == "BDAY" and got[FAST9].label == "Fast 9"
    assert got[FAST].entry.api_name == "XP"
    assert FAST9 not in {c.group for c in engine().rank_by_plan(OFFER, state()).cards}   # khong muon the khac


# -- phat lech huong ------------------------------------------------------

def test_empty_penalty_leaves_scores_untouched():
    plain = totals(engine().rank_by_plan(OFFER, state()))
    for labels in ({"labels": {"BDAY": "fast9"}}, {"labels": {"BDAY": {"group": "fast9", "note": "x"}}}):
        assert totals(engine(labels, COMBOS).rank_by_plan(OFFER, state())) == totals(
            engine(None, COMBOS).rank_by_plan(OFFER, state()))
    assert totals(engine({"labels": {"BDAY": "fast9"}}).rank_by_plan(OFFER, state())) == plain


def test_penalty_removes_its_share_only_in_plans_outside_the_group():
    base = totals(engine({"labels": {"BDAY": "fast9"}}).rank_by_plan(OFFER, state()))
    cut = engine({"labels": {"BDAY": {"group": "fast9", "off_plan_penalty": 0.4}}}).rank_by_plan(OFFER, state())
    after = totals(cut)
    for plan, row in after.items():
        if plan == "fast9":                              # trong nhom khong bi phat
            assert row["BDAY"] == base[plan]["BDAY"]
        else:
            assert row["BDAY"] == pytest.approx(base[plan]["BDAY"] * 0.6)
        assert row["XP"] == base[plan]["XP"] and row["COMBAT"] == base[plan]["COMBAT"]
    comps = {k: next(e for e in r.entries if e.api_name == "BDAY").components for k, r in cut.rankings.items()}
    assert OFF_PLAN not in comps["fast9"] and comps["fast8"][OFF_PLAN].score == 0.6


def test_fast_group_covers_both_fast_plans():
    base = totals(engine({"labels": {"BDAY": "fast"}}).rank_by_plan(OFFER, state()))
    after = totals(engine({"labels": {"BDAY": {"group": "fast", "off_plan_penalty": 0.5}}}).rank_by_plan(OFFER, state()))
    for plan in ("fast9", "fast8"):
        assert after[plan]["BDAY"] == base[plan]["BDAY"]
    assert after["reroll"]["BDAY"] == pytest.approx(base["reroll"]["BDAY"] * 0.5)


def test_general_penalty_without_a_group_has_no_effect():
    base = totals(engine().rank_by_plan(["COMBAT", "XP"], state()))
    got = totals(engine({"labels": {"COMBAT": {"off_plan_penalty": 0.3}}}).rank_by_plan(["COMBAT", "XP"], state()))
    assert got == base


def test_per_plan_penalty_overrides_the_general_one_and_blank_falls_back():
    labels = {"labels": {"BDAY": {"group": "fast9", "off_plan_penalty": 0.4, "penalty_by_plan": {"fast8": 0.1, "reroll": 0}}}}
    base = totals(engine({"labels": {"BDAY": "fast9"}}).rank_by_plan(OFFER, state()))
    got = totals(engine(labels).rank_by_plan(OFFER, state()))
    assert got["fast9"]["BDAY"] == base["fast9"]["BDAY"]
    assert got["fast8"]["BDAY"] == pytest.approx(base["fast8"]["BDAY"] * 0.9)       # rieng 0.1, khong phai 0.4
    assert got["reroll"]["BDAY"] == base["reroll"]["BDAY"]                         # rieng 0 = khong phat
    only_fast8 = {"labels": {"BDAY": {"group": "fast9", "off_plan_penalty": 0.4, "penalty_by_plan": {"fast8": 0.1}}}}
    fallback = totals(engine(only_fast8).rank_by_plan(OFFER, state()))
    assert fallback["reroll"]["BDAY"] == pytest.approx(base["reroll"]["BDAY"] * 0.6)   # o trong -> phat chung


def test_per_plan_penalty_works_without_any_group():
    base = totals(engine().rank_by_plan(OFFER, state()))
    table = PlanLabelTable({"labels": {"BDAY": {"group": "none", "penalty_by_plan": {"fast9": 0.1}}}})
    assert table.off_plan_penalties("BDAY", BDAY) == {"fast9": 0.1}
    got = totals(engine({"labels": {"BDAY": {"group": "none", "penalty_by_plan": {"fast9": 0.1}}}}).rank_by_plan(OFFER, state()))
    assert got["fast9"]["BDAY"] == pytest.approx(base["fast9"]["BDAY"] * 0.9)
    assert got["fast8"]["BDAY"] == base["fast8"]["BDAY"] and got["reroll"]["BDAY"] == base["reroll"]["BDAY"]


def test_penalty_replaces_the_only_plans_penalty_instead_of_adding_to_it():
    plain = totals(engine({"labels": {"BDAY": "fast9"}}, COMBOS).rank_by_plan(OFFER, state()))
    free = totals(engine({"labels": {"BDAY": "fast9"}}).rank_by_plan(OFFER, state()))
    assert plain["fast8"]["BDAY"] < free["fast8"]["BDAY"]            # phat cong con nguyen khi chua co phat
    labels = {"labels": {"BDAY": {"group": "fast9", "off_plan_penalty": 0.4}}}
    both = engine(labels, COMBOS).rank_by_plan(OFFER, state())
    only_penalty = engine(labels).rank_by_plan(OFFER, state())
    assert totals(both) == totals(only_penalty)                         # khong tinh hai lan


@pytest.mark.parametrize("bad", [1, -0.1, 1.5, "0.5", True])
def test_penalty_outside_zero_to_below_one_is_rejected(bad):
    with pytest.raises(ValueError):
        PlanLabelTable({"labels": {"BDAY": {"group": "fast9", "off_plan_penalty": bad}}})
    with pytest.raises(ValueError):
        PlanLabelTable({"labels": {"BDAY": {"penalty_by_plan": {"fast8": bad}}}})


def test_penalty_by_plan_rejects_unknown_plan():
    with pytest.raises(ValueError):
        PlanLabelTable({"labels": {"BDAY": {"penalty_by_plan": {"cash": 0.2}}}})      # huong $ da bo (plan-shortage.md)


def test_legacy_value_forms_still_parse():
    table = PlanLabelTable({"labels": {"A": "fast", "B": {"default": "reroll", "4": "fast"},
                                       "C": {"group": {"default": "reroll", "4": "fast"}, "off_plan_penalty": 0}}})
    assert table.group("A", XP) == FAST and table.group("B", XP, 4) == FAST
    assert table.group("C", XP, 3) != FAST and table.group("C", XP, 4) == FAST and table.penalties == {"C": 0.0}


# -- tach phan o replay ----------------------------------------------------

def test_detail_shows_off_plan_as_its_own_part_and_parts_still_sum():
    advice = engine({"labels": {"BDAY": {"group": "fast9", "off_plan_penalty": 0.4}}}).rank_by_plan(OFFER, state())
    ranking = advice.rankings["fast8"]
    rows = {e.api_name: _row(0, e, ranking.weights, e.name, True) for e in ranking.entries}
    bday = rows["BDAY"]
    assert bday.off_plan < 0 and bday.parts_sum == pytest.approx(bday.total) and abs(bday.other) < 1e-9
    assert rows["XP"].off_plan == 0
    parts = plan_parts(ranking, True, "F8")
    first, second = ranking.entries[0], ranking.entries[1]
    assert sum(parts.values()) == pytest.approx(first.total - second.total)
    if "BDAY" in (first.api_name, second.api_name):
        assert "lệch hướng lõi" in parts and "khác" in parts and abs(parts["khác"]) < 1e-9
        assert "lệch hướng lõi" in plan_summary(ranking, True, "F8", limit=6)


def test_detail_parts_sum_with_per_plan_penalty():
    labels = {"labels": {"BDAY": {"group": "none", "penalty_by_plan": {"fast8": 0.3}}}}
    ranking = engine(labels).rank_by_plan(OFFER, state()).rankings["fast8"]
    row = next(_row(0, e, ranking.weights, e.name, True) for e in ranking.entries if e.api_name == "BDAY")
    assert row.off_plan < 0 and row.parts_sum == pytest.approx(row.total) and abs(row.other) < 1e-9
    parts = plan_parts(ranking, True, "F8")
    assert sum(parts.values()) == pytest.approx(ranking.entries[0].total - ranking.entries[1].total)


def test_detail_without_penalty_has_no_off_plan_part():
    ranking = engine().rank_by_plan(OFFER, state()).rankings["fast8"]
    assert "lệch hướng lõi" not in plan_parts(ranking, True, "F8")


def test_detail_off_plan_together_with_off_damage_still_sums():
    from types import SimpleNamespace as NS
    from src.decision.scoring.types import ComponentScore
    comp = lambda name, score, **d: ComponentScore(name, score, "r", d)    # noqa: E731
    weights = {"base": 0.6, "plan_fit": 0.15, "core_fit": 0.10}
    pre = (0.6 * 0.5 + 0.15 * 0.2) * 0.15
    a = NS(api_name="A", name="A", total=pre * 0.5, components={
        "base": comp("base", 0.5), "plan_fit": comp("plan_fit", 0.7, combo_delta=0.0),
        "core_fit": comp("core_fit", 0.0, bonus=0.0, off_damage=True), OFF_PLAN: comp(OFF_PLAN, 0.5)})
    b = NS(api_name="B", name="B", total=0.6 * 0.4, components={
        "base": comp("base", 0.4), "plan_fit": comp("plan_fit", 0.5, combo_delta=0.0),
        "core_fit": comp("core_fit", 0.0, bonus=0.0, off_damage=False)})
    row = _row(0, a, weights, "A", True)
    assert row.off_damage and row.off_plan == pytest.approx(a.total - pre) and row.parts_sum == pytest.approx(a.total)
    assert abs(row.other) < 1e-9
    parts = plan_parts(NS(entries=[b, a], weights=weights), True, "F8")
    assert abs(sum(parts.values()) - (b.total - a.total)) < 1e-9 and "lệch hướng lõi" in parts


def test_flex_reason_when_penalised_on_every_plan():
    # Khong nhom + tru o ca 3 huong (nhom Van Menh) -> cau "loi ngau nhien"; thieu 1 huong -> cau cu.
    every = {"labels": {"BDAY": {"group": "none", "penalty_by_plan": {"fast9": 0.3, "fast8": 0.3, "reroll": 0.3}}}}
    some = {"labels": {"BDAY": {"group": "none", "penalty_by_plan": {"fast9": 0.3, "fast8": 0.3}}}}
    for labels, flex in ((every, True), (some, False)):
        ranking = engine(labels).rank_by_plan(OFFER, state()).rankings["fast8"]
        comp = next(e for e in ranking.entries if e.api_name == "BDAY").components[OFF_PLAN]
        assert comp.detail["flex"] is flex
        assert ("lõi ngẫu nhiên, hợp người chưa chốt bài" in str(comp.reason)) is flex
