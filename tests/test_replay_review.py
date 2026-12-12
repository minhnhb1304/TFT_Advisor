"""P2: nguon "Ban chon" va so sanh voi goi y (src/replay/choice_source.py, review.py)."""

from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest

from src.replay.bands import CLOSE, FAR, MATCH, OFF
from src.replay.choice_source import (
    DEFAULT_LABEL_DIR,
    ChoiceSource,
    IconChoices,
    load_label,
    plan_key_for_route,
)
from src.replay.review import GameReviewVM, build_choice

LABEL = {
    "video": "demo_01.mp4",
    "plan": {"route": "standard", "carry": "x", "since": "2-1", "notes": ""},
    "screens": [
        {"stage": "2-1", "open_s": 100.0, "close_s": 120.0, "picked": "DA_B", "offers": []},
        {"stage": "3-2", "open_s": 300.0, "close_s": 320.0, "picked": "DA_C", "offers": []},
        {"stage": "4-2", "open_s": 500.0, "close_s": 520.0, "picked": None, "offers": []},
    ],
}


@pytest.fixture
def label_dir(tmp_path):
    (tmp_path / "demo_01.json").write_text(json.dumps(LABEL), encoding="utf-8")
    (tmp_path / "other_name.json").write_text(
        json.dumps({**LABEL, "video": "renamed.mp4"}), encoding="utf-8")
    return tmp_path


def _entry(api, total):
    return NS(api_name=api, total=total)


def _card(slot, api):
    return NS(slot=slot, api_names=(api,) if api else ())


def _event(stage, cards, overall, plans=None, lines=()):
    bundle = NS(
        ranking=NS(entries=[_entry(a, s) for a, s in overall]),
        plans=NS(rankings={k: NS(entries=[_entry(a, s) for a, s in v]) for k, v in (plans or {}).items()},
                 lines=list(lines)),
    )
    return NS(t=10.0, stage=stage, bundle=bundle, cards=tuple(_card(i, a) for i, a in enumerate(cards)))


SCORES = [("DA_A", 0.70), ("DA_B", 0.66), ("DA_C", 0.50)]
F9_LINE = NS(plans=[NS(key="fast9", token="F9")])


# -- R1: nguon ------------------------------------------------------------

def test_load_label_by_stem_and_by_video_field(label_dir):
    assert load_label("D:/videos/demo_01.mp4", label_dir).video == "demo_01.mp4"
    assert load_label("renamed.mp4", label_dir).video == "renamed.mp4"
    assert load_label("missing.mp4", label_dir) is None


def test_route_maps_to_engine_plan_key():
    assert plan_key_for_route("standard") == "fast8"
    assert plan_key_for_route("reroll3") == "reroll"
    assert plan_key_for_route("fast9") == "fast9"
    assert plan_key_for_route(None) is None


def test_match_by_time_then_by_stage(label_dir):
    label = load_label("demo_01.mp4", label_dir)
    assert label.pick_for(110.0, "2-1").api_name == "DA_B"
    assert label.pick_for(110.0).plan_key == "fast8"
    assert label.pick_for(125.0, "2-1").api_name == "DA_B"       # ngoai khoang -> gan nhat theo stage
    assert label.pick_for(310.0, "3-2").source == "label"
    assert label.pick_for(110.0, "3-2").api_name == "DA_C"       # stage doc ra khac thoi gian: stage thang
    assert label.pick_for(200.0) is None                         # giua hai man, khong biet stage
    assert label.pick_for(510.0, "4-2") is None                  # nhan chua dien picked


def test_plan_applies_only_since_stage(label_dir):
    data = {**LABEL, "plan": {"route": "fast9", "since": "3-2"}}
    (label_dir / "late.json").write_text(json.dumps({**data, "video": "late.mp4"}), encoding="utf-8")
    label = load_label("late.mp4", label_dir)
    assert label.pick_for(110.0, "2-1").plan_key is None
    assert label.pick_for(310.0, "3-2").plan_key == "fast9"


def test_plan_before_since_uses_before(label_dir):
    data = {**LABEL, "plan": {"route": "fast8", "since": "3-6", "before": "reroll3"}}  # doi huong o 3-6
    (label_dir / "pivot.json").write_text(json.dumps({**data, "video": "pivot.mp4"}), encoding="utf-8")
    label = load_label("pivot.mp4", label_dir)
    assert label.plan_key_at("3-2") == "reroll"
    assert label.plan_key_at("4-2") == "fast8"


def test_icons_assign_new_held_to_latest_open_screen():
    icons = IconChoices()
    icons.note_screen("2-1")
    assert icons.note_held("DA_B") == "2-1"
    icons.note_screen("3-2")
    assert icons.note_held("DA_B") is None                       # lap lai: bo qua
    assert icons.note_held("DA_C") == "3-2"
    assert icons.note_held("DA_D") is None                       # het man trong
    pick = icons.pick_for("3-2")
    assert (pick.api_name, pick.source, pick.plan_key) == ("DA_C", "icons", None)
    icons.note_screen("2-1")                                     # vao lai man cu: xoa lua chon cu
    assert icons.pick_for("2-1") is None


