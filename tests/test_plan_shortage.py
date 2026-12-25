"""Thieu tien theo huong (docs/directional-augment/plan-shortage.md): bang can, mang, cong loi kinh te."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import PlanFitScorer, PlanSettings, ScoringConfig
from src.decision.scoring.plan_fit import accum_strength, level_cost, lives
from src.decision.scoring.plan_label import PlanLabelTable
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable
from src.replay.detail import _row

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ScoringConfig.load(ROOT / "config" / "scoring_weights.yaml")
SETTINGS = PlanSettings.from_config(CONFIG)
PLANS = {p.key: p for p in SETTINGS.plans}

# Loi "tien ngay" (vd Invested++), loi "tich luy" (lai, cho it vang ngay), loi combat.
NOW = AugmentFeature(api_name="NOW", name="Now", category="econ", categories=["econ"],
                     econ_value=3, econ_type=["gold"], tempo="immediate")
ACC = AugmentFeature(api_name="ACC", name="Acc", category="econ", categories=["econ"],
                     econ_value=3, econ_type=["gold"], tempo="scaling")
COMBAT = AugmentFeature(api_name="COMBAT", name="Combat", category="combat", categories=["combat"],
                        tempo="immediate")
GOLD_NOW = {"NOW": 32, "ACC": 0}


def state(**kw) -> GameState:
    return GameState(**{"stage": "4-2", "level": 8, "xp": 0, "xp_needed": 68, "gold": 30, "hp": 60, **kw})


def fit(api: str, feature: AugmentFeature, s: GameState, plan: str, tempo_delta: float = 0.0):
    return PlanFitScorer(SETTINGS)(api, feature, s, PLANS[plan], gold_now=GOLD_NOW.get(api, 0),
                                   tempo_delta=tempo_delta)


def bonus(*args, **kw) -> float:
    return fit(*args, **kw).detail["shortage_bonus"]


def test_cash_plan_is_gone():
    assert set(PLANS) == {"fast9", "fast8", "reroll"}


def test_level_cost_reads_xp_needed_then_falls_back_to_the_table():
    table = SETTINGS.xp_to_next
    # L7 12/56 -> 44 XP = 11 goi = 44 vang
    assert level_cost(GameState(level=7, xp=12, xp_needed=56), 8, table) == 44
    # L7 2/56: 54 XP -> lam tron len 56 vang (goi 4 XP)
    assert level_cost(GameState(level=7, xp=2, xp_needed=56), 8, table) == 56
    # HUD khong doc duoc mau so -> bang; L6 -> 8 = (36 - 4) + 56
    assert level_cost(GameState(level=6, xp=4), 8, table) == 88
    assert level_cost(GameState(level=8, xp=0), 8, table) == 0
    assert level_cost(GameState(level=7), None, table) == 0


def test_xp_table_matches_hud_reads():
    assert SETTINGS.xp_to_next[7] == 56 and SETTINGS.xp_to_next[8] == 68


def test_shortage_follows_the_need_table():
    assert SETTINGS.shortage(state(stage="3-2", gold=36), PLANS["fast9"])[0] == 14         # can 50
    assert SETTINGS.shortage(state(stage="3-2", gold=36), PLANS["fast8"])[0] == 0          # can 30
    # 4-2 L7 12/56: 44 vang len 8 + giu 40 = 84
    assert SETTINGS.shortage(state(level=7, xp=12, xp_needed=56, gold=60), PLANS["fast9"])[0] == 24
    # reroll 4-2: L7 + 50
    assert SETTINGS.shortage(state(level=7, xp=12, xp_needed=56, gold=30), PLANS["reroll"])[0] == 20
    # reroll 4-2 chi tinh vang (2026-12-25): L6 hay L7 deu khong thieu khi con 50
    assert SETTINGS.shortage(state(level=6, xp=12, xp_needed=36, gold=50), PLANS["reroll"])[0] == 0


def test_no_shortage_at_stage_2_or_5():
    for stage in ("2-1", "5-1"):
        for plan in PLANS.values():
            assert SETTINGS.shortage(state(stage=stage, gold=0), plan)[0] == 0
            assert fit("NOW", NOW, state(stage=stage, gold=0), plan.key).detail["shortage_delta"] == 0


@pytest.mark.parametrize("hp", [20, 35, 60, 100])
def test_enough_gold_adds_nothing_regardless_of_hp(hp):
    for plan in PLANS:
        got = fit("NOW", NOW, state(gold=90, hp=hp), plan, tempo_delta=0.05).detail
        assert got["shortage"] == 0 and got["shortage_bonus"] == 0 and got["tempo_calm"] == 0
        assert "thiếu" not in fit("NOW", NOW, state(gold=90, hp=hp), plan).reason


def test_fast8_ignores_accumulation():
    assert bonus("ACC", ACC, state(gold=20), "fast8") == 0
    assert bonus("NOW", NOW, state(gold=20), "fast8") == pytest.approx(0.06)  # can 30: thieu 10, cho 32 -> fill 1


def test_fast9_low_hp_bonus_beats_high_hp_for_immediate_gold():
    assert bonus("NOW", NOW, state(hp=35), "fast9") > bonus("NOW", NOW, state(hp=60), "fast9")
    # tich luy: nhieu mau moi dang gia
    assert bonus("ACC", ACC, state(hp=90), "fast9") > bonus("ACC", ACC, state(hp=30), "fast9") == 0


def test_expert_examples_fast9_4_2():
    """F9 4-2, da L8, 30 vang (can 40): thieu 10. 60 mau = 3 mang -> vua; 35 mau -> manh nhat."""
    calm = fit("NOW", NOW, state(hp=60), "fast9").detail
    hurt = fit("NOW", NOW, state(hp=35), "fast9").detail
    assert calm["shortage"] == hurt["shortage"] == 10
    assert lives(60, PLANS["fast9"].push_hp, SETTINGS.life_hp) == 3
    assert calm["shortage_bonus"] == pytest.approx(0.04)                       # k_f9 * 1 * 0.5
    assert hurt["shortage_bonus"] == pytest.approx(0.08 * (0.5 + 0.5 * (1 - 0.5 / 3)))
    assert hurt["shortage_bonus"] > bonus("NOW", NOW, state(hp=35), "fast8")   # manh nhat trong ba huong


def test_partial_fill_scales_the_bonus():
    # F8 3-2 can 30: co 18 -> thieu 12; co 0 -> thieu 30, loi cho 15 -> fill 0.5
    s = state(stage="3-2", gold=18, hp=90)
    assert fit("NOW", NOW, s, "fast8").detail["shortage"] == 12
    s = state(stage="3-2", gold=0, hp=90)
    half = PlanFitScorer(SETTINGS)("NOW", NOW, s, PLANS["fast8"], gold_now=15).detail
    assert half["shortage"] == 30 and half["shortage_bonus"] == pytest.approx(0.06 * 0.5)


def advise(s: GameState):
    table = FeatureTable({f.api_name: f for f in (NOW, ACC, COMBAT)})
    adv = AugmentAdvisor(table, config=CONFIG, plan_labels=PlanLabelTable(None, GOLD_NOW))
    return adv.rank_by_plan(["NOW", "ACC", "COMBAT"], s)


def calm(advice, plan: str, api: str) -> float:
    return advice.plan_fits[plan][api].detail["tempo_calm"]


def test_tempo_push_is_neutralised_only_when_fast9_is_short():
    """Nguoi choi: "bo cu day combat khi mau thap" - chi phan tempo_fit do mau/nhip, khong dong phan uu tien cong don."""
    w = CONFIG.weight("tempo_fit")
    # Nhieu mau, dung nhip (L8 o 4-2): tempo_fit khong cap bach -> khong co gi de bo, ke ca loi cong don ACC.
    high = advise(state(hp=90))
    assert all(calm(high, "fast9", a) == pytest.approx(0) for a in ("NOW", "ACC", "COMBAT"))
    # It mau: urgency 1 -> immediate 1.0 thay vi 0.5, cong don 0.3 thay vi 0.5 (nhieu Mau = trung tinh,
    # 2026-12-16); calm tra lai dung phan do.
    low = advise(state(hp=25))
    assert calm(low, "fast9", "COMBAT") == pytest.approx(-w * 0.5)
    assert calm(low, "fast9", "ACC") == pytest.approx(w * 0.2)
    assert low.plan_fits["fast9"]["COMBAT"].detail["shortage"] > 0
    # Du tien: khong bo; huong khac: khong bao gio bo.
    rich = advise(state(hp=25, gold=90))
    assert calm(rich, "fast9", "COMBAT") == 0
    for plan in ("fast8", "reroll"):
        assert calm(low, plan, "COMBAT") == 0


def test_unread_hud_means_no_shortage_and_no_text():
    for unread in (("gold",), ("level",), ("xp",)):
        s = state(level=7, xp=12, xp_needed=56, gold=0, hp=25, unread=unread)
        for plan in PLANS:
            # Reroll chi can vang (2026-12-25): cap/XP khong doc duoc khong chan no.
            if plan == "reroll" and unread != ("gold",):
                continue
            got = fit("NOW", NOW, s, plan, tempo_delta=0.05)
            assert got.detail["shortage"] == 0 and got.detail["shortage_delta"] == 0
            assert "thiếu" not in got.reason
    # Mau so XP khong doc duoc thi roi ve bang - van tinh.
    s = state(level=7, xp=12, xp_needed=None, gold=60, unread=("xp_needed",))
    assert SETTINGS.shortage(s, PLANS["fast9"])[0] == 24
    # 3-2 khong can cap: level/xp chua doc khong chan, chi vang.
    assert SETTINGS.shortage(state(stage="3-2", gold=36, unread=("level", "xp")), PLANS["fast9"])[0] == 14


def test_tracker_marks_never_seen_hud_fields_unread():
    from src.game_state.state_tracker import HUD_TRACKED_FIELDS, GameStateTracker
    assert set(GameStateTracker().state().unread) == set(HUD_TRACKED_FIELDS)


def test_reroll_is_lighter_than_fast8_but_keeps_accumulation():
    s = state(gold=20, hp=90)                        # L8: F8 thieu 10, R thieu 30 - loi 32 vang lap ca hai
    assert 0 < bonus("NOW", NOW, s, "reroll") < bonus("NOW", NOW, s, "fast8")
    assert bonus("ACC", ACC, s, "reroll") > 0 == bonus("ACC", ACC, s, "fast8")
    assert bonus("ACC", ACC, state(gold=20, hp=30), "reroll") == 0


def test_accum_strength_prior():
    assert accum_strength(ACC, 0) == 1.0
    assert accum_strength(NOW, 32) == 0.0
    assert accum_strength(COMBAT, 0) == 0.0


def test_reason_names_the_gap_and_the_bonus():
    reason = fit("NOW", NOW, state(level=7, xp=12, xp_needed=56, gold=60), "fast9").reason
    # So vang co nghia voi nguoi choi; khong in diem (+0,04).
    assert "thiếu 24 vàng, lõi bù ngay 24 vàng" in reason
    assert "+0," not in reason


def test_rank_by_plan_adds_the_delta_and_detail_parts_still_sum():
    table = FeatureTable({f.api_name: f for f in (NOW, ACC, COMBAT)})
    labels = PlanLabelTable(None, GOLD_NOW)
    adv = AugmentAdvisor(table, config=CONFIG, plan_labels=labels)
    s = state(hp=25)
    advice = adv.rank_by_plan(["NOW", "ACC", "COMBAT"], s)
    base = {e.api_name: e.total for e in adv.rank(["NOW", "ACC", "COMBAT"], s).entries}
    for key, ranking in advice.rankings.items():
        for e in ranking.entries:
            f = e.components["plan_fit"]
            expected = (base[e.api_name] + ranking.weights["plan_fit"] * (f.score - 0.5)
                        + f.detail["combo_delta"] + f.detail["shortage_delta"])
            if "core_fit" not in e.components:
                assert e.total == pytest.approx(expected)
            row = _row(0, e, ranking.weights, e.name, True)
            assert row.parts_sum == pytest.approx(e.total) and abs(row.other) < 1e-9
    nows = {k: next(e for e in r.entries if e.api_name == "NOW") for k, r in advice.rankings.items()}
    assert nows["fast9"].components["plan_fit"].detail["shortage_bonus"] > 0


def test_shortage_of_gives_ui_text_only_when_short():
    s = state(level=7, xp=12, xp_needed=56, gold=60)
    short = SETTINGS.shortage_of(s, PLANS["fast9"])
    assert (short.missing, short.need_level, short.need_gold, short.level_cost) == (24, 8, 40, 44)
    assert short.text == "thiếu 24 vàng ở vòng 4-2 để lên cấp 8 và còn 40 vàng"
    assert SETTINGS.shortage_of(state(stage="3-2", gold=36), PLANS["fast8"]) is None      # du tien
    assert SETTINGS.shortage_of(state(stage="2-1", gold=0), PLANS["fast9"]) is None       # 2-1 khong xet
    assert SETTINGS.shortage_of(state(stage="3-2", gold=36, unread=("gold",)), PLANS["fast9"]) is None


def test_rank_by_plan_lists_shortages_per_plan():
    advice = advise(state(stage="3-2", gold=36))
    assert set(advice.shortages) == {"fast9", "reroll"}                                  # F8 can 30: du
    assert advice.shortages["fast9"].missing == 14
    assert advice.to_dict()["shortages"]["reroll"]["text"] == "thiếu 14 vàng ở vòng 3-2 để còn 50 vàng"
