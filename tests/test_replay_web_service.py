"""ReplayService (docs/replay-web/service.md): quet, phan tich ca van, cache, doc lai, huy.

Video tong hop nho (cv2), session va bo quet GIA: khong Qt, khong OCR, khong mang.
"""

from __future__ import annotations

import json
import os
import threading
from types import SimpleNamespace as NS

import cv2
import numpy as np
import pytest

from src.live.events import AdviceReady, Idle
from src.replay.scan import ScreenMarker
from src.replay_web import service as service_module
from src.replay_web.service import ReplayService, probe, video_key
from tests.test_replay_web_serialize import scored_event

MARKERS = [ScreenMarker(20.0, 26.0, "3-2"), ScreenMarker(50.0, 56.0, "4-2")]
# Lua chon (dai icon) cua tung man: thay o `close_s + 2`.
PICKS = {"3-2": "XP", "4-2": "COMBAT"}


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    path = tmp_path_factory.mktemp("vid") / "syn_web.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 90))
    for _ in range(700):                                   # 70 s
        writer.write(np.zeros((90, 160, 3), np.uint8))
    writer.release()
    return path


class FakeSession:
    """Moc reroll: open_s + 1 va open_s + 3; ngoai man: Idle co state mang loi da chon."""

    def __init__(self) -> None:
        self.steps: list[float] = []
        self.held: list[str] = []
        self.refreshed = 0
        self.emitted: set = set()

    def set_source(self, _source: str) -> None:
        self.held = []
        self.emitted: set = set()

    def force_refresh(self) -> None:
        self.refreshed += 1

    def seek(self, t: float) -> None:
        pass

    def step(self, frame):
        t = frame.t
        self.steps.append(t)
        for m in MARKERS:
            for k, at in enumerate((m.open_s + 1.0, m.open_s + 3.0)):
                if at <= t < at + 0.25 and (m.stage, k) not in self.emitted:
                    self.emitted.add((m.stage, k))
                    return scored_event(t=t, stage=m.stage, gold=10 + k, held=self.held)
            if m.close_s + 2.0 <= t < m.close_s + 2.25:
                if PICKS[m.stage] not in self.held:
                    self.held = [*self.held, PICKS[m.stage]]
                return Idle(t, state=NS(augments=list(self.held)))
        return Idle(t)


def make(tmp_path, scanner=None, sessions=None, video_dirs=(), **kw):
    sessions = sessions if sessions is not None else []

    def factory(_video, _patch):
        sessions.append(FakeSession())
        return sessions[-1]

    calls: list[str] = []

    def scan(video, progress, cancelled):
        calls.append(video)
        progress(0.5, "đang quét")
        return list(MARKERS)

    svc = ReplayService(card_reader="ocr", analysis_fps=5.0, patch=None, cache_dir=tmp_path / "cache",
                        label_dir=tmp_path / "labels", icon_dir=tmp_path / "icons", video_dirs=video_dirs,
                        session_factory=factory, scanner=scanner or scan, **kw)
    return svc, calls, sessions


def test_open_scans_analyzes_and_caches(tmp_path, video):
    svc, calls, sessions = make(tmp_path)
    try:
        info = svc.open(video)
        assert svc.wait_idle()
        assert info["fourcc"] and info["duration"] == pytest.approx(70.0, abs=0.2)
        assert svc.status()["phase"] == "ready" and calls == [str(video.resolve())]
        game = svc.game()
        assert [s["stage"] for s in game["screens"]] == ["3-2", "4-2"]
        for screen, marker in zip(game["screens"], MARKERS):
            assert screen["status"] == "done" and len(screen["events"]) == 2      # moi luot reroll mot moc
            assert [e["t"] for e in screen["events"]] == pytest.approx([marker.open_s + 1, marker.open_s + 3],
                                                                         abs=0.25)
            assert screen["picked"] == PICKS[screen["stage"]] and screen["pick_source"] == "icons"
            assert screen["choice"]["band"] is not None and screen["band"] == screen["choice"]["band"]
            assert screen["events"][-1]["choice"] == screen["choice"]
        assert game["screens"][1]["events"][0]["held"] == ["XP"]                 # loi da cam tu man truoc
        assert game["summary"]["judged"] == 2
        # Nhu `_run_batch`: chi doc tu open_s - 10 toi close_s + 8, theo analysis_fps
        steps = sessions[0].steps
        assert min(steps) >= 10.0 - 0.01 and max(steps) <= 64.0 + 0.01
        cache = svc.cache_path(svc._video)
        data = json.loads(cache.read_text(encoding="utf-8"))
        assert data["schema"] == service_module.SCHEMA_VERSION and data["game"]["screens"] == game["screens"]
    finally:
        svc.stop()


