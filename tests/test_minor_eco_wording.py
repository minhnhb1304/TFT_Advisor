"""Loi suc manh chi kem it vang (vd Thuc Vat Hap Thu) khong duoc noi nhu loi kinh te - chi doi CHU, khong doi diem."""

from __future__ import annotations

from dataclasses import replace

from src.decision.scoring import EconFitScorer, PlanFitScorer, PlanProfile, PlanSettings, ScoringConfig
from src.decision.scoring.plan_fit import minor_eco
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature
from src.phrasing import catalogue

FAST9 = PlanProfile("fast9", "Fast 9", eco=0.20, econ_type={"gold": 0.10, "xp": 0.10})
FAST8 = PlanProfile("fast8", "Fast 8", eco=-0.10, power=0.20)
REROLL = PlanProfile("reroll", "Reroll", econ_type={"gold": -0.20})
STATE = GameState(stage="2-1", gold=30, hp=80)

FLORA = AugmentFeature(api_name="DA_18_FloraFatalisAugment", name="Consuming Flora", category="trait",
                       categories=["trait", "econ", "item"], econ_value=1, econ_type=["gold"],
                       item_grants=["Emblem"], trait_affinity=["DA_FloraFatalis18"])
ITEM_HYBRID = AugmentFeature(api_name="DA_IronAssets", name="Iron Assets", category="item",
                             categories=["item", "econ"], econ_value=1, econ_type=["gold"],
                             item_grants=["ComponentAnvil"])
COMBAT_HYBRID = AugmentFeature(api_name="DA_GildedSteel", name="Gilded Steel", category="combat",
                               categories=["combat", "econ"], econ_value=1)
STRONG_HYBRID = replace(FLORA, econ_value=2)


def plan_fit(feature, plan=FAST9):
    return PlanFitScorer(PlanSettings())(feature.api_name, feature, STATE, plan)


def econ_fit(feature):
    return EconFitScorer(ScoringConfig.default())(feature.api_name, feature, STATE)


def test_rule_needs_power_primary_and_value_at_most_one():
    assert minor_eco(FLORA) and minor_eco(ITEM_HYBRID) and minor_eco(COMBAT_HYBRID)
    assert not minor_eco(STRONG_HYBRID)
    assert not minor_eco(replace(FLORA, category="econ", categories=["econ", "trait"]))
    assert not minor_eco(AugmentFeature(api_name="C", category="combat", categories=["combat"]))


def test_flora_plan_line_names_the_emblem_not_an_eco_lead():
    reason = plan_fit(FLORA).reason
    assert reason == "Hợp Fast 9 một phần: chủ yếu cho Ấn Thực Vật, chỉ kèm ít vàng"
    assert "lõi cho vàng, đúng thứ hướng này cần" not in reason
    assert reason.parts[0].kind == "fit_yes_minor_eco" and reason.parts[0].slots["main"] == "Ấn Thực Vật"


def test_other_hybrids_name_their_main_value():
    assert plan_fit(ITEM_HYBRID).reason == \
        "Hợp Fast 9 một phần: chủ yếu cho Búa Rèn trang bị thành phần, chỉ kèm ít vàng"
    assert plan_fit(COMBAT_HYBRID).reason == \
        "Hợp Fast 9 một phần: chủ yếu cho sức mạnh giao tranh, chỉ kèm ít lợi kinh tế"


def test_negative_sentence_does_not_claim_an_eco_augment():
    reason = plan_fit(FLORA, REROLL).reason
    assert reason.startswith("Không hợp Reroll:") and reason.parts[0].kind == "fit_no_minor_eco"
    assert "Ấn Thực Vật" in reason and "lõi cho" not in reason


def test_econ_criterion_says_power_first():
    reason = econ_fit(FLORA).reason
    # Noi gia tri chinh (Ấn), khong noi "hoàn vốn" (audit-econ-fit.md); 30 vang -> chua du 5 lai.
    assert reason == "Chủ yếu cho Ấn Thực Vật, chỉ kèm ít vàng, có ích nhất khi vàng đang sát mốc lãi, đang 30 vàng, chưa đủ 5 lãi"
    assert reason.parts[0].kind == "econ_minor_early" and "hoàn vốn" not in reason
    assert econ_fit(COMBAT_HYBRID).reason.startswith("Chủ yếu cho sức mạnh giao tranh, chỉ kèm ít lợi kinh tế")


def test_value_two_hybrid_keeps_current_wording():
    assert plan_fit(STRONG_HYBRID).reason == "Hợp Fast 9: lõi cho vàng, đúng thứ hướng này cần"
    # Vang ve ngay -> ly do lay som la som cham 50 de an du 5 lai.
    assert econ_fit(STRONG_HYBRID).reason == "Lõi kinh tế vừa, vàng về ngay giúp sớm chạm 50 để ăn đủ 5 lãi, đang 30 vàng"


def test_scores_are_unchanged():
    """Gia tri do truoc khi doi chu (2-1, 30 vang, 80 mau)."""
    assert plan_fit(FLORA).score == 0.6
    assert econ_fit(FLORA).score == 0.6666666666666666
    assert plan_fit(STRONG_HYBRID).score == 0.7
    assert econ_fit(STRONG_HYBRID).score == 0.8333333333333333


def test_new_kinds_are_registered_with_polarity():
    pos, neg = catalogue.spec("fit_yes_minor_eco"), catalogue.spec("fit_no_minor_eco")
    assert pos.polarity == "pos" and neg.polarity == "neg" and {"plan", "econ", "power"} <= pos.criteria
    assert {catalogue.spec(f"econ_minor_{w}").polarity for w in ("early", "mid")} == {"pos"}
    assert catalogue.spec("econ_minor_late").polarity == "neg"
    assert all(k in catalogue.CATALOGUE for k in ("fit_yes_minor_eco", "fit_no_minor_eco", "econ_minor_early",
                                                  "econ_minor_mid", "econ_minor_late"))