def test_source_prefers_label_then_icons(tmp_path, label_dir):
    src = ChoiceSource.for_video("demo_01.mp4", label_dir)
    assert src.pick_for(110.0, "2-1").source == "label"
    src.note_screen("4-2")
    src.note_held("DA_Z")
    assert src.pick_for(510.0, "4-2").source == "icons"          # nhan khong co picked -> dai icon
    unlabeled = ChoiceSource.for_video("nolabel.mp4", tmp_path / "empty")
    assert unlabeled.pick_for(5.0, "2-1") is None
    unlabeled.note_screen("2-1")
    unlabeled.note_held("DA_B")
    assert unlabeled.pick_for(5.0, "2-1").source == "icons"


# -- R2: build_choice ------------------------------------------------------

def test_match_line():
    vm = build_choice(_event("2-1", ["DA_A", "DA_B", "DA_C"], SCORES), "DA_A")
    assert vm.band is MATCH and vm.gap == 0 and vm.picked_slot == vm.suggested_slot == 0
    assert vm.line == "✓ Khớp gợi ý (chung)"


def test_mismatch_line_with_plan_ranking_and_bands():
    fast9 = [("DA_A", 0.60), ("DA_B", 0.56), ("DA_C", 0.40)]
    ev = _event("2-1", ["DA_A", "DA_B", "DA_C"], [("DA_C", 0.9)], {"fast9": fast9}, [F9_LINE])
    vm = build_choice(ev, "DA_B", "fast9")
    assert (vm.plan_key, vm.suggested_slot, vm.picked_slot, vm.source) == ("fast9", 0, 1, "label")
    assert vm.gap == pytest.approx(0.04) and vm.band is OFF
    assert vm.line == "Bạn chọn ô 2 · gợi ý ô 1 · −0,04 · Lệch (F9)"
    assert build_choice(ev, "DA_C", "fast9").band is FAR
    close = _event("2-1", ["DA_A", "DA_B"], [("DA_A", 0.70), ("DA_B", 0.69)])
    assert build_choice(close, "DA_B").band is CLOSE


def test_missing_plan_ranking_falls_back_and_says_so():
    ev = _event("2-1", ["DA_A", "DA_B"], SCORES)
    vm = build_choice(ev, "DA_B", "fast9")
    assert vm.plan_key is None and vm.line.endswith("(chung)")


def test_picked_not_in_final_offer_has_no_band():
    vm = build_choice(_event("2-1", ["DA_A", "DA_B", "DA_C"], SCORES), "DA_GONE")
    assert vm.band is None and vm.picked_slot is None and vm.gap is None
    assert "không nằm trong" in vm.line and "gợi ý ô 1" in vm.line


def test_no_pick_shows_suggestion_only():
    vm = build_choice(_event("2-1", ["DA_A", "DA_B", "DA_C"], SCORES), None, source="none")
    assert vm.band is None and vm.source == "none" and vm.suggested_slot == 0
    assert vm.line.startswith("Gợi ý ô 1")


def test_unscored_pick_has_no_band():
    vm = build_choice(_event("2-1", ["DA_A", "DA_X"], SCORES), "DA_X")
    assert vm.picked_slot == 1 and vm.band is None and "chưa có điểm" in vm.line


# -- R3: GameReviewVM ------------------------------------------------------

def test_review_summary_mismatches_and_revisit():
    review = GameReviewVM()
    cards = ["DA_A", "DA_B", "DA_C"]
    review.record(build_choice(_event("2-1", cards, SCORES), "DA_A"), 110.0)
    review.record(build_choice(_event("3-2", cards, SCORES), "DA_C"), 310.0)
    review.record(build_choice(_event("4-2", cards, SCORES), "DA_A"), 510.0)
    assert review.summary == "Khớp 2/3"
    assert [(s, t) for s, t, _ in review.mismatches] == [("3-2", 310.0)]
    review.record(build_choice(_event("3-2", cards, SCORES), "DA_A"), 312.0)   # vao lai: thay
    assert review.summary == "Khớp 3/3" and review.mismatches == []
    review.record(build_choice(_event("5-2", cards, SCORES), None, source="none"), 700.0)
    assert review.summary == "Khớp 3/3 · 1 màn chưa so được"
    assert GameReviewVM().summary == "Chưa có màn nào so được"


# -- 15/15 tren nhan that (video giu lai 18.6) --------------------------------

HELD_OUT = ("minh_11", "minh_12", "minh_13", "minh_14", "chien_01")


def test_real_labels_return_picked_for_every_screen():
    total = 0
    for vid in HELD_OUT:
        label = load_label(f"{vid}.mp4", DEFAULT_LABEL_DIR)
        assert label is not None, vid
        src = ChoiceSource(label)
        for s in label.screens:
            for t in (s.open_s, (s.open_s + s.close_s) / 2, s.close_s):
                pick = src.pick_for(t, s.stage)
                assert pick and pick.api_name == s.picked and pick.source == "label", (vid, s.stage, t)
                assert src.pick_for(t).api_name == s.picked          # khong biet stage van ghep duoc theo thoi gian
            total += 1
        last = label.screens[-1]                                     # 4-2: moi nhan deu da qua `since`
        assert src.pick_for(last.open_s, last.stage).plan_key == plan_key_for_route(label.route)
    assert total == 15