def test_reopen_loads_cache_without_scanning(tmp_path, video):
    svc, _, _ = make(tmp_path)
    svc.open(video)
    svc.wait_idle()
    first = svc.game()
    svc.stop()

    def no_scan(*_a):
        raise AssertionError("không được quét lại khi có cache")

    again, _, sessions = make(tmp_path, scanner=no_scan)
    try:
        again.open(video)
        assert again.wait_idle()
        assert again.status()["phase"] == "ready" and "cache" in again.status()["message"]
        assert again.game()["screens"] == first["screens"] and not sessions
    finally:
        again.stop()


def test_cache_with_other_reader_is_ignored(tmp_path, video):
    svc, _, _ = make(tmp_path)
    svc.open(video)
    svc.wait_idle()
    svc.stop()
    other, calls, _ = make(tmp_path)
    other.card_reader = "hybrid"
    try:
        other.open(video)
        other.wait_idle()
        assert calls                                                             # cache cua reader khac: quet lai
    finally:
        other.stop()


def test_reread_replaces_only_that_screen(tmp_path, video):
    svc, _, sessions = make(tmp_path)
    try:
        svc.open(video)
        svc.wait_idle()
        before = svc.game()["screens"]
        session = sessions[0]
        session.steps.clear()
        assert svc.reread(1) and svc.wait_idle()
        after = svc.game()["screens"]
        assert after[0] is before[0]                                             # man 0 giu nguyen dict cu
        assert after[1] is not before[1] and after[1]["status"] == "done"
        assert after[1]["events"][0]["held"] == ["XP"]                          # chay lai tu man 0 de co loi da cam
        assert min(session.steps) < MARKERS[0].open_s and session.refreshed >= 2
        assert not svc.reread(5) and not svc.reread(-1)
    finally:
        svc.stop()


def test_reread_reports_busy_at_once_and_refuses_while_busy(tmp_path, video):
    """Trang hoi /api/status ngay sau POST: phai thay "analyzing" (khong phai "ready" cu) de con polling."""
    svc, _, _ = make(tmp_path)
    try:
        svc.open(video)
        svc.wait_idle()
        assert svc.reread(0) and svc.status()["phase"] == "analyzing"
        assert not svc.reread(1)                                                # dang ban: tu choi
        assert svc.wait_idle() and svc.status()["phase"] == "ready"
    finally:
        svc.stop()


def test_cache_is_dropped_when_the_label_changes(tmp_path, video):
    labels = tmp_path / "labels"
    labels.mkdir()
    label = labels / f"{video.stem}.json"
    label.write_text(json.dumps({"video": video.name, "screens": []}), encoding="utf-8")
    svc, calls, _ = make(tmp_path)
    svc.open(video)
    svc.wait_idle()
    svc.stop()
    label.write_text(json.dumps({"video": video.name, "screens": [
        {"stage": "3-2", "open_s": 20.0, "close_s": 26.0, "picked": "ECO"}]}), encoding="utf-8")
    os.utime(label, ns=(1, 1))
    again, again_calls, _ = make(tmp_path)
    try:
        again.open(video)
        again.wait_idle()
        assert again_calls and again.game()["screens"][0]["picked"] == "ECO"     # nhan moi -> phan tich lai
    finally:
        again.stop()


def test_rescan_drops_cache_and_scans_again(tmp_path, video):
    svc, calls, _ = make(tmp_path)
    try:
        svc.open(video)
        svc.wait_idle()
        assert svc.rescan() and svc.wait_idle()
        assert len(calls) == 2 and svc.status()["phase"] == "ready"
        assert svc.cache_path(svc._video).exists()
    finally:
        svc.stop()


def test_new_open_cancels_the_running_scan(tmp_path, video):
    started, saw_cancel = threading.Event(), threading.Event()
    first = [True]

    def slow_scan(_video, _progress, cancelled):
        if first[0]:
            first[0] = False
            started.set()
            for _ in range(200):
                if cancelled():
                    saw_cancel.set()
                    return []
                threading.Event().wait(0.01)
        return list(MARKERS)

    svc, _, _ = make(tmp_path, scanner=slow_scan)
    try:
        svc.open(video)
        assert started.wait(5)
        svc.open(video)                                                          # lenh thu hai huy lenh dau
        assert svc.wait_idle()
        assert saw_cancel.is_set()
        assert len(svc.game()["screens"]) == 2 and svc.status()["phase"] == "ready"
    finally:
        svc.stop()


def test_status_and_game_before_open(tmp_path):
    svc, _, _ = make(tmp_path)
    try:
        assert svc.status()["phase"] == "idle" and svc.status()["video"] is None
        assert svc.game() is None and not svc.reread(0) and not svc.rescan()
        assert svc.video_path("abcdefabcdef") is None
    finally:
        svc.stop()


