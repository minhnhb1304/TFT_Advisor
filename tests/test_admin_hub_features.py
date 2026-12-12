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
