"""item_fit doc bang so luong do da duyet (data/augment_item_grants.json, src/knowledge/item_grants.py)."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.decision.augment_advisor import AugmentAdvisor
from src.decision.scoring import ItemFitScorer, ScoringConfig
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature, FeatureTable
from src.knowledge.item_grants import RULES, ItemGrantTable

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ScoringConfig.load(ROOT / "config/scoring_weights.yaml")


def feat(api: str, tier: int, grants=("AnyComponent",)) -> AugmentFeature:
    return AugmentFeature(api_name=api, name=api, tier=tier, item_grants=list(grants))


def g(kind, qty=1, delay=None, how="random", level=None):
    row = {"kind": kind, "qty": qty, "delay": delay, "how": how}
    return {**row, "level": level} if level is not None else row


TABLE = ItemGrantTable({
    "TREE": [g("emblem", 3)],                                                  # 3 An ngay
    "FLEX": [g("emblem"), g("emblem", delay=5), g("emblem", delay=10), g("emblem", delay=15)],
    "CARE": [g("comp", how="chosen", level=lv) for lv in (5, 6, 7, 8)],     # de manh khi len cap 5..8
}, RULES)


def value(scorer, api, tier, stage="2-1", reroll=False):
    return scorer(api, feat(api, tier), GameState(stage=stage), reroll=reroll).detail["value"]


def test_reviewed_value_uses_tier_standard_and_delay():
    scorer = ItemFitScorer(CONFIG, TABLE)
    assert value(scorer, "TREE", 3) == pytest.approx(1.0)                     # 4,8 manh / chuan KC 4 -> tran
    assert value(scorer, "FLEX", 3) < 0.75                                     # An tra dan mat gia (cach c)


def test_augment_outside_table_keeps_old_estimate():
    old = ItemFitScorer(CONFIG)("OUT", feat("OUT", 3), GameState(stage="2-1"))
    new = ItemFitScorer(CONFIG, TABLE)("OUT", feat("OUT", 3), GameState(stage="2-1"))
    assert new.score == old.score and new.detail["reviewed"] is False


def test_level_grants_follow_fast_pace_and_reroll_fixed_factors():
    scorer = ItemFitScorer(CONFIG, TABLE)
    fast, reroll = value(scorer, "CARE", 2), value(scorer, "CARE", 2, reroll=True)
    assert 0 < reroll <= fast < 1                                              # Reroll len cap khong som hon Fast


def test_reroll_row_rescores_level_augment_only():
    table = ItemGrantTable({"CARE": TABLE.get("CARE"), "TREE": TABLE.get("TREE")}, RULES)
    feats = FeatureTable({"CARE": feat("CARE", 2), "TREE": feat("TREE", 2)})
    advice = AugmentAdvisor(feats, config=CONFIG, item_grants=table).rank_by_plan(
        ["CARE", "TREE"], GameState(stage="2-1"))
    item = {p: {e.api_name: e.components["item_fit"].detail["value"] for e in r.entries}
            for p, r in advice.rankings.items()}
    assert item["reroll"]["CARE"] != item["fast8"]["CARE"]
    assert item["reroll"]["TREE"] == item["fast8"]["TREE"]


def test_shipped_table_loads_rules_from_file():
    table = ItemGrantTable.load(ROOT / "data/augment_item_grants.json")
    assert table.rules["cap"]["3"] == 4.0 and table.has_level("DA_CaretakersFavor")


def test_unsure_group_falls_back_to_old_estimate():
    """Nhom "?" (chua dem: Thu Hang Toc He) khong ap bang; loi da duyet thi ap (audit B7)."""
    table = ItemGrantTable.load(ROOT / "data/augment_item_grants.json")
    assert table.get("DA_TraitLadder") is None and table.get("DA_Expedition") is not None
    assert table.get("DA_GoldenGamble") is not None
    assert len(table.get("DA_ComponentQuest")) == 8                          # 1 manh ngay + 7 lan thang


def test_stage_part_follows_econ_weight_under_ablation():
    """Phan gia tri theo stage nhan w_econ/w_item: tat EconFit thi phan nay cung tat (khong roi ve 1,0)."""
    w = CONFIG.weights
    assert ItemFitScorer(CONFIG).stage_scale == pytest.approx(w["econ_fit"] / w["item_fit"])
    assert ItemFitScorer(CONFIG.with_ablation("econ_fit")).stage_scale == 0.0
    assert ItemFitScorer(CONFIG.only("item_fit")).stage_scale == 0.0