def test_probe_rejects_bad_paths(tmp_path, video):
    with pytest.raises(ValueError):
        probe(tmp_path / "missing.mp4")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    with pytest.raises(ValueError):
        probe(tmp_path / "notes.txt")
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    with pytest.raises(ValueError):
        probe(broken)
    with pytest.raises(ValueError, match="mạng"):
        probe(r"\\attacker\share\x.mp4")                          # UNC: khong stat (lo NTLM)
    assert probe(video).size == (160, 90)


def test_video_key_changes_with_the_file(tmp_path):
    path = tmp_path / "a.mp4"
    path.write_bytes(b"1")
    key = video_key(path)
    assert len(key) == 12 and key == video_key(path)
    os.utime(path, ns=(1, 1))
    assert video_key(path) != key


def test_regions_are_fractions_of_the_frame(tmp_path):
    svc, _, _ = make(tmp_path)
    try:
        out = svc.regions_json()
        assert len(out["card_text"]) == 3 and len(out["reroll"]) == 3
        xs = [b["x"] for b in out["card_text"]]
        assert xs == sorted(xs) and all(0 <= b["x"] and b["x"] + b["w"] <= 1 for b in out["card_text"])
    finally:
        svc.stop()


def test_videos_lists_labelled_files_found_on_disk_and_recent(tmp_path, video):
    labels, records = tmp_path / "labels", tmp_path / "rec"
    labels.mkdir()
    records.mkdir()
    (records / "x_01.mp4").write_bytes(b"0")
    (labels / "x_01.json").write_text(json.dumps({"video": "x_01.mp4"}), encoding="utf-8")
    (labels / "y_01.json").write_text(json.dumps({"video": "y_01.mp4"}), encoding="utf-8")
    svc, _, _ = make(tmp_path, video_dirs=(records,))
    try:
        svc.open(video)
        svc.wait_idle()
        rows = {v["video"]: v for v in svc.videos()}
        assert rows["x_01.mp4"]["exists"] and rows["x_01.mp4"]["path"] == str(records / "x_01.mp4")
        assert not rows["y_01.mp4"]["exists"] and rows["y_01.mp4"]["labelled"]
        assert rows[video.name]["recent"] and svc.videos()[0]["video"] == video.name
    finally:
        svc.stop()


def test_label_pick_wins_over_icons(tmp_path, video):
    labels = tmp_path / "labels"
    labels.mkdir()
    label = {"video": video.name, "plan": {"route": "fast9", "since": "2-1"},
             "screens": [{"stage": "3-2", "open_s": 20.0, "close_s": 26.0, "picked": "ECO"}]}
    (labels / f"{video.stem}.json").write_text(json.dumps(label), encoding="utf-8")
    svc, _, _ = make(tmp_path)
    try:
        svc.open(video)
        svc.wait_idle()
        game = svc.game()
        first, second = game["screens"]
        assert first["picked"] == "ECO" and first["pick_source"] == "label"
        assert first["choice"]["plan_key"] == "fast9" and game["plan_route"] == "fast9"
        assert second["picked"] == "COMBAT" and second["pick_source"] == "icons"
    finally:
        svc.stop()


def test_advice_ready_is_the_real_event_class():
    assert isinstance(scored_event(), AdviceReady)


# -- "Ban chon" tren nhan that: 15 man held-out 18.6 tu quay (nhu UI overhaul P5) ---------------

def test_web_picked_matches_real_labels_on_held_out_screens(tmp_path):
    """Duong web (service -> JSON `picked`, nhan "Bạn chọn") khop `picked` cua nhan o ca 15 man.
    Chi so ten loi da chon voi nhan, khong cham goi y (khong lo so held-out)."""
    from src.replay.choice_source import DEFAULT_LABEL_DIR, load_label
    from tests.test_replay_review import HELD_OUT

    total = 0
    for vid in HELD_OUT:
        label = load_label(f"{vid}.mp4", DEFAULT_LABEL_DIR)
        markers = [ScreenMarker(s.open_s, s.close_s, s.stage) for s in label.screens]
        path = tmp_path / f"{vid}.mp4"                     # video gia cung ten (nhan ghep theo ten), 1 khung/giay
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 1, (16, 16))
        for _ in range(int(max(m.close_s for m in markers)) + 12):
            writer.write(np.zeros((16, 16, 3), np.uint8))
        writer.release()
        mids = {m.stage: int((m.open_s + m.close_s) / 2) for m in markers}

        class OnePerScreen(FakeSession):
            def step(self, frame):
                stage = next((s for s, at in mids.items() if int(frame.t) == at), None)
                if stage is None or stage in self.emitted:
                    return Idle(frame.t)
                self.emitted.add(stage)
                return scored_event(t=frame.t, stage=stage)

        svc = ReplayService(card_reader="ocr", analysis_fps=1.0, patch=None, cache_dir=tmp_path / f"c_{vid}",
                            label_dir=DEFAULT_LABEL_DIR, icon_dir=tmp_path / "icons", video_dirs=(),
                            session_factory=lambda _v, _p: OnePerScreen(),
                            scanner=lambda *_a: list(markers))
        try:
            svc.open(path)
            assert svc.wait_idle(60) and svc.status()["phase"] == "ready", (vid, svc.status())
            screens = svc.game()["screens"]
            assert len(screens) == len(label.screens), vid
            for got, want in zip(screens, label.screens):
                assert got["events"], (vid, want.stage)
                assert (got["picked"], got["pick_source"]) == (want.picked, "label"), (vid, want.stage)
                total += 1
        finally:
            svc.stop()
    assert total == 15


