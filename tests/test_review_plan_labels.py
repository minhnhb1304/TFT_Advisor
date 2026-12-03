"""Trang hub "Nhan huong" (scripts/review_plan_labels.py): state / save qua Feature + Router. Ghi vao tmp, khong dung data/ that."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from src.admin_hub.server import Router
from src.knowledge.augment_features import AugmentFeature

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import review_plan_labels as rpl  # noqa: E402


def feat(api, cats, econ_type=(), live=True, rounds=("2-1",), **kw):
    return AugmentFeature(api_name=api, name=api, category=cats[0], categories=list(cats), econ_type=list(econ_type),
                          econ_value=3, live=live, offer_rounds=list(rounds), **kw)


FEATURES = {
    "XP": feat("XP", ["econ"], ["xp"], rounds=("3-2",)),
    "GOLD": feat("GOLD", ["econ"], ["gold"]),
    "BLANK": feat("BLANK", ["econ"], []),
    "ROLL": feat("ROLL", ["econ"], ["reroll"], rounds=("4-2",)),
    "COND": feat("COND", ["combat"], board_condition="can 3 tanks"),
    "LVL": feat("LVL", ["combat"]),
    "PLAIN": feat("PLAIN", ["combat"]),
    "DEAD": feat("DEAD", ["econ"], ["xp"], live=False),
}
EN = [{"apiName": "LVL", "isAugment": True, "name": "Lvl", "desc": "At Level 9, gain a unit.", "effects": {}},
      {"apiName": "XP", "isAugment": True, "name": "Xp", "desc": "Gain XP.", "effects": {}}]
VI = [{"apiName": "XP", "isAugment": True, "name": "Kinh nghiệm", "desc": "Nhận XP.", "effects": {}}]


@pytest.fixture
def feature(tmp_path):
    path = tmp_path / "labels.json"
    path.write_text(json.dumps({"meta": {"purpose": "x"}, "labels": {
        "OTHER": "fast", "STAGED": {"default": "reroll", "4": "fast", "5": "none"}}}), encoding="utf-8")
    return rpl.PlanLabelsFeature(rpl.build_rows(FEATURES, EN, VI, {}, tmp_path), path)


def labels_of(feature):
    return json.loads(feature.labels_path.read_text(encoding="utf-8"))["labels"]


def rows_by_api(feature):
    return {r["api_name"]: r for r in feature.state()["rows"]}


def test_rows_cover_live_econ_plus_combat_candidates_in_order(feature):
    rows = feature.state()["rows"]
    assert "DEAD" not in {r["api_name"] for r in rows}
    assert [r["api_name"] for r in rows if r["kind"] == "econ"] == ["BLANK", "GOLD", "XP", "ROLL"]   # econ_type rong truoc, roi theo luot
    assert [r["api_name"] for r in rows][4:6] == ["COND", "LVL"] and rows[-1]["api_name"] == "PLAIN"
    by = rows_by_api(feature)
    assert by["COND"]["candidate"] and by["LVL"]["candidate"] and not by["PLAIN"]["candidate"]
    assert by["XP"]["auto"] == "fast" and by["ROLL"]["auto"] == "reroll" and by["GOLD"]["auto"] is None
    assert by["XP"]["name_vi"] == "Kinh nghiệm" and by["XP"]["name_en"] == "Xp"


def test_state_exposes_current_entries(feature):
    assert all(r["current"] is None for r in feature.state()["rows"])


def test_round_trip_label_penalty_note(feature):
    res = feature.save({"rows": {"XP": {"label": "fast9", "penalty": 0.4, "by_plan": {"fast8": "", "reroll": 0.5}, "note": "len 9"},
                                 "GOLD": {"label": "reroll", "penalty": "", "note": ""}}})
    assert res["ok"]
    saved = labels_of(feature)
    assert saved["XP"] == {"group": "fast9", "off_plan_penalty": 0.4, "penalty_by_plan": {"reroll": 0.5}, "note": "len 9"}
    assert saved["GOLD"] == "reroll"
    cur = rows_by_api(feature)["XP"]["current"]
    assert (cur["label"], cur["penalty"], cur["by_plan"], cur["note"]) == ("fast9", 0.4, {"reroll": 0.5}, "len 9")
    # file doc lai duoc bang bang that cua engine
    from src.decision.scoring.plan_label import PlanLabelTable
    table = PlanLabelTable(json.loads(feature.labels_path.read_text(encoding="utf-8")))
    assert table.penalties == {"XP": 0.4} and table.plan_penalties == {"XP": {"reroll": 0.5}} and table.group("GOLD", FEATURES["GOLD"]) == "reroll"


def test_untouched_entries_and_meta_survive(feature):
    feature.save({"rows": {"XP": {"label": "none"}}})
    data = json.loads(feature.labels_path.read_text(encoding="utf-8"))
    assert data["meta"] == {"purpose": "x"}
    assert data["labels"]["OTHER"] == "fast"
    assert data["labels"]["STAGED"] == {"default": "reroll", "4": "fast", "5": "none"}
    assert data["labels"]["XP"] == "none"


def test_back_to_auto_removes_the_entry_and_matching_auto_writes_nothing(feature):
    feature.save({"rows": {"XP": {"label": "none"}}})
    assert "XP" in labels_of(feature)
    feature.save({"rows": {"XP": {"label": ""}}})
    assert "XP" not in labels_of(feature)
    feature.save({"rows": {"ROLL": {"label": "reroll"}}})          # trung nhan tu dong
    assert "ROLL" not in labels_of(feature)


def test_stage4_override_and_unknown_stage_keys_are_kept(feature, tmp_path):
    feature.save({"rows": {"ROLL": {"label": "", "stage4": "fast"}}})
    assert labels_of(feature)["ROLL"] == {"default": "reroll", "4": "fast"}
    feature.labels_path.write_text(json.dumps({"labels": {"ROLL": {"default": "reroll", "4": "fast", "5": "none"}}}), encoding="utf-8")
    feature.save({"rows": {"ROLL": {"label": "reroll", "stage4": "none"}}})
    assert labels_of(feature)["ROLL"] == {"default": "reroll", "4": "none", "5": "none"}


def test_penalty_only_row_and_removing_it(feature):
    feature.save({"rows": {"XP": {"label": "", "penalty": "0,5"}}})        # dau phay thap phan cua trang
    assert labels_of(feature)["XP"] == {"off_plan_penalty": 0.5}
    assert rows_by_api(feature)["XP"]["current"]["label"] == ""
    feature.save({"rows": {"XP": {"label": "", "penalty": None, "note": ""}}})
    assert "XP" not in labels_of(feature)


@pytest.mark.parametrize("edit", [
    {"label": "fast99"}, {"stage4": "x"}, {"penalty": 1}, {"penalty": 1.2}, {"penalty": -1}, {"penalty": "abc"}, {"by_plan": {"fast8": 1}},
])
def test_invalid_input_is_rejected_and_nothing_is_written(feature, edit):
    before = feature.labels_path.read_text(encoding="utf-8")
    res = feature.save({"rows": {"XP": {"label": "fast", **edit}, "GOLD": {"label": "reroll"}}})
    assert not res["ok"] and res["errors"]
    assert feature.labels_path.read_text(encoding="utf-8") == before


def test_unknown_api_is_rejected(feature):
    res = feature.save({"rows": {"NOPE": {"label": "fast"}}})
    assert not res["ok"] and "NOPE" in res["errors"][0]


def test_penalty_of_exactly_zero_is_kept(feature):
    assert feature.save({"rows": {"XP": {"label": "fast9", "penalty": 0}}})["ok"]
    assert labels_of(feature)["XP"]["off_plan_penalty"] == 0.0


def test_summary_and_router_routes(feature):
    feature.save({"rows": {"XP": {"label": "none"}}})
    assert feature.summary() == {"done": 1, "total": len(feature.rows), "unit": "lõi đã gắn tay"}
    router = Router()
    router.mount("/review/plan-labels/", feature)
    state = router.dispatch("GET", "/review/plan-labels/api/state")
    assert state.code == 200 and json.loads(state.body)["rows"]
    page = router.dispatch("GET", "/review/plan-labels/")
    assert page.code == 200 and b'fetch("api/state")' in page.body
    bad = router.dispatch("POST", "/review/plan-labels/api/save", json.dumps({"rows": {"XP": {"penalty": 9}}}).encode())
    assert json.loads(bad.body)["ok"] is False


def test_real_data_row_counts():
    rows = rpl.make_feature().rows
    econ = [r for r in rows if r["kind"] == "econ"]
    assert len(econ) > 100 and any(not r["econ_type"] for r in econ)
    assert [r["kind"] for r in rows[:len(econ)]] == ["econ"] * len(econ)
    assert 0 < sum(1 for r in rows if r["kind"] == "combat" and r["candidate"]) < 80
