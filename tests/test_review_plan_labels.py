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
    assert page.code == 200 and b'loadState("api/state"' in page.body
    bad = router.dispatch("POST", "/review/plan-labels/api/save", json.dumps({"rows": {"XP": {"penalty": 9}}}).encode())
    assert json.loads(bad.body)["ok"] is False


def test_real_data_row_counts():
    rows = rpl.make_feature().rows
    econ = [r for r in rows if r["kind"] == "econ"]
    assert len(econ) > 100 and any(not r["econ_type"] for r in econ)
    assert [r["kind"] for r in rows[:len(econ)]] == ["econ"] * len(econ)
    assert 0 < sum(1 for r in rows if r["kind"] == "combat" and r["candidate"]) < 80


# --- "Vang ngay" (gold_now; docs/directional-augment/plan-shortage.md) ---

GOLD_AUTO = {"GOLD": {"value": 14, "why": "14 vàng"}, "XP": {"value": 6, "why": "7 XP→6"}}


@pytest.fixture
def gfeature(tmp_path):
    path = tmp_path / "labels.json"
    path.write_text(json.dumps({"meta": {}, "labels": {}}), encoding="utf-8")
    return rpl.PlanLabelsFeature(rpl.build_rows(FEATURES, EN, VI, {}, tmp_path, GOLD_AUTO), path)


def real_auto():
    import gen_augment_gold_now as gen
    return gen.compute()


# Gia tri chuyen gia chot 2026-12-06 (ten trong cdragon en_us)
EXPECTED_GOLD_NOW = {
    "Invested++": 45, "Advanced Loan+": 33, "Commerce Core": 32, "Rolling For Days": 20, "Cognitive Tax+": 14,
    "Kingslayer": 1, "Money Monsoon": 7, "Duo Queue": 0, "Booster Pack+": 18, "Booster Pack++": 21,
    "Cognitive Overload": 20, "Gain 21 Gold": 21, "Max Build": 20, "Late Game Specialist": 0, "Heroic Grab Bag++": 14,
    # quy tac khac cua chuyen gia: XP chan, cum "now and ..." chi lay phan ngay, 5-cost = 0, tuong ten, "moi 1-cost"
    "Epoch+": 12, "Explosive Growth": 6, "Epic Rolldown": 0, "Money Hungry+": 13, "Booster Pack": 12,
    "Missed Connections": 14, "Sun and Moon": 6, "Luxury Subscription": 8, "Time Skip": 0,
    # chuyen gia tra loi 2026-12-06: tuong 3 sao "mua tiep theo" khong tinh (giu, khong ban); vang sau khi mo
    # anvil = ngay; tung dong xu khong tinh; roll ngau nhien = tich luy; 2 sao 2-5 vang ban 3c-1
    "Construct a Companion": 2, "Forge A Friend": 5, "Nesting Anvils": 6, "Nesting Anvils+": 8,
    "Feeling Lucky": 14, "Prismatic Ticket": 0, "Champ Delivery+": 9, "Champ Delivery++": 12, "Kick Start": 6,
}


@pytest.mark.parametrize("name,expected", sorted(EXPECTED_GOLD_NOW.items()))
def test_real_data_gold_now_auto(name, expected):
    auto = real_auto()
    by_name = {a["name"]: a["value"] for a in auto.values()}
    assert by_name[name] == expected


def test_gold_now_file_matches_generator():
    committed = json.loads((ROOT / "data/augment_gold_now.json").read_text(encoding="utf-8"))["augments"]
    assert committed == real_auto()                                      # sua luat/du lieu -> chay lai scripts/gen_augment_gold_now.py


def test_gold_now_auto_covers_every_econ_row():
    rows = rpl.make_feature().rows
    econ = [r for r in rows if r["econ_ctl"]]
    assert len(econ) > 100 and all(r["gold_now_why"] for r in econ)
    assert all(r["gold_now_auto"] == 0 for r in rows if not r["econ_ctl"])