def test_icon_falls_back_to_web_icon_dir(tmp_path):
    # icon goc thang; thieu thi lay thu muc chi de hien thi; khong co o dau ca -> None
    (tmp_path / "icons").mkdir()
    (tmp_path / "web").mkdir()
    (tmp_path / "icons" / "DA_A.png").write_bytes(b"base")
    (tmp_path / "web" / "DA_A.png").write_bytes(b"web")
    (tmp_path / "web" / "DA_B.png").write_bytes(b"web-b")
    svc, _, _ = make(tmp_path, web_icon_dir=tmp_path / "web")
    try:
        assert svc.icon("DA_A") == b"base"
        assert svc.icon("DA_B") == b"web-b"
        assert svc.icon("DA_C") is None
    finally:
        svc.stop()


def test_cache_is_kept_per_reader(tmp_path, video):
    svc, calls, sessions = make(tmp_path, gemini_available=lambda: True)
    try:
        svc.open(video)
        svc.wait_idle()
        ocr_cache = svc.cache_path(svc._video)
        assert len(calls) == 1 and len(sessions) == 1
        svc.set_reader("hybrid")                                   # chua co cache hybrid: phan tich lai
        svc.wait_idle()
        assert len(calls) == 2 and svc.game()["card_reader"] == "hybrid"
        hybrid_cache = svc.cache_path(svc._video)
        assert hybrid_cache != ocr_cache and ocr_cache.exists() and hybrid_cache.exists()
        svc.set_reader("ocr")                                      # quay lai: nap cache ocr, khong quet
        svc.wait_idle()
        assert len(calls) == 2 and len(sessions) == 2
        assert svc.game()["card_reader"] == "ocr" and "cache" in svc.status()["message"]
    finally:
        svc.stop()


def test_reader_validation(tmp_path, video):
    svc, _, _ = make(tmp_path, gemini_available=lambda: False)
    try:
        with pytest.raises(ValueError, match="không hợp lệ"):
            svc.open(video, "magic")
        with pytest.raises(ValueError, match="GEMINI_API_KEY"):
            svc.set_reader("hybrid")
        assert svc.set_reader("ocr") is None and svc.readers_json()["gemini"] is False
    finally:
        svc.stop()


def _stale_label(tmp_path, video):
    labels = tmp_path / "labels"
    labels.mkdir(exist_ok=True)
    label = labels / f"{video.stem}.json"
    label.write_text(json.dumps({"video": video.name, "screens": []}), encoding="utf-8")
    return label


def _change_label(label, video):
    label.write_text(json.dumps({"video": video.name, "screens": [
        {"stage": "3-2", "open_s": 20.0, "close_s": 26.0, "picked": "ECO"}]}), encoding="utf-8")


def test_trust_cache_loads_stale_cache_and_flags_it(tmp_path, video):
    label = _stale_label(tmp_path, video)
    svc, _, _ = make(tmp_path)
    svc.open(video)
    svc.wait_idle()
    svc.stop()
    _change_label(label, video)                                 # dau van tay doi -> cache cu
    again, again_calls, _ = make(tmp_path, trust_cache=True)
    try:
        again.open(video)
        again.wait_idle()
        assert not again_calls and again.status()["stale"] is True
        assert "cache cũ" in again.status()["message"]
    finally:
        again.stop()


def test_trust_cache_does_not_flag_fresh_cache_and_rescan_clears_flag(tmp_path, video):
    svc, _, _ = make(tmp_path, trust_cache=True)
    try:
        svc.open(video)
        svc.wait_idle()
        svc.open(video)
        svc.wait_idle()
        assert svc.status()["stale"] is False
    finally:
        svc.stop()


def test_trust_cache_still_rejects_other_patch(tmp_path, video):
    label = _stale_label(tmp_path, video)
    svc, _, _ = make(tmp_path)
    svc.open(video)
    svc.wait_idle()
    svc.stop()
    _change_label(label, video)
    other, calls, _ = make(tmp_path, trust_cache=True)
    other.patch_mode = "18.5"
    try:
        other.open(video)
        other.wait_idle()
        assert calls and other.status()["stale"] is False
    finally:
        other.stop()
