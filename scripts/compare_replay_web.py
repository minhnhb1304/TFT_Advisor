"""Doi chieu replay web voi replay PyQt tren cung su kien (docs/replay-web/verification.md, W5).

Chay that `ReplayService` (quet + phan tich ca van, cache tam) voi session that boc them bo ghi;
moi su kien `screen_events` tra ra duoc phat lai vao logic cua so PyQt (`ReplayWindow._record_advice`,
`_feed_held`, `_on_batch_done`) roi dung VM nhu `ReplayWindow._present`. So tung man: o goi y,
dai, o / loi ban chon, o ket luan, delta, diem 3 cot.

Video held-out: chi in dau khop (=), khong in dai / ban chon (khong lo so held-out truoc 12-21).

    .venv\\Scripts\\python scripts\\compare_replay_web.py minh_11 minh_14 dat_01 [--card-reader ocr]
"""

from __future__ import annotations

import argparse
import math
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.eval.dataset_split import data_patch_for  # noqa: E402
from src.live.events import AdviceReady  # noqa: E402
from src.replay.batch import BATCH_LEAD_S, BATCH_TAIL_S  # noqa: E402
from src.replay.choice_source import ChoiceSource  # noqa: E402
from src.replay.review import GameReviewVM  # noqa: E402
from src.replay.viewmodel import build_view, with_plan_totals  # noqa: E402
from src.replay.window import ReplayWindow  # noqa: E402 - chi lay ham, khong tao cua so
from src.replay_web.service import VIDEO_DIRS, ReplayService, _rarity_of  # noqa: E402

HELD_OUT_SPLIT = ROOT / "data" / "eval" / "split.json"


class Recorder:
    """Boc session that: ghi moi su kien co nghia ma `screen_events` se tra ra (cung loc)."""

    def __init__(self, session: Any) -> None:
        self._s = session
        self.events: list[Any] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self._s, name)

    def step(self, frame: Any) -> Any:
        event = self._s.step(frame)
        if isinstance(event, AdviceReady) or getattr(event, "state", None) is not None:
            self.events.append(event)
        return event


class PyQtShim:
    """Phan "ban chon / tong ket" cua ReplayWindow, khong widget: goi thang ham cua lop."""

    _record_advice = ReplayWindow._record_advice
    _record_choice = ReplayWindow._record_choice
    _feed_held = ReplayWindow._feed_held
    _judge = ReplayWindow._judge
    _marker_index_for = ReplayWindow._marker_index_for

    def __init__(self, video: Path, markers: list) -> None:
        self.choices = ChoiceSource.for_video(video)
        self.review = GameReviewVM()
        self.markers = markers
        self._screen_events: dict = {}
        self._held_seen: set = set()
        self._full_events: dict = {}
        self._full_choices: dict = {}
        self.guess_mode = False
        self._shown_stage = ""

    def _refresh_review(self) -> None:
        pass

    def batch_event(self, index: int, event: Any) -> None:     # = ReplayWindow._on_batch_event (bo chu UI)
        if isinstance(event, AdviceReady):
            self._full_events[index] = event
            self._record_advice(event)
        else:
            self._feed_held(event.state)

    def batch_done(self) -> None:                              # = ReplayWindow._on_batch_done (phan chot)
        for index, event in self._full_events.items():
            choice = self.review.choices.get(event.stage)
            if choice is not None:
                self._full_choices[index] = choice

    def present(self, index: int, rarity_of: Any) -> dict | None:
        """Nhu `ReplayWindow._present` (cot + ket luan) tren moc cuoi cua man."""
        event = self._full_events.get(index)
        if event is None:
            return None
        choice = self._full_choices.get(index) or self.review.choices.get(event.stage)
        _strip, verdict, slots = build_view(event, rarity_of=rarity_of)
        suggested = choice.suggested_slot if choice else None
        if choice is not None:
            slots = with_plan_totals(slots, event, choice.plan_key)
            if verdict.action == "CHỌN" and verdict.slot == suggested:
                top = sorted((s.score for s in slots if s.score is not None), reverse=True)
                if len(top) >= 2:
                    verdict = replace(verdict, delta=top[0] - top[1])
        return {"t": event.t, "suggested": suggested, "band": choice.band.key if choice and choice.band else None,
                "picked_slot": choice.picked_slot if choice else None, "action": verdict.action,
                "vslot": verdict.slot, "delta": verdict.delta,
                "scores": [s.score for s in sorted(slots, key=lambda s: s.slot)]}


