"""Anh chup chu hien thi (golden) cua cac man dev - bat bien cua giai doan P0 (plan-reason-phrasing.md).

    python scripts/reason_golden.py            # ghi tests/fixtures/reason_golden.json (doc do tu video)
    python scripts/reason_golden.py --no-items # khong doc do (nhanh, ItemFit trung tinh)

Chay MOI man dev (role development trong split.json, offer CUOI cua man verified co `picked`)
qua `build_view` + `apply_plan` cho tung huong (None / fast9 / fast8 / reroll) va ghi MOI chuoi
hien thi: dong the, dai chung, cau so sanh, ghi chu doi loi, cau trang thai. Dau vao (loi da cam,
do doc tu video) nam ngay trong fixture nen test chay lai khong can video.
Mang khong duoc dung; ScenarioLogger tat de khong ghi file log.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.decision.advisor import Advisor  # noqa: E402
from src.decision.augment_advisor import AugmentChoice  # noqa: E402
from src.eval.playtest_labels import load  # noqa: E402
from src.eval.scenario_logger import ScenarioLogger  # noqa: E402
from src.game_state.models import GameState  # noqa: E402
from src.live.events import AdviceReady  # noqa: E402
from src.replay.viewmodel import apply_plan, build_view  # noqa: E402
from src.utils.settings import Settings  # noqa: E402
from src.vision.augment_reader import CardRead  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "reason_golden.json"
SPLIT = ROOT / "data" / "eval" / "split.json"
PLAYTEST = ROOT / "data" / "eval" / "playtest"
PLAN_KEYS = (None, "fast9", "fast8", "reroll")


def plan_name(key: str | None) -> str:
    return key or "none"


def dev_inputs(items_at=None) -> list[dict[str, Any]]:
    """Dau vao tung man dev: loi da cam, do (da ghep / manh; None = chua doc)."""
    from eval_plan_advice import development_ids  # noqa: PLC0415

    out: list[dict[str, Any]] = []
    for vid in development_ids(SPLIT):
        labels = load(PLAYTEST / f"{vid}.json")
        held: list[str] = []
        for index, screen in enumerate(labels.screens):
            if not (screen.verified and screen.picked and screen.offers):
                if screen.picked:
                    held.append(screen.picked)
                continue
            items = items_at(vid, screen) if items_at else None
            out.append({"video": vid, "index": index, "stage": screen.stage,
                        "held": list(held), "items": items})
            held.append(screen.picked)
    return out


def make_advisor(video: str, cache: dict[str, Advisor]) -> Advisor:
    from eval_plan_advice import data_patch  # noqa: PLC0415

    if video not in cache:
        settings = Settings.load().for_patch(data_patch(SPLIT, video))
        logger = ScenarioLogger(Path(tempfile.gettempdir()) / "reason_golden_unused", enabled=False)
        cache[video] = Advisor(settings=settings, logger=logger)
    return cache[video]


def event_of(advisor: Advisor, spec: dict[str, Any]) -> AdviceReady:
    """Dung `AdviceReady` nhu ReplayWindow/LiveSession: state + bundle + the + cau trang thai."""
    from eval_plan_advice import state_of, with_items  # noqa: PLC0415
    from src.decision.state_effect import explain, measure  # noqa: PLC0415

    labels = load(PLAYTEST / f"{spec['video']}.json")
    screen = labels.screens[spec["index"]]
    state = state_of(screen, spec["held"])
    if spec["items"] is not None:
        with_items(state, *spec["items"])
    offer = screen.offers[-1]
    choices = [AugmentChoice(list(slot), slot=i) for i, slot in enumerate(offer.cards) if slot]
    cards = tuple(CardRead(slot=i, title="", body="", api_names=tuple(slot), confidence=1.0, reason="")
                  for i, slot in enumerate(offer.cards) if slot)
    bundle = advisor.advise(state, choices)
    note = ""
    if bundle.ranking is not None:
        note = explain(measure(advisor.augment_advisor, choices, state), state, bundle.ranking)
    return AdviceReady(t=offer.at_s, stage=screen.stage, bundle=bundle, state=state, cards=cards,
                       rerolls=None, state_note=note)


def surfaces(event: AdviceReady) -> dict[str, Any]:
    """Moi chuoi nguoi choi thay tren mot man, theo huong."""
    strip, verdict, slots = build_view(event)
    out: dict[str, Any] = {"strip": {"shared": list(strip.shared), "econ": strip.econ,
                                     "sources": list(strip.sources), "warnings": list(strip.warnings)},
                           "plans": {}}
    for key in PLAN_KEYS:
        got_slots, got = apply_plan(list(slots), replace(verdict), event, key)
        out["plans"][plan_name(key)] = {
            "action": got.action, "slot": got.slot, "edge": got.edge, "note": got.note,
            "cards": [{"slot": s.slot, "name": s.name, "reasons": list(s.reasons)} for s in got_slots],
        }
    return out


def collect(inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cache: dict[str, Advisor] = {}
    rows = []
    for spec in inputs:
        event = event_of(make_advisor(spec["video"], cache), spec)
        rows.append({**spec, "out": surfaces(event)})
    return rows


def read_items(reader, cap_of):
    from eval_plan_advice import items_before  # noqa: PLC0415

    def items_at(video: str, screen):
        cap = cap_of(video)
        if cap is None:
            return None
        _, completed, parts = items_before(cap, reader, screen.open_s)
        return [completed, parts] if (completed or parts) else None
    return items_at


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-items", action="store_true", help="khong doc do tu video")
    ap.add_argument("--out", default=str(FIXTURE))
    args = ap.parse_args(argv)

    items_at = None
    if not args.no_items:
        import cv2  # noqa: PLC0415

        from eval_plan_advice import VIDEO_DIR  # noqa: PLC0415
        from src.vision.unit_items import UnitItemReader  # noqa: PLC0415

        reader = UnitItemReader(ROOT / "data/item_icons", ROOT / "data/item_templates")
        caps: dict[str, Any] = {}

        def cap_of(video: str):
            if video not in caps:
                path = VIDEO_DIR / f"{video}.mp4"
                caps[video] = cv2.VideoCapture(str(path)) if path.exists() else None
            return caps[video]
        items_at = read_items(reader, cap_of)
    rows = collect(dev_inputs(items_at))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"version": 1, "screens": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {out} ({len(rows)} màn)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
