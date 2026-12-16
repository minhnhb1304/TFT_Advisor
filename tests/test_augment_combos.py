"""Luat combo loi cua nguoi choi - docs/directional-augment/augment-combos.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentChoice
from src.decision.scoring.augment_combos import ComboTable
from src.knowledge.augment_features import AugmentFeature, FeatureTable

ROOT = Path(__file__).resolve().parent.parent
COMBOS = ROOT / "data/augment_combos.json"
STRENGTH = {"info": 0.0, "light": 0.02, "medium": 0.04, "strong": 0.08}


@pytest.fixture(scope="module")
def table() -> ComboTable:
    return ComboTable.load(COMBOS)


@pytest.fixture(scope="module")
def features() -> FeatureTable:
    return FeatureTable.load(ROOT / "data/augment_features.json")


def effect(table, features, cand, held, plan="fast8"):
    return table.effect(features.get(cand), [features.get(h) for h in held], plan, STRENGTH)


def test_every_listed_augment_exists(features):
    data = json.loads(COMBOS.read_text(encoding="utf-8"))
    apis = [a for g in data["groups"].values() for a in g.get("apis", [])]
    apis += [r["api"] for r in data["risky"]]
    assert [a for a in apis if features.get(a) is None] == []


def test_every_rule_keeps_the_players_words():
    data = json.loads(COMBOS.read_text(encoding="utf-8"))
    rules = data["pairs"] + data["conflicts"] + data["risky"] + [data["eco_pair"], data["triad"]]
    assert all(r.get("source") for r in rules)


def test_unknown_group_fails_loudly():
    with pytest.raises(ValueError):
        ComboTable({"groups": {}, "pairs": [{"id": "x", "a": "nope", "b": "nope", "strength": "light"}]})


def test_orb_payer_after_bonus_gift(table, features):
    e = effect(table, features, "DA_BoosterPackPlusPlus", ["DA_BonusGiftPlus"])
    assert e.delta == STRENGTH["strong"]
    assert "Hợp với" in e.reasons[0]


def test_bonus_gift_after_orb_payer_gains_nothing(table, features):
    # Orb cua loi chon truoc da tra roi (nguoi choi, 2026-11-18).
    assert effect(table, features, "DA_BonusGiftPlus", ["DA_MissedConnections"]).delta == 0


def test_frontline_flag_forms_the_tank_group(table, features):
    assert effect(table, features, "DA_TwinGuardians", ["DA_SweetTreats"]).delta == STRENGTH["light"]


def test_item_augments_feed_sweet_treats(table, features):
    assert effect(table, features, "DA_SweetTreats", ["DA_PandorasItemsI"]).delta == STRENGTH["medium"]


def test_two_high_verticality(table, features):
    assert effect(table, features, "DA_VerticalityIII", ["DA_VerticalityII"]).delta == STRENGTH["medium"]
    assert effect(table, features, "DA_VerticalityI", ["DA_VerticalityII"]).delta == 0


def test_lotus_with_thieves_gloves(table, features):
    assert effect(table, features, "DA_JeweledLotus_II", ["DA_BandOfThievesIIPlus"]).delta == STRENGTH["strong"]


@pytest.mark.parametrize("cand, held", [
    ("DA_PandorasItemsI", ["DA_MakeshiftArmorI"]),
    ("DA_PandorasItemsIIPlus", ["DA_Slammin"]),
])
def test_conflicts_cost_score(table, features, cand, held):
    e = effect(table, features, cand, held)
    assert e.delta < 0 and e.reasons[0].startswith("Kị")


def test_second_gold_xp_augment_warns_reroll_only(table, features):
    reroll = effect(table, features, "DA_BoosterPackPlusPlus", ["DA_SlamminPlus"], plan="reroll")
    assert reroll.delta == -STRENGTH["medium"] and reroll.warnings
    assert effect(table, features, "DA_BoosterPackPlusPlus", ["DA_SlamminPlus"], plan="fast9").warnings == []


def test_eco_without_gold_or_xp_does_not_count(table, features):
    # minh_04 3-2: reroll, cam Expected Unexpectedness (khong tien/XP) roi chon Missed Connections.
    assert effect(table, features, "DA_MissedConnections", ["DA_ExpectedUnexpectedness"],
                  plan="reroll").warnings == []


def test_birthday_reunion_only_fits_fast9(table, features):
    fast9 = effect(table, features, "DA_BirthdayReunion", [], plan="fast9")
    fast8 = effect(table, features, "DA_BirthdayReunion", [], plan="fast8")
    assert fast9.delta == 0 and fast9.warnings
    assert fast8.delta == -STRENGTH["medium"]


def test_risky_augment_only_warns(table, features):
    e = effect(table, features, "DA_Warpath", [])
    assert e.delta == 0 and "Đường Ra Trận" in e.warnings[0]


def test_easy_triad_scores_light(table, features):
    e = effect(table, features, "DA_GlassCannon_Gold", ["DA_PandorasItemsI", "DA_SlamminPlus"])
    assert e.delta == STRENGTH["light"] and any("1 lõi kinh tế, 1 lõi trang bị, 1 lõi sức mạnh" in r for r in e.reasons)


def test_triad_already_full_does_not_lift_a_third_combat_augment(table, features):
    # minh_06 4-2: Seraphim's Staff (trang bi + sat thuong) + Bonus Gifts+ da du 3 truc
    # -> Glass Cannon II khong duoc cong bo 3 (nguoi choi 2026-12-13).
    assert effect(table, features, "DA_GlassCannon_Gold", ["DA_SeraphimsStaff", "DA_BonusGiftPlus"]).delta == 0


def test_warpath_reward_is_conditional_so_it_does_not_fill_the_triad(table, features):
    # minh_05 4-2: Warpath + Slammin'+ -> Hold The Line khong duoc cong bo 3.
    assert effect(table, features, "DA_HoldTheLine", ["DA_Warpath", "DA_SlamminPlus"]).delta == 0


def test_combo_lifts_booster_pack_for_minh_06():
    """minh_06 4-2 (fast8): cam Bonus Gifts+ -> Booster Pack++ (lua chon cua nguoi choi).

    Chi kiem combo duoc cong: bo 3 eco-item-combat cung cong nhe cho Glass Cannon
    nen hai loi dang bang diem (docs/directional-augment/augment-combos.md).
    """
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_plan_advice as E
    from src.decision.advisor import Advisor
    from src.utils.settings import Settings

    split = ROOT / "data/eval/split.json"
    labels = E.load(ROOT / "data/eval/playtest/minh_06.json")
    engine = Advisor(settings=Settings.load().for_patch(E.data_patch(split, "minh_06"))).augment_advisor
    held: list[str] = []
    for screen in labels.screens:
        if screen.stage == "4-2":
            choices = [AugmentChoice(list(s), slot=i) for i, s in enumerate(screen.offers[-1].cards) if s]
            advice = engine.rank_by_plan(choices, E.state_of(screen, held))
            entry = next(e for e in advice.rankings["fast8"].entries
                         if e.api_name == "DA_BoosterPackPlusPlus")
            assert entry.components["plan_fit"].detail["combo_delta"] == pytest.approx(0.08)
            assert "Quà Tặng Thêm+" in entry.components["plan_fit"].reason
            return
        held.append(screen.picked)
    pytest.fail("không thấy màn 4-2")


# --- Crafted Crafting -> loi tra manh (nguoi choi, 2026-11-21) -----------------


@pytest.mark.parametrize("cand", ["DA_CaretakersFavor", "DA_CookingPot", "DA_ComponentBuffet"])
def test_component_givers_combo_after_crafted_crafting(table, features, cand):
    """De do le, manh ghep an (Frying Pan) va manh bat ky deu tinh."""
    assert effect(table, features, cand, ["DA_CraftedCrafting"]).delta == STRENGTH["medium"]


@pytest.mark.parametrize("cand", ["DA_GoldenGamble", "DA_LivingForge"])
def test_completed_items_and_artifact_anvil_get_no_crafting_combo(table, features, cand):
    """Do hoan chinh khong can ghep; Living Forge la de Artifact (nhan `Anvil` chung)."""
    assert effect(table, features, cand, ["DA_CraftedCrafting"]).delta == 0


def test_crafted_crafting_after_component_giver_gains_nothing(table, features):
    assert effect(table, features, "DA_CraftedCrafting", ["DA_CaretakersFavor"]).delta == 0


def test_two_components_beat_one_completed_item_more_with_crafted_crafting():
    """2 manh ngau nhien (2 x 0.9) > 1 do ghep ngau nhien (2 x 0.8) ke ca khong co loi nao
    (audit-scoring cau 4, nguoi dung giu (a) 2026-12-16); cam Crafted Crafting thi khoang cach rong them."""
    from src.decision.augment_advisor import AugmentAdvisor
    from src.decision.scoring import ScoringConfig
    from src.game_state.models import GameState

    real = FeatureTable.load(ROOT / "data/augment_features.json")

    def item(api: str, grants: list[str]) -> AugmentFeature:
        return AugmentFeature(api_name=api, name=api, tier=2, category="item", categories=["item"],
                              item_grants=grants)

    table = FeatureTable({"DA_CraftedCrafting": real.get("DA_CraftedCrafting"),
                          "COMP": item("COMP", ["AnyComponent", "AnyComponent"]),
                          "FULL": item("FULL", ["CompletedItem"])})
    engine = AugmentAdvisor(table, config=ScoringConfig.load(ROOT / "config/scoring_weights.yaml"),
                            combos=ComboTable.load(COMBOS))
    for comps in ([], ["BFSword", "ChainVest", "Spatula"]):
        gaps = []
        for held in ([], ["DA_CraftedCrafting"]):
            state = GameState(stage="3-2", gold=30, hp=80, augments=held, item_components=comps)
            ranking = engine.rank_by_plan(["COMP", "FULL"], state).rankings["fast8"]
            assert ranking.top.api_name == "COMP", (held, comps)
            totals = {e.api_name: e.total for e in ranking}
            gaps.append(totals["COMP"] - totals["FULL"])
        assert gaps[1] > gaps[0], (comps, gaps)


def test_spatula_users_pair_with_spatula_givers(table, features):
    """Cooking Pot / URF / Legion of Threes manh theo so an/Xeng/Chao, khong theo tong do."""
    e = effect(table, features, "DA_CookingPot", ["DA_LegionOfThrees"])
    assert any("Xẻng Vàng hoặc Chảo Vàng" in r for r in e.reasons)
    other = effect(table, features, "DA_CookingPot", ["DA_SweetTreats"])
    assert not any("Xẻng Vàng hoặc Chảo Vàng" in r for r in other.reasons)