def test_parse_gold_now_rules():
    import gen_augment_gold_now as gen
    champs = {"A": 1, "B": 2, "C": 5}
    p = lambda d: gen.parse_gold_now(d, champs)[0]
    assert p("Gain 7 XP.") == 6 and p("Gain 1 XP.") == 0 and p("Gain 3 XP.") == 2
    assert p("Gain 3 free rerolls.") == 6
    assert p("Gain 2 1-cost champions and a 2-star 1-cost champion and a 5-cost champion.") == 5
    assert p("Gain a B, a C, and an A.") == 3                            # tuong ten theo cost; 5-cost = 0
    assert p("Gain 4 XP at the start of every round.") == 0              # tre
    assert p("Gain 10 gold now and every round.") == 10
    assert p("When you reach level 9, gain 27 gold.") == 0
    assert p("Gain a copy of each 1-cost champion.") == 1                # champs co 1 tuong 1-cost
    assert p("Gain 26 gold of random champions. (At least one 5-cost guaranteed!)") == 21


def test_gold_now_table_auto_override_and_default():
    from src.decision.scoring.plan_label import PlanLabelTable
    t = PlanLabelTable({"labels": {"X": {"gold_now": 9}, "Y": {"group": "fast", "gold_now": 0}}}, {"X": 3, "Y": 5, "Z": 4})
    assert (t.gold_now("X"), t.gold_now("Y"), t.gold_now("Z"), t.gold_now("none")) == (9, 0, 4, 0)


def test_gold_now_load_reads_auto_file_beside_labels(tmp_path):
    from src.decision.scoring.plan_label import PlanLabelTable
    (tmp_path / "augment_plan_labels.json").write_text(json.dumps({"labels": {"X": {"gold_now": 2}}}), encoding="utf-8")
    (tmp_path / "augment_gold_now.json").write_text(json.dumps({"augments": {"X": {"value": 7}, "Y": {"value": 8}}}), encoding="utf-8")
    t = PlanLabelTable.load(tmp_path / "augment_plan_labels.json")
    assert (t.gold_now("X"), t.gold_now("Y")) == (2, 8)


@pytest.mark.parametrize("bad", ["3", 1.5, -1, True, [1]])
def test_gold_now_invalid_in_file_raises(bad):
    from src.decision.scoring.plan_label import PlanLabelTable
    with pytest.raises(ValueError):
        PlanLabelTable({"labels": {"X": {"gold_now": bad}}})


def test_gold_now_round_trip_through_save(gfeature):
    from src.decision.scoring.plan_label import PlanLabelTable
    by = rows_by_api(gfeature)
    assert by["GOLD"]["econ_ctl"] and by["GOLD"]["gold_now_auto"] == 14 and by["GOLD"]["gold_now_why"] == "14 vàng"
    assert gfeature.save({"rows": {"GOLD": {"label": "", "gold_now": "20"}}})["ok"]
    assert labels_of(gfeature)["GOLD"] == {"gold_now": 20}
    assert rows_by_api(gfeature)["GOLD"]["current"]["gold_now"] == 20
    table = PlanLabelTable(json.loads(gfeature.labels_path.read_text(encoding="utf-8")), {"GOLD": 14})
    assert table.gold_now("GOLD") == 20                                  # chinh engine doc duoc gia tri da luu
    gfeature.save({"rows": {"GOLD": {"label": "", "gold_now": "14"}}})   # trung gia tri tu dong: go muc
    assert "GOLD" not in labels_of(gfeature)
    gfeature.save({"rows": {"GOLD": {"label": "", "gold_now": 0}}})      # 0 la gia tri hop le, khac tu dong
    assert labels_of(gfeature)["GOLD"] == {"gold_now": 0}
    gfeature.save({"rows": {"GOLD": {"label": "", "gold_now": ""}}})     # ve tu dong
    assert "GOLD" not in labels_of(gfeature)


def test_gold_now_keeps_other_fields(gfeature):
    gfeature.save({"rows": {"XP": {"label": "fast9", "note": "n", "gold_now": "2"}}})
    assert labels_of(gfeature)["XP"] == {"group": "fast9", "note": "n", "gold_now": 2}


