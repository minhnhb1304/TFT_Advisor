"""Nhan huong tren the theo BAN CHAT loi (docs/directional-augment/plan-labels.md, chot 2026-12-04)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import PlanSettings, ScoringConfig
from src.decision.scoring.plan_label import FAST, FAST9, REROLL, PlanLabelTable
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable

ROOT = Path(__file__).resolve().parent.parent


def feat(api, cats, econ_type=(), value=0):
    return AugmentFeature(api_name=api, name=api, category=cats[0], categories=list(cats),
                          econ_value=value, econ_type=list(econ_type))


GOLD = feat("GOLD", ["econ"], ["gold"], 3)
XP = feat("XP", ["econ"], ["xp"], 3)
ROLL = feat("ROLL", ["econ", "reroll"], ["reroll"], 3)
COMBAT = feat("COMBAT", ["combat"])
COMBAT2 = feat("COMBAT2", ["combat"])
GOLD_COMBAT = feat("GOLD_COMBAT", ["combat", "econ"], ["gold"], 1)
XP_COMBAT = feat("XP_COMBAT", ["combat", "econ"], ["xp"], 1)
XP2 = feat("XP2", ["econ"], ["xp"], 3)
TABLE = PlanLabelTable.load(ROOT / "data/augment_plan_labels.json")


# -- buoc 1: phan loai theo ban chat --------------------------------------

@pytest.mark.parametrize("feature,group", [
    (XP, FAST),                               # XP -> Fast8/9
    (GOLD, None),                             # vang tron: bai nao cung dung -> khong nhan
    (ROLL, REROLL),                           # luot roll khong dieu kien -> Reroll
    (COMBAT, None),                           # combat khong dieu kien -> khong nhan
    (XP_COMBAT, FAST), (GOLD_COMBAT, None),   # lai eco + combat: theo phan eco
])
def test_group_by_nature(feature, group):
    assert PlanLabelTable().group(feature.api_name, feature) == group


@pytest.mark.parametrize("api,group", [
    ("DA_InvestedPlus", FAST), ("DA_InvestedPlusPlus", FAST9), ("DA_EpicRolldown", FAST),
    ("DA_ShoppingSpree", FAST), ("DA_UpwardMobility", FAST9), ("DA_Epoch", FAST), ("DA_EpochPlus", FAST),
    ("DA_PatienceIsAVirtue", FAST), ("DA_MaxBuild", FAST9),
    ("DA_CommerceCore", None), ("DA_TradeSector", REROLL), ("DA_TradeSectorPlus", REROLL),
    ("DA_RollingForDays", None), ("DA_PrismaticTicket", REROLL), ("DA_CalculatedLoss", REROLL),
    ("DA_CraftedCrafting", None), ("DA_Recombobulator", None), ("DA_CognitiveOverload", None),
])
def test_committed_roll_classification_matches_the_spec_table(api, group):
    features = FeatureTable.load(ROOT / "data/augment_features.json")
    assert TABLE.group(api, features.get(api)) == group


def test_roll_augment_outside_the_table_defaults_to_reroll_and_manual_field_overrides():
    assert PlanLabelTable().group("ROLL", ROLL) == REROLL
    manual = PlanLabelTable({"labels": {"COMBAT": "fast", "XP": "none"}})   # combat co dieu kien / tien ich
    assert manual.group("COMBAT", COMBAT) == FAST and manual.group("XP", XP) is None


def test_label_can_change_by_stage():
    table = PlanLabelTable({"labels": {"ROLL": {"default": "reroll", "4": "fast"}}})
    assert table.group("ROLL", ROLL, 3) == REROLL and table.group("ROLL", ROLL, 4) == FAST


def test_invalid_manual_value_fails_loudly():
    with pytest.raises(ValueError):
        PlanLabelTable({"labels": {"X": "fast99"}})


# -- buoc 2-3: chon the --------------------------------------------------

def engine(*features, labels=None) -> AugmentAdvisor:
    config = ScoringConfig.load(ROOT / "config/scoring_weights.yaml")
    return AugmentAdvisor(FeatureTable({f.api_name: f for f in features}), config=config,
                          plan_labels=labels or PlanLabelTable())


def state() -> GameState:
    return GameState(stage="3-2", gold=30, hp=80)


def labels_of(advice):
    return {c.group: (c.entry.api_name, c.label, c.borrowed) for c in advice.cards}


def test_two_cards_of_different_groups_show_both():
    advice = engine(XP, ROLL, COMBAT).rank_by_plan(["XP", "ROLL", "COMBAT"], state())
    assert labels_of(advice) == {FAST: ("XP", "Fast8/9", False), REROLL: ("ROLL", "Reroll", False)}


def test_same_group_shows_only_the_higher_total():
    advice = engine(XP, XP2, COMBAT).rank_by_plan(["XP", "XP2", "COMBAT"], state())
    fast = [c for c in advice.cards if c.group == FAST]
    assert len(fast) == 1 and not fast[0].borrowed
    other = "XP2" if fast[0].entry.api_name == "XP" else "XP"
    ranking = advice.rankings[fast[0].plan_key]
    assert fast[0].total >= next(e.total for e in ranking.entries if e.api_name == other)


def test_group_without_a_card_falls_back_to_its_best_total_card():
    advice = engine(XP, COMBAT, COMBAT2).rank_by_plan(["XP", "COMBAT", "COMBAT2"], state())
    got = labels_of(advice)
    assert got[FAST][0] == "XP" and got[FAST][2] is False
    reroll = next(c for c in advice.cards if c.group == REROLL)
    assert reroll.borrowed and reroll.label == "Reroll"
    best = max(advice.rankings["reroll"].entries, key=lambda e: (e.total, e.api_name))
    assert reroll.entry.api_name == best.api_name        # the co tong diem cao nhat cua huong Reroll


def test_pure_combat_offer_still_shows_each_group_as_fallback():
    advice = engine(COMBAT, COMBAT2).rank_by_plan(["COMBAT", "COMBAT2"], state())
    assert [c.group for c in advice.cards] == [FAST, REROLL] and all(c.borrowed for c in advice.cards)


def test_scores_and_per_plan_rankings_do_not_depend_on_labels():
    plain = engine(XP, ROLL, COMBAT)
    flipped = engine(XP, ROLL, COMBAT, labels=PlanLabelTable({"labels": {"XP": "none", "ROLL": "fast"}}))
    a = plain.rank_by_plan(["XP", "ROLL", "COMBAT"], state())
    b = flipped.rank_by_plan(["XP", "ROLL", "COMBAT"], state())
    assert {k: r.to_dict() for k, r in a.rankings.items()} == {k: r.to_dict() for k, r in b.rankings.items()}
    assert [line.to_dict() for line in a.lines] == [line.to_dict() for line in b.lines]
    assert labels_of(a) != labels_of(b)


def test_card_labels_use_full_words_not_tokens():
    settings = PlanSettings.from_config(ScoringConfig.load(ROOT / "config/scoring_weights.yaml"))
    tokens = {p.token for p in settings.plans}
    advice = engine(XP, ROLL, COMBAT).rank_by_plan(["XP", "ROLL", "COMBAT"], state())
    assert advice.cards and not ({c.label for c in advice.cards} & tokens)
