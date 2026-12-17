"""Dot 2026-12-16 (nguoi choi): luong kinh te da cam, cau nhac 3-2, loi Van Menh, Tinh Linh Hoan Tien + Hoa Linh, moc kich toc.

Luong kinh te da cam (`held_econ`) = diem bac x econ_value / 3 cho MOI loi da cam; 1 moc `eco_cap` 3,5.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import BoardFitScorer, PlanFitScorer, PlanSettings, ScoringConfig
from src.decision.scoring.plan_fit import econ_scarce_part, held_econ
from src.decision.scoring.plan_label import PlanLabelTable
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable
from src.phrasing import catalogue

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ScoringConfig.load(ROOT / "config" / "scoring_weights.yaml")
SETTINGS = PlanSettings.from_config(CONFIG)
PLANS = {p.key: p for p in SETTINGS.plans}
FEATURES = FeatureTable.load(ROOT / "data" / "augment_features.json")
LABELS = PlanLabelTable.load(ROOT / "data" / "augment_plan_labels.json")

ECO = AugmentFeature(api_name="ECO", name="Eco", category="econ", categories=["econ"], tier=1,
                     econ_value=3, econ_type=["gold"], tempo="immediate")
COMBAT = AugmentFeature(api_name="COMBAT", name="Combat", category="combat", categories=["combat"], tempo="immediate")


def held(tier: int, econ_value: int) -> AugmentFeature:
    return AugmentFeature(api_name=f"H{tier}{econ_value}", name="H", category="econ", categories=["econ"],
                          tier=tier, econ_value=econ_value, econ_type=["gold"])


def fit_at_4_2(feature: AugmentFeature, held_list: list[AugmentFeature]):
    state = GameState(stage="4-2", level=8, xp=0, xp_needed=68, gold=38, hp=60)      # dung nhip, Mau vua
    return PlanFitScorer(SETTINGS)(feature.api_name, feature, state, PLANS["fast9"], held=held_list)


# -- 1. held_econ ------------------------------------------------------------


def test_held_econ_formula_and_hybrid_counts_by_econ_part():
    flora = FEATURES.get("DA_18_FloraFatalisAugment")       # lai toc + kinh te: bac 2, econ_value 1
    assert (flora.tier, flora.econ_value) == (2, 1)
    assert held_econ([flora]) == pytest.approx(2 * 1 / 3)
    assert held_econ([held(3, 3), held(1, 0)]) == pytest.approx(3.0)      # econ_value 0 -> 0
    assert held_econ([]) == 0


def test_single_threshold_3_5_no_neutral_band():
    assert PLANS["fast9"].combat_turn.eco_cap == 3.5
    just_below = [held(3, 3), held(1, 1)]          # 3 + 0,33
    at_or_above = [held(3, 3), held(1, 2)]         # 3 + 0,67
    assert fit_at_4_2(COMBAT, just_below).score == pytest.approx(0.5)             # chua toi luc: khong cong combat
    assert fit_at_4_2(COMBAT, at_or_above).score > 0.5
    assert "nên thêm sức mạnh" in fit_at_4_2(COMBAT, at_or_above).reason
    assert fit_at_4_2(COMBAT, [held(3, 3)]).score == pytest.approx(0.5)           # 3,0: het vung phan van, van la kinh te


def test_hybrid_hold_counts_towards_the_cap_with_its_own_count_in_the_sentence():
    hybrids = [replace(held(3, 3), categories=["econ", "item"]), held(1, 3)]       # 3 + 1 = 4 >= 3,5
    got = fit_at_4_2(COMBAT, hybrids)
    assert got.score > 0.5 and "Đã có 2 lõi kinh tế" in got.reason
    assert got.detail["held_econ"] == pytest.approx(4.0)


# -- 2. cau nhac 3-2 --------------------------------------------------------


def state_at(stage: str) -> GameState:
    return GameState(stage=stage, level=5, gold=30, hp=80)


@pytest.mark.parametrize("plan", ["fast9", "fast8", "reroll"])
def test_reminder_on_every_plan_row_only_at_3_2_below_one(plan):
    scorer = PlanFitScorer(SETTINGS)
    at = scorer("ECO", ECO, state_at("3-2"), PLANS[plan], held=[])
    assert "Chưa có lõi kinh tế; tới 4-2" in at.reason
    for other in ("2-1", "4-2"):
        assert "Chưa có lõi kinh tế" not in scorer("ECO", ECO, state_at(other), PLANS[plan], held=[]).reason
    enough = scorer("ECO", ECO, state_at("3-2"), PLANS[plan], held=[held(2, 2)])         # 1,33 >= 1
    assert "Chưa có lõi kinh tế" not in enough.reason


def test_reminder_never_changes_a_plan_score():
    scorer = PlanFitScorer(SETTINGS)
    # cung the, cung trang thai; chi khac la da cam 1 loi kinh te nho (0,33 < 1: van nhac) -> diem khong doi
    a = scorer("ECO", ECO, state_at("3-2"), PLANS["fast9"], held=[])
    b = scorer("ECO", ECO, state_at("3-2"), PLANS["fast9"], held=[held(1, 1)])
    assert "Chưa có lõi kinh tế" in a.reason and "Chưa có lõi kinh tế" in b.reason
    assert a.score == pytest.approx(b.score)


def test_reminder_part_is_registered_and_skips_cards_without_econ():
    part = econ_scarce_part(ECO, [], state_at("3-2"))
    assert part.kind == "econ_scarce_42" and catalogue.spec("econ_scarce_42").polarity == "pos"
    assert econ_scarce_part(COMBAT, [], state_at("3-2")) == ""
    assert econ_scarce_part(ECO, [held(1, 2)], state_at("3-2")) != ""            # 0,67 < 1: van nhac
    assert econ_scarce_part(ECO, [held(1, 3)], state_at("3-2")) == ""            # 1,0 -> khong nhac


def test_reminder_on_plan_free_row_leaves_total_unchanged():
    engine = AugmentAdvisor(FeatureTable({"ECO": ECO, "COMBAT": COMBAT}), config=CONFIG)
    total, components = engine.score_one("ECO", state_at("3-2"))
    assert "Chưa có lõi kinh tế; tới 4-2" in str(components["econ_fit"].reason)
    assert total == pytest.approx(sum(CONFIG.weight(n) * c.score for n, c in components.items()))
    _, other = engine.score_one("ECO", state_at("4-2"))
    assert "Chưa có lõi kinh tế" not in str(other["econ_fit"].reason)


# -- 3. loi Van Menh ---------------------------------------------------------

DESTINY = {"DA_SilverDestiny": 0.3, "DA_SilverDestinyPlus": 0.3, "DA_SilverDestinyPlusPlus": 0.3,
           "DA_GoldDestiny": 0.3, "DA_GoldDestinyPlus": 0.3, "DA_PrismaticDestiny": 0.2, "DA_PrismaticDestinyPlus": 0.2}
ECON_VALUE = {"DA_SilverDestiny": 1, "DA_SilverDestinyPlus": 1, "DA_SilverDestinyPlusPlus": 2, "DA_GoldDestiny": 1,
              "DA_GoldDestinyPlus": 1, "DA_PrismaticDestiny": 1, "DA_PrismaticDestinyPlus": 1}


@pytest.mark.parametrize("api,p", DESTINY.items())
def test_destiny_penalty_in_all_committed_plans_with_note(api, p):
    assert LABELS.off_plan_penalties(api, FEATURES.get(api), 2) == {"fast9": p, "fast8": p, "reroll": p}
    assert api in LABELS.notes and FEATURES.get(api).econ_value == ECON_VALUE[api]


def test_destiny_penalty_applies_to_plan_rows_but_not_plan_free_row():
    api = "DA_GoldDestiny"
    table = FeatureTable({api: FEATURES.get(api), "COMBAT": COMBAT})
    state = GameState(stage="3-2", level=6, gold=40, hp=80)
    penalised = AugmentAdvisor(table, config=CONFIG, plan_labels=LABELS)
    no_label = AugmentAdvisor(table, config=CONFIG, plan_labels=PlanLabelTable(None, LABELS.auto_gold_now))   # cung vang ngay, khong phat
    got, base = penalised.rank_by_plan([api, "COMBAT"], state), no_label.rank_by_plan([api, "COMBAT"], state)
    for key in ("fast9", "fast8", "reroll"):
        a = next(e for e in got.rankings[key].entries if e.api_name == api)
        b = next(e for e in base.rankings[key].entries if e.api_name == api)
        assert a.total == pytest.approx(b.total * 0.7), key
    plain = {e.api_name: e.total for e in no_label.rank([api, "COMBAT"], state).entries}
    assert {e.api_name: e.total for e in penalised.rank([api, "COMBAT"], state).entries} == plain


# -- 4. Cam Thay May Man ------------------------------------------------------


def test_feeling_lucky_gold_now_is_expectation_14_and_econ_value_stays_2():
    assert LABELS.gold_now("DA_FeelingLucky") == 14
    assert FEATURES.get("DA_FeelingLucky").econ_value == 2


# -- 5 + 6. Tinh Linh Hoan Tien <-> Hoa Linh, moc kich toc ----------------------


@pytest.mark.parametrize("api", ["DA_18_WispRebatePlus", "DA_18_WispRebatePlusPlus"])
def test_wisp_rebate_is_tied_to_blossom(api):
    assert FEATURES.get(api).trait_affinity == ["DA_18_Blossom"]
    assert "trait" not in FEATURES.get(api).categories  # combo Hoa Linh, khong phai loi toc (audit B1 2026-12-17)


def test_board_fit_uses_each_traits_real_first_breakpoint():
    scorer = BoardFitScorer(CONFIG)
    wisp = FEATURES.get("DA_18_WispRebatePlus")

    def score(units: int):
        return scorer("W", wisp, GameState(active_traits={"DA_18_Blossom": units}))

    two, three, zero = score(2), score(3), score(0)
    assert two.score == pytest.approx(zero.score) == pytest.approx(0.5)      # 2 Hoa Linh chua kich -> khong thuong
    assert three.score > two.score and three.score == pytest.approx(1.0)
    # toc co moc dau 2 (Ravager = DA_18_Slayer) va toc khong biet moc van dung 2
    slayer = AugmentFeature(api_name="S", name="S", trait_affinity=["DA_18_Slayer"], categories=["trait"], category="trait")
    assert scorer("S", slayer, GameState(active_traits={"DA_18_Slayer": 2})).score == pytest.approx(1.0)
    unknown = AugmentFeature(api_name="U", name="U", trait_affinity=["DA_Nope"], categories=["trait"], category="trait")
    assert scorer("U", unknown, GameState(active_traits={"DA_Nope": 2})).score == pytest.approx(1.0)
    assert scorer("U", unknown, GameState(active_traits={"DA_Nope": 1})).score < 1.0