def web_view(screen: dict) -> dict | None:
    if not screen["events"]:
        return None
    last, choice = screen["events"][-1], screen["choice"] or {}
    return {"t": last["t"], "suggested": choice.get("suggested_slot"),
            "band": (screen["band"] or {}).get("key"), "picked_slot": choice.get("picked_slot"),
            "action": last["verdict"]["action"], "vslot": last["verdict"]["slot"],
            "delta": last["verdict"]["delta"], "scores": [s["score"] for s in last["slots"]]}


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        return a is not None and b is not None and math.isclose(a, b, abs_tol=1e-6)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _fmt(value: Any) -> str:
    return f"{value:+.3f}" if isinstance(value, float) else str(value)


def held_out() -> set[str]:
    import json

    try:
        data = json.loads(HELD_OUT_SPLIT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    return {v["video_id"] for v in data.get("videos", []) if v.get("role") != "development"}


def find_video(stem: str) -> Path:
    for d in VIDEO_DIRS:
        if (d / f"{stem}.mp4").is_file():
            return d / f"{stem}.mp4"
    raise SystemExit(f"không thấy video {stem}.mp4 trong {VIDEO_DIRS}")


def compare(stem: str, card_reader: str, hidden: bool) -> tuple[int, int]:
    video = find_video(stem)
    recorders: list[Recorder] = []
    with tempfile.TemporaryDirectory() as cache:
        svc = ReplayService(card_reader=card_reader, cache_dir=cache)
        real = svc._session_factory

        def factory(path: str, patch: str | None) -> Any:
            recorders.append(Recorder(real(path, patch)))
            return recorders[-1]

        svc._session_factory = factory
        start = time.time()
        try:
            svc.open(video)
            while svc.status()["phase"] in ("scanning", "analyzing"):
                time.sleep(1.0)
            game = svc.game()
            status = svc.status()
            rarity_of = _rarity_of(recorders[0]._s) if recorders else (lambda _a: None)
        finally:
            svc.stop()
    if status["phase"] != "ready" or game is None:
        raise SystemExit(f"{stem}: service dừng ở {status}")
    markers = list(svc._markers)
    shim = PyQtShim(video, markers)
    for event in recorders[0].events:
        index = next((i for i, m in enumerate(markers)
                      if m.open_s - BATCH_LEAD_S - 0.5 <= event.t <= m.close_s + BATCH_TAIL_S + 0.5), None)
        if index is not None:
            shim.batch_event(index, event)
    shim.batch_done()
    print(f"\n{stem} ({data_patch_for(stem)}, {card_reader}, {time.time() - start:.0f}s, "
          f"{len(markers)} màn){' · held-out: chỉ in dấu khớp' if hidden else ''}")
    fields = ("suggested", "band", "picked_slot", "action", "vslot", "delta", "scores")
    print("| màn | " + " | ".join(fields) + " | picked (api) |")
    print("|---|" + "---|" * (len(fields) + 1))
    ok = 0
    for i, screen in enumerate(game["screens"]):
        q, w = shim.present(i, rarity_of), web_view(screen)
        pyqt_pick = shim.choices.pick_for(q["t"], screen["stage"]) if q else None
        cells = []
        good = q is not None and w is not None
        for f in fields:
            same = good and _same(q[f], w[f])
            good = good and same
            if hidden or f == "scores":
                cells.append("=" if same else "≠")
            else:
                cells.append(_fmt(w[f] if w else "-") + ("" if same else f" ≠ {_fmt(q[f] if q else '-')}"))
        api_same = (pyqt_pick.api_name if pyqt_pick else None) == screen["picked"]
        good = good and api_same
        cells.append("=" if hidden and api_same else ("≠" if not api_same else str(screen["picked"])))
        ok += good
        print(f"| {screen['stage'] or screen['label']} | " + " | ".join(cells) + " |")
    return ok, len(game["screens"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("videos", nargs="*", default=["minh_11", "minh_14", "dat_01"])
    ap.add_argument("--card-reader", default="ocr", choices=("ocr", "gemini", "hybrid"))
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    hidden = held_out()
    total_ok = total = 0
    for stem in args.videos:
        ok, n = compare(stem, args.card_reader, stem in hidden)
        total_ok, total = total_ok + ok, total + n
    print(f"\nKhớp PyQt: {total_ok}/{total} màn")
    return 0 if total_ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
