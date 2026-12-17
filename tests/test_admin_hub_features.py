"""3 trang duyet chuyen sang Feature (P2): resolver playtest va state() qua Router.dispatch.
Khong bat server that, khong ghi vao data/ that."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from src.admin_hub.server import Router

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    spec.loader.exec_module(module)
    return module


af = _load("review_augment_features")
il = _load("review_item_labels")
pl = _load("review_playtest_labels")

FAKE_OPTS = {"options": [], "known": set(), "traits": [], "known_traits": set()}


@pytest.fixture
def playtest_dir(tmp_path, monkeypatch):
    d = tmp_path / "playtest"
    d.mkdir()
    (d / "vid_01.json").write_text(json.dumps({"video": "vid_01", "screens": [
        {"status": "verified"}, {"status": "draft"}, {"status": "draft"}]}), encoding="utf-8")
    (tmp_path / "secret.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(pl, "PLAYTEST_DIR", d)
    monkeypatch.setattr(pl, "_FEATURES", {})
    monkeypatch.setattr(pl, "_name_options", lambda *_a, **_k: FAKE_OPTS)
    return d


@pytest.mark.parametrize("path", [
    "/review/playtest/../secret/api/state",
    "/review/playtest/..%2fsecret/api/state",
    "/review/playtest/a/b/../../secret/",
    "/review/playtest/nope/api/state",
    "/review/playtest/.hidden/api/state",
    "/review/playtest/vid_01.json/api/state",
    "/review/playtest//api/state",
    "/review/playtest/vid\01/api/state",
    "/review/other/vid_01/api/state",
])
def test_playtest_resolver_rejects(playtest_dir, path):
    assert pl.playtest_resolver(path) is None


def test_playtest_resolver_accepts_and_caches(playtest_dir):
    prefix, feat = pl.playtest_resolver("/review/playtest/vid_01/api/state")
    assert prefix == "/review/playtest/vid_01/"
    assert pl.playtest_resolver("/review/playtest/vid_01/")[1] is feat      # chung khoa ghi


def test_playtest_state_via_router(playtest_dir):
    router = Router()
    router.add_resolver(pl.playtest_resolver)
    reply = router.dispatch("GET", "/review/playtest/vid_01/api/state")
    assert reply.code == 200 and json.loads(reply.body)["labels"]["video"] == "vid_01"
    assert router.dispatch("GET", "/review/playtest/vid_01/").code == 200
    assert router.dispatch("GET", "/review/playtest/../secret/api/state").code == 404
    assert router.dispatch("POST", "/review/playtest/vid_01/api/resolve", b'{"text": "DA_X"}').code == 200
    assert router.dispatch("POST", "/review/playtest/vid_01/api/snapshot", b'{"at_s": 1}').code == 400


def test_playtest_files_summary(playtest_dir):
    assert pl.playtest_files() == [{"stem": "vid_01", "done": 1, "total": 3, "unit": "màn đã xác nhận",
                                    "missing": ["màn chưa xác nhận", "hướng bài", "hạng"]}]


def test_playtest_files_nothing_missing_when_done(playtest_dir):
    (playtest_dir / "vid_02.json").write_text(json.dumps({"screens": [{"status": "verified"}],
                                                          "plan": {"route": "fast8"}, "final_placement": 3}),
                                              encoding="utf-8")
    assert pl.playtest_files()[1]["missing"] == []


def test_playtest_resolver_attaches_video(playtest_dir, tmp_path, monkeypatch):
    videos = tmp_path / "videos"
    videos.mkdir()
    (videos / "vid_01.mp4").write_bytes(b"")
    monkeypatch.setattr(pl, "VIDEO_DIR", videos)
    assert pl.playtest_resolver("/review/playtest/vid_01/")[1].video == str(videos / "vid_01.mp4")


def test_item_labels_state_and_save(tmp_path, monkeypatch):
    labels = tmp_path / "unit_items.json"
    labels.write_text(json.dumps({"frames": [{"id": "f1", "verified": False, "units": []}]}), encoding="utf-8")
    monkeypatch.setattr(il, "ROOT", tmp_path)
    monkeypatch.setattr(il, "LABELS", labels)
    feat = il.ItemLabelsFeature(options=[{"api": "TFT_Item_X"}])
    router = Router()
    router.mount("/review/item-labels/", feat)
    assert router.dispatch("GET", "/review/item-labels/api/state").code == 200
    assert feat.summary() == {"done": 0, "total": 1, "unit": "khung đã kiểm"}
    body = json.dumps({"frames": [{"id": "f1", "verified": True, "units": [], "bench": []}]}).encode()
    reply = router.dispatch("POST", "/review/item-labels/api/save", body)
    assert json.loads(reply.body) == {"ok": True, "verified": 1}
    assert json.loads(labels.read_text(encoding="utf-8"))["frames"][0]["verified"] is True
    assert not list(tmp_path.glob("*.tmp"))


def test_augment_features_state_via_router(monkeypatch):
    review = ROOT / "data" / "eval" / "_test_missing_review.json"       # khong ton tai, khong ghi
    rows = [{"api_name": "A1", "name": "A1"}]
    feat = af.AugmentFeaturesFeature(rows, {"item_grants": [], "trait_affinity": []}, review,
                                     ROOT / "data" / "augment_features.json")
    router = Router()
    router.freeze = lambda: {"frozen": False}        # test kiem tu choi lõi la, khong phai khoa
    router.mount("/review/features/", feat)
    reply = router.dispatch("GET", "/review/features/api/state")
    assert reply.code == 200 and json.loads(reply.body)["rows"] == rows
    assert feat.summary() == {"done": 0, "total": 1, "unit": "lõi đã duyệt"}
    bad = router.dispatch("POST", "/review/features/api/save", b'{"api_name": "zzz", "review": null}')
    assert json.loads(bad.body)["ok"] is False
    assert not review.exists()


def test_augment_features_save_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(af, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    rows = [{"api_name": "A1", "name": "A1", "tempo": "immediate"}]
    feat = af.AugmentFeaturesFeature(rows, {"item_grants": [], "trait_affinity": []},
                                     tmp_path / "data" / "review.json", tmp_path / "data" / "f.json")
    out = feat.save({"api_name": "A1", "review": {"verdict": "ok"}})
    assert out["ok"] and out["entry"]["verdict"] == "ok"
    assert feat.summary()["done"] == 1
    assert not list((tmp_path / "data").glob("*.tmp"))
    assert not feat.save({"api_name": "A1", "review": {"verdict": "bogus"}})["ok"]


# -- khoa nhan held-out sau khi cham (audit #1) ----------------------------------------------------

@pytest.fixture
def heldout_env(playtest_dir, tmp_path, monkeypatch):
    (playtest_dir / "held_01.json").write_text(json.dumps({"video": "held_01", "screens": []}), encoding="utf-8")
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"videos": [{"video_id": "vid_01", "role": "development"},
                                            {"video_id": "held_01", "role": "heldout_player"}]}), encoding="utf-8")
    marker = tmp_path / "heldout_scored.json"
    monkeypatch.setattr(pl, "SPLIT", split)
    monkeypatch.setattr(pl, "HELDOUT_SCORED", marker)
    router = Router()
    router.freeze = lambda: {"frozen": True, "patch": "18.6", "reason": "", "file": "config/data_freeze.yaml"}
    router.add_resolver(pl.playtest_resolver)
    return router, marker


def test_playtest_labels_save_while_frozen(heldout_env):
    router, _ = heldout_env
    # Dong bang du lieu tri thuc khong khoa nhan playtest: viec gan nhan van tiep tuc
    reply = router.dispatch("POST", "/review/playtest/held_01/api/save", b'{"video": "held_01", "screens": []}')
    assert reply.code == 200 and json.loads(reply.body)["ok"] is True


def test_heldout_labels_locked_after_scoring(heldout_env):
    from src.eval.dataset_split import mark_heldout_scored

    router, marker = heldout_env
    mark_heldout_scored(["held_01"], "runs/advice_x.json", "2026-12-22T00:00:00+00:00", marker)
    reply = router.dispatch("POST", "/review/playtest/held_01/api/save", b'{"video": "held_01", "screens": []}')
    out = json.loads(reply.body)
    assert reply.code == 423 and "held_01" in out["error"] and "heldout_scored" in out["error"]
    lock = json.loads(router.dispatch("GET", "/review/playtest/held_01/api/lock").body)["write_lock"]
    assert lock == out["error"]
    # Ban development van luu duoc
    dev = router.dispatch("POST", "/review/playtest/vid_01/api/save", b'{"video": "vid_01", "screens": []}')
    assert dev.code == 200 and json.loads(dev.body)["ok"] is True


def test_heldout_marker_accumulates_runs(tmp_path):
    from src.eval.dataset_split import heldout_scored, mark_heldout_scored

    marker = tmp_path / "m.json"
    assert heldout_scored(marker) is None
    mark_heldout_scored(["b", "a"], "r1.json", "t1", marker)
    mark_heldout_scored(["c"], "r2.json", "t2", marker)
    data = heldout_scored(marker)
    assert data["videos"] == ["a", "b", "c"] and [r["run_file"] for r in data["runs"]] == ["r1.json", "r2.json"]
    marker.write_text("{hong", encoding="utf-8")
    assert heldout_scored(marker) is not None          # file hong: coi nhu DA cham (khoa)


# -- truong chi xem tren trang duyet dac trung (audit, review-edits-must-apply) -----------------------

@pytest.mark.parametrize("field,value", [("trait_affinity", ["T1"]), ("board_condition", "cần 3 tướng")])
def test_augment_features_refuses_read_only_fields_at_save(tmp_path, monkeypatch, field, value):
    monkeypatch.setattr(af, "ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    rows = [{"api_name": "A1", "name": "A1", "tempo": "immediate", "trait_affinity": [], "board_condition": None}]
    review = tmp_path / "data" / "review.json"
    feat = af.AugmentFeaturesFeature(rows, {"item_grants": [], "trait_affinity": [{"api": "T1", "name": "T1"}]},
                                     review, tmp_path / "data" / "f.json")
    out = feat.save({"api_name": "A1", "review": {"verdict": "wrong", "fix": {field: value}}})
    assert out["ok"] is False and field in out["error"] and "chỉ xem" in out["error"]
    assert not review.exists()
    # Gui lai dung gia tri hien tai (trang cu gui ca form) thi khong bi chan boi truong chi xem
    same = feat.save({"api_name": "A1", "review": {"verdict": "wrong", "fix": {field: rows[0][field]}}})
    assert "chỉ xem" not in str(same.get("error", ""))
