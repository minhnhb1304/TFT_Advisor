"""Khoa so sanh goi y / lua chon cua video held-out: helper, ChoiceSource va payload cua ReplayService."""

from __future__ import annotations

import json

import pytest

from src.eval import heldout_lock
from src.eval.heldout_lock import heldout_locked as real_heldout_locked
from src.replay.choice_source import ChoiceLabel, ChoiceSource, LabelScreen

from tests.test_replay_web_service import MARKERS, make, video  # noqa: F401  (fixture video)


@pytest.fixture
def split(tmp_path):
    path = tmp_path / "split.json"
    path.write_text(json.dumps({"videos": [{"video_id": "dev_a", "role": "development"},
                                           {"video_id": "held_a", "role": "heldout"}]}), encoding="utf-8")
    return path


def test_development_is_never_locked(split, tmp_path):
    assert real_heldout_locked("dev_a", split, tmp_path / "none.json") is False


def test_heldout_and_unknown_are_locked_until_marker_exists(split, tmp_path):
    marker = tmp_path / "heldout_scored.json"
    assert real_heldout_locked("held_a", split, marker) is True
    assert real_heldout_locked("khong_co_trong_split", split, marker) is True
    marker.write_text("{}", encoding="utf-8")
    assert real_heldout_locked("held_a", split, marker) is False


def test_choice_source_hides_pick_but_keeps_plan_key():
    label = ChoiceLabel("v", "fast9", "2-1", (LabelScreen("3-2", 20.0, 26.0, "ECO"),))
    assert ChoiceSource(label).pick_for(21.0, "3-2").api_name == "ECO"
    pick = ChoiceSource(label, locked=True).pick_for(21.0, "3-2")
    assert pick.api_name == "" and pick.plan_key == "fast9" and pick.source == "none"


def test_locked_video_payload_has_no_match_or_mismatch(tmp_path, video, monkeypatch):  # noqa: F811
    labels = tmp_path / "labels"
    labels.mkdir()
    label = {"video": video.name, "plan": {"route": "fast9", "since": "2-1"},
             "screens": [{"stage": "3-2", "open_s": 20.0, "close_s": 26.0, "picked": "ECO"}]}
    (labels / f"{video.stem}.json").write_text(json.dumps(label), encoding="utf-8")
    monkeypatch.setattr(heldout_lock, "heldout_locked", lambda *a, **k: True)
    svc, _, _ = make(tmp_path)
    try:
        svc.open(video)
        assert svc.wait_idle()
        game = svc.game()
        assert game["heldout_locked"] is True and "held-out" in game["heldout_note"]
        assert len(game["screens"]) == len(MARKERS)
        for screen in game["screens"]:
            assert screen["picked"] is None and screen["pick_source"] == "none"
            assert screen["band"] is None and screen["choice"]["band"] is None
            assert screen["choice"]["picked_slot"] is None and screen["choice"]["gap"] is None
            for ev in screen["events"]:
                assert ev["choice"]["band"] is None and ev["choice"]["picked_slot"] is None
        assert game["summary"]["judged"] == 0 and game["summary"]["mismatches"] == []
        assert game["screens"][0]["choice"]["plan_key"] == "fast9"            # huong van giu
    finally:
        svc.stop()
