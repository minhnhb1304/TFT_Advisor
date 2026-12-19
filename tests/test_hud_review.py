"""Trang duyệt mù máu + chuỗi held-out (scripts/review_hud_labels.py, /review/hud-labels/).

Kiểm: trang KHÔNG lộ nhãn cũ (duyệt mù), lưu áp vào file nhãn kèm nhật ký cũ -> mới,
"Không rõ" giữ nhãn cũ, giá trị sai khoảng thì không ghi gì, held-out đã chấm thì khoá.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import review_hud_labels as rhl  # noqa: E402
from src.admin_hub.server import Router  # noqa: E402


def setup(tmp_path: Path) -> rhl.HudReviewFeature:
    play = tmp_path / "playtest"
    play.mkdir()
    (tmp_path / "split.json").write_text(json.dumps({"videos": [
        {"video_id": "dev_01", "role": "development"},
        {"video_id": "held_01", "role": "heldout_a"}]}), encoding="utf-8")
    screens = [{"stage": "2-1", "open_s": 120.5, "status": "verified", "hud": {"hp": 100, "streak": 0}},
               {"stage": "4-2", "open_s": 1101.75, "status": "verified", "hud": {"hp": 1, "streak": -3}},
               {"stage": "5-1", "open_s": 1500.0, "status": "draft", "hud": {"hp": 9}}]
    for vid in ("dev_01", "held_01"):
        (play / f"{vid}.json").write_text(json.dumps({"screens": screens}), encoding="utf-8")
    return rhl.HudReviewFeature(review_path=tmp_path / "hud_review.json", playtest_dir=play,
                                split=tmp_path / "split.json", images=tmp_path / "img",
                                scored_marker=tmp_path / "scored.json")


def labels(feature) -> list[dict]:
    return json.loads((feature.playtest_dir / "held_01.json").read_text(encoding="utf-8"))["screens"]


def test_only_verified_heldout_screens_and_no_label_values(tmp_path):
    state = setup(tmp_path).state()
    assert [s["key"] for s in state["screens"]] == ["held_01@120.5", "held_01@1101.75"]
    text = json.dumps(state)
    assert '"hud"' not in text and "1101.75" in text          # khong lo gia tri nhan cu


def test_save_applies_to_labels_and_logs_changes(tmp_path):
    feature = setup(tmp_path)
    out = feature.save({"reviews": {"held_01@1101.75": {"hp": "54", "streak": "-3"},
                                    "held_01@120.5": {"hp": "100", "streak_unclear": True}}})
    assert out["ok"], out
    hud = labels(feature)[1]["hud"]
    assert hud == {"hp": 54, "streak": -3}
    review = json.loads(feature.review_path.read_text(encoding="utf-8"))
    assert [(c["key"], c["field"], c["old"], c["new"]) for c in review["changes"]] == [
        ("held_01@1101.75", "hp", 1, 54)]
    assert labels(feature)[0]["hud"]["streak"] == 0                # "Khong ro" giu nhan cu
    assert feature.summary() == {"done": 2, "total": 2, "unit": "màn đã duyệt"}


def test_bad_value_writes_nothing(tmp_path):
    feature = setup(tmp_path)
    out = feature.save({"reviews": {"held_01@1101.75": {"hp": "140"}, "nope@1": {"hp": "3"}}})
    assert not out["ok"] and len(out["errors"]) == 2
    assert labels(feature)[1]["hud"]["hp"] == 1 and not feature.review_path.exists()


def test_locked_after_heldout_scored(tmp_path):
    feature = setup(tmp_path)
    router = Router()
    router.freeze = lambda: {}
    router.mount("/review/hud-labels/", feature)
    assert router.dispatch("GET", "/review/hud-labels/").code == 200
    (tmp_path / "scored.json").write_text("{}", encoding="utf-8")
    reply = router.dispatch("POST", "/review/hud-labels/api/save", b'{"reviews": {}}')
    assert reply.code == 423
