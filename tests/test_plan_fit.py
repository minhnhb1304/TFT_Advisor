"""Goi y theo huong (directional augment) - docs/directional-augment/plan-conditioned-advice.md."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import PlanFitScorer, PlanProfile, PlanSettings, ScoringConfig
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable

ROOT = Path(__file__).resolve().parent.parent

ECO = AugmentFeature(api_name="ECO", name="Eco", category="econ", categories=["econ"],
                     econ_value=3, econ_type=["gold"])
XP = AugmentFeature(api_name="XP", name="Xp", category="econ", categories=["econ"],
                    econ_value=3, econ_type=["xp"])
COMBAT = AugmentFeature(api_name="COMBAT", name="Combat", category="combat", categories=["combat"])

FAST9 = PlanProfile("fast9", "Muốn lên 9", eco=0.20, econ_type={"gold": 0.10, "xp": 0.10},
                    push_hp=30, push_hint="đẩy nhanh lên 9, thiếu tiền thì lấy tiền")
FAST8 = PlanProfile("fast8", "Mạnh ngay", eco=-0.10, power=0.20, routes=("fast8", "standard"))
REROLL = PlanProfile("reroll", "Reroll", econ_type={"xp": -0.20}, routes=("reroll1",))
SILENT = PlanProfile("silent", "Không ý kiến")


def advisor(*plans: PlanProfile) -> AugmentAdvisor:
    config = ScoringConfig.default()
    config.tuning["plan_fit"] = {
        "weight": 0.15,
        "plans": {
            p.key: {"label": p.label, "eco": p.eco, "power": p.power, "econ_type": p.econ_type,
                    "routes": list(p.routes), "push_hp": p.push_hp, "push_hint": p.push_hint}
            for p in plans
        },
    }
    table = FeatureTable({f.api_name: f for f in (ECO, XP, COMBAT)})
    return AugmentAdvisor(table, config=config)


def state(**kw) -> GameState:
    return GameState(**{"stage": "3-2", "gold": 30, "hp": 80, **kw})


def test_silent_plan_reproduces_rank_exactly():
    """plan_fit = 0.5 -> thu tu va diem dung bang rank(): dong doi chung cua ablation."""
    adv = advisor(SILENT)
    s = state()
    base = adv.rank(["ECO", "XP", "COMBAT"], s)
    by_plan = adv.rank_by_plan(["ECO", "XP", "COMBAT"], s).rankings["silent"]
    assert by_plan.order == base.order
    assert [e.total for e in by_plan] == pytest.approx([e.total for e in base])


def test_rank_is_untouched_by_plan_config():
    s = state()
    plain = AugmentAdvisor(FeatureTable({f.api_name: f for f in (ECO, XP, COMBAT)}))
    assert advisor(FAST9, FAST8).rank(["ECO", "COMBAT"], s).to_dict() == \
        plain.rank(["ECO", "COMBAT"], s).to_dict()


def test_fast9_prefers_eco_fast8_prefers_combat():
    advice = advisor(FAST9, FAST8).rank_by_plan(["ECO", "COMBAT"], state())
    fits = advice.plan_fits
    assert fits["fast9"]["ECO"].score > fits["fast9"]["COMBAT"].score
    assert fits["fast8"]["COMBAT"].score > fits["fast8"]["ECO"].score


def test_reroll_plan_dislikes_xp():
    fit = PlanFitScorer(PlanSettings())("XP", XP, state(), REROLL)
    assert fit.score < 0.5


def test_held_mix_no_longer_scores_power_debt():
    """Luat "no suc manh" da bo (audit-scoring cau 8, 2026-12-16): loi da cam khong doi diem huong trung tinh."""
    scorer = PlanFitScorer(PlanSettings())
    for held in ([], [ECO, XP], [COMBAT], [COMBAT, COMBAT], [ECO, COMBAT]):
        for api, feat in (("ECO", ECO), ("COMBAT", COMBAT)):
            assert scorer(api, feat, state(), SILENT, held=held).score == pytest.approx(0.5)


def test_need_and_shortage_rule_survive_stage_override():
    plan = PlanProfile.from_config("x", {"need": {4: {"level": 8, "gold": 40}}, "push_hp": 25,
                                         "shortage": {"k_now": 0.05}, "by_stage": {4: {"eco": 0.1}}})
    late = plan.at_stage(4)
    assert late.eco == 0.1 and late.need_at(4).level == 8 and late.push_hp == 25 and late.shortage.k_now == 0.05


def test_stage_override_switches_weights_but_keeps_label():
    """Reroll da roll xong o stage 4: du eco, thieu combat (minh_04 4-2)."""
    plan = PlanProfile.from_config("reroll", {
        "label": "Reroll", "eco": 0.05, "econ_type": {"reroll": 0.2},
        "by_stage": {4: {"eco": -0.10, "power": 0.20, "econ_type": {}}},
    })
    scorer = PlanFitScorer(PlanSettings())
    early, late = state(stage="3-2"), state(stage="4-2")
    assert scorer("ECO", ECO, early, plan).score > 0.5
    assert scorer("ECO", ECO, late, plan).score < 0.5
    assert scorer("COMBAT", COMBAT, late, plan).score > scorer("COMBAT", COMBAT, early, plan).score
    assert scorer("ECO", ECO, late, plan).reason.startswith("Không hợp Reroll:")


def test_reason_says_why_the_card_fits_the_plan():
    """Y dau noi vi sao the hop / khong hop huong, khong in cau rong."""
    scorer = PlanFitScorer(PlanSettings())
    assert scorer("ECO", ECO, state(), FAST9).reason.startswith("Hợp Muốn lên 9: lõi cho vàng")
    assert scorer("COMBAT", COMBAT, state(), FAST9).reason == "Muốn lên 9 ưu tiên kinh tế hơn sức mạnh"
    assert "ý kiến" not in scorer("COMBAT", COMBAT, state(), FAST9).reason


def test_low_hp_warns_without_changing_score():
    scorer = PlanFitScorer(PlanSettings())
    healthy = scorer("ECO", ECO, state(hp=30), FAST9)
    dying = scorer("ECO", ECO, state(hp=25), FAST9)
    assert dying.score == healthy.score
    assert dying.detail["warning"] == "Còn 25 Máu: đẩy nhanh lên 9, thiếu tiền thì lấy tiền"
    assert not healthy.detail["warning"]


def test_plans_with_same_top_collapse_into_one_line():
    advice = advisor(FAST9, FAST8, REROLL).rank_by_plan(["ECO", "COMBAT"], state())
    tops = {p: advice.top_for(p) for p in ("fast9", "fast8", "reroll")}
    assert len(advice.lines) == len(set(tops.values()))
    for line in advice.lines:
        assert all(tops[p.key] == line.entry.api_name for p in line.plans)


def test_unknown_augment_is_neutral():
    fit = PlanFitScorer(PlanSettings())("NEW", None, state(), FAST9)
    assert fit.score == 0.5


def test_invalid_econ_type_in_config_fails_loudly():
    with pytest.raises(ValueError):
        PlanProfile.from_config("x", {"econ_type": {"gold": 0.1, "mana": 0.1}})


def test_committed_config_maps_every_label_route():
    """Moi huong co the gan nhan trong playtest deu co dong goi y tuong ung."""
    from src.eval.playtest_labels import PLANS

    settings = PlanSettings.from_config(ScoringConfig.load(ROOT / "config/scoring_weights.yaml"))
    for route in PLANS:
        assert settings.plan_for_route(route) is not None, route
    assert settings.plan_for_route("standard").key == "fast8"


def test_committed_config_follows_econ_resource_rule():
    """Luat nguoi choi (plan-labels.md): vang Fast > Reroll; luot roll Fast cong nhe, duoi vang/XP."""
    settings = PlanSettings.from_config(ScoringConfig.load(ROOT / "config/scoring_weights.yaml"))
    by_key = {p.key: p.econ_type for p in settings.plans}
    for fast in ("fast9", "fast8"):
        econ = by_key[fast]
        assert econ.get("gold", 0) > by_key["reroll"].get("gold", 0), fast
        assert 0 < econ.get("reroll", 0) < min(econ.get("gold", 0), econ.get("xp", 0)), fast


def test_committed_reroll_plan_values_lesser_duplicator_highly():
    """Lesser CD len 3 sao la gia tri cuoi cua Reroll: dupe_lesser cao nhu reroll, chi Reroll huong (stage < 4)."""
    settings = PlanSettings.from_config(ScoringConfig.load(ROOT / "config/scoring_weights.yaml"))
    by_key = {p.key: p for p in settings.plans}
    reroll = by_key["reroll"]
    assert reroll.econ_type["dupe_lesser"] >= reroll.econ_type["reroll"] > reroll.econ_type["gold"]
    assert all(by_key[k].econ_type.get("dupe_lesser", 0) <= 0.02 for k in ("fast9", "fast8"))
    assert reroll.at_stage(4).econ_type == {}   # stage 4: Reroll da roll xong


def test_lesser_duplicator_lifts_only_the_reroll_plan():
    settings = PlanSettings.from_config(ScoringConfig.load(ROOT / "config/scoring_weights.yaml"))
    by_key = {p.key: p for p in settings.plans}
    lesser = AugmentFeature(api_name="L", name="L", category="econ", categories=["econ"],
                            econ_value=2, econ_type=["dupe_lesser"])
    plain = AugmentFeature(api_name="P", name="P", category="econ", categories=["econ"], econ_value=2)
    scorer = PlanFitScorer(settings)
    gain = {k: scorer("L", lesser, state(), p).score - scorer("P", plain, state(), p).score
            for k, p in by_key.items() if k in ("fast9", "fast8", "reroll")}
    assert gain["reroll"] > 0.05
    assert gain["fast9"] == pytest.approx(0) and gain["fast8"] == pytest.approx(0)



# Loi thuong ngau nhien nhieu loai (data/augment_random_mixed.json, nguoi dung chot 2026-12-18).
MAGIC_ROLL = AugmentFeature(api_name="DA_MagicRoll", name="Magic Roll", category="utility", categories=["utility"])
EXPECTED = AugmentFeature(api_name="DA_ExpectedUnexpectedness", name="Expected Unexpectedness",
                          category="utility", categories=["utility", "econ"], econ_value=1, tempo="scaling")


@pytest.mark.parametrize("plan", [FAST9, FAST8, REROLL])
@pytest.mark.parametrize("feat", [MAGIC_ROLL, EXPECTED])
def test_random_mixed_augment_is_neutral_for_every_plan(plan, feat):
    fit = PlanFitScorer(PlanSettings())(feat.api_name, feat, state(), plan, held=[ECO, ECO])
    assert fit.score == 0.5
    assert fit.reason == "Thưởng ngẫu nhiên nhiều loại, hướng nào cũng dùng được"


def test_held_random_mixed_augment_does_not_count_as_econ():
    """Ket qua da ra truoc lan chon sau: khong dem vao kinh te da cam (econ_value 1 cua Ky Vong Bat Ngo bi bo)."""
    scorer = PlanFitScorer(PlanSettings())
    for plan in (FAST9, FAST8, REROLL):
        for api, feat in (("ECO", ECO), ("COMBAT", COMBAT)):
            alone = scorer(api, feat, state(), plan, held=[])
            with_dice = scorer(api, feat, state(), plan, held=[EXPECTED, MAGIC_ROLL])
            assert with_dice.score == alone.score
            assert with_dice.detail["held_econ"] == alone.detail["held_econ"] == 0


def test_econ_scarce_hint_hidden_when_holding_random_mixed():
    """Cau 3-2 "Chua co loi kinh te" sai thuc te khi da cam loi xuc xac (minh_04 3-2): an, diem giu nguyen."""
    from src.decision.scoring.plan_fit import ECON_SCARCE_TEXT, econ_scarce_part
    scorer = PlanFitScorer(PlanSettings())
    assert econ_scarce_part(ECO, [], state()) != ""
    for held in ([MAGIC_ROLL], [EXPECTED]):
        assert econ_scarce_part(ECO, held, state()) == ""
        assert ECON_SCARCE_TEXT not in scorer("ECO", ECO, state(), FAST9, held=held).reason