@pytest.mark.parametrize("value", ["maybe", "-1", "1.5", 3.5, -2, True])
def test_gold_now_invalid_edit_rejected(gfeature, value):
    before = gfeature.labels_path.read_text(encoding="utf-8")
    res = gfeature.save({"rows": {"GOLD": {"label": "", "gold_now": value}}})
    assert not res["ok"] and gfeature.labels_path.read_text(encoding="utf-8") == before


def test_gold_now_rejected_for_non_econ_row(tmp_path):
    features = {"NOECON": AugmentFeature(api_name="NOECON", name="n", category="combat", categories=["combat"], live=True,
                                         offer_rounds=["2-1"], board_condition="x")}
    f = rpl.PlanLabelsFeature(rpl.build_rows(features, [], [], {}, tmp_path), tmp_path / "l.json")
    assert f.rows[0]["econ_ctl"] is False
    assert not f.save({"rows": {"NOECON": {"label": "", "gold_now": "5"}}})["ok"]


# --- gold_now: file thieu, khong gui khoa, dong khong phai kinh te ---

def test_missing_gold_now_file_fails_loudly(tmp_path):
    from src.decision.scoring.plan_label import PlanLabelTable
    (tmp_path / "augment_plan_labels.json").write_text("{}", encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="gen_augment_gold_now"):
        PlanLabelTable.load(tmp_path / "augment_plan_labels.json")
    with pytest.raises(FileNotFoundError):
        PlanLabelTable.load(tmp_path / "augment_plan_labels.json", tmp_path / "elsewhere.json")


def test_gold_now_path_is_registered_in_settings():
    from src.utils.settings import Settings
    assert Settings.load(ROOT / "config/settings.yaml").path("augment_gold_now") == ROOT / "data/augment_gold_now.json"


def test_gold_now_predicate_is_shared():
    from src.decision.scoring.plan_label import is_gold_now_econ
    assert is_gold_now_econ(feat("A", ["econ"], ["gold"]))
    assert is_gold_now_econ(AugmentFeature(api_name="B", name="B", category="econ", econ_value=2))
    assert not is_gold_now_econ(AugmentFeature(api_name="C", name="C", category="combat", econ_value=0))


def test_gold_now_omitted_key_keeps_stored_override(gfeature):
    gfeature.save({"rows": {"GOLD": {"label": "", "gold_now": "20"}}})
    assert gfeature.save({"rows": {"GOLD": {"label": "", "note": "n"}}})["ok"]       # khong gui `gold_now`
    assert labels_of(gfeature)["GOLD"] == {"note": "n", "gold_now": 20}


def test_gold_now_non_econ_row_ignores_empty_or_unchanged(tmp_path):
    features = {"NOECON": AugmentFeature(api_name="NOECON", name="n", category="combat", categories=["combat"], live=True,
                                         offer_rounds=["2-1"], board_condition="x")}
    path = tmp_path / "l.json"
    path.write_text(json.dumps({"labels": {"NOECON": {"note": "n", "gold_now": 5}}}), encoding="utf-8")
    f = rpl.PlanLabelsFeature(rpl.build_rows(features, [], [], {}, tmp_path), path)
    assert f.save({"rows": {"NOECON": {"label": "", "note": "n", "gold_now": ""}}})["ok"]      # rong: bo qua, khong loi
    assert json.loads(path.read_text(encoding="utf-8"))["labels"]["NOECON"] == {"note": "n"}
    path.write_text(json.dumps({"labels": {"NOECON": {"note": "n", "gold_now": 5}}}), encoding="utf-8")
    assert f.save({"rows": {"NOECON": {"label": "", "note": "n", "gold_now": "5"}}})["ok"]     # khong doi: bo qua
    assert not f.save({"rows": {"NOECON": {"label": "", "gold_now": "6"}}})["ok"]              # moi gia tri khac: loi
