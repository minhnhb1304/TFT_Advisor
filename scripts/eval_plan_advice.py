"""Goi y theo huong co khop lua chon cua nguoi choi khong? (directional augment)

    python scripts/eval_plan_advice.py                    # moi ban development
    python scripts/eval_plan_advice.py data/eval/playtest/minh_05.json ...

Moi man verified co `picked` va file co `plan.route`: lay offer CUOI (cai nguoi
choi chon tu do), cham hai cach roi so voi `picked`:

  - tat : top-1 cua `rank()`          - dong doi chung, hanh vi hien tai
  - bat : top-1 cua dong huong THAT    - `rank_by_plan()` voi huong cua nhan

Phu (plan-selector.md): "dong y" = ca ba huong F9 / F8 / R cung chon mot the (the hien
`▸Mọi hướng`); khi tach huong, lõi nguoi choi chon co mang dau cua huong THAT khong.

Loi da cam o man truoc di vao state (`state.augments`), nen luat "no suc manh"
duoc do. Moi video cham bang du lieu patch CUA NO (split.json `data_patch`).

Gioi han phai noi khi bao cao: `picked` la lua chon cua MOT nguoi choi, khong
phai dap an dung - day la do khop voi chuyen gia, khong phai do chinh xac. Ban
development chi de chinh; so bao cao lay tu held-out.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.decision.advisor import Advisor  # noqa: E402
from src.decision.augment_advisor import AugmentChoice  # noqa: E402
from src.decision.scoring import PlanSettings  # noqa: E402
from src.eval.playtest_labels import PlaytestLabels, load  # noqa: E402
from src.game_state.models import GameState  # noqa: E402
from src.replay.viewmodel import MARK_PLANS  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

VIDEO_DIR = Path(r"D:\workspace\tft_record")


def state_of(screen, held: list[str]) -> GameState:
    hud = screen.hud or {}
    return GameState(
        gold=int(hud.get("gold") or 0),
        level=int(hud.get("level") or 1),
        hp=int(hud.get("hp") or 100),
        xp=int(hud.get("xp") or 0),
        xp_needed=hud.get("xp_needed"),
        stage=screen.stage,
        streak=int(hud.get("streak") or 0),
        active_traits=dict(screen.traits or {}),
        augments=list(held),
        # Nhan khong ghi do: mac dinh "chua doc", ItemFit trung tinh (khong coi la trang tay).
        unread=tuple(k for k in ("gold", "level", "hp", "xp", "xp_needed") if hud.get(k) is None)
        + ("items",),
    )


def with_items(state: GameState, completed: list[str], parts: list[str]) -> GameState:
    """Ghi do doc tu video vao state; khong thay mon nao thi giu "chua doc"."""
    if completed or parts:
        state.completed_items, state.item_components = list(completed), list(parts)
        state.unread = tuple(k for k in state.unread if k != "items")
    return state


def items_before(cap, reader, t_open: float, lookback: float = 60.0, step: float = 2.0):
    """(t, da ghep, manh) o khung chuan bi gan nhat truoc t_open co it nhat mot mon
    (tren tuong + thanh do chua lap) - giong ItemTracker luc live."""
    import cv2  # noqa: PLC0415

    from src.live.item_tracker import held_items  # noqa: PLC0415
    from src.vision.bench_items import bench_items  # noqa: PLC0415
    from src.vision.unit_items import find_health_bars  # noqa: PLC0415

    t = t_open - 1.0
    while t >= max(0.0, t_open - lookback):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok and not find_health_bars(frame, own=False):
            units = reader.read(frame)
            completed, parts = held_items(units, bench_items(frame, reader))
            if units and (completed or parts):
                return t, completed, parts
        t -= step
    return None, [], []


def development_ids(split_path: Path) -> list[str]:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    return [v["video_id"] for v in split["videos"] if v.get("role") == "development"]


def data_patch(split_path: Path, video_id: str) -> str | None:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    for v in split["videos"]:
        if v["video_id"] == video_id:
            return v.get("data_patch")
    return None


def evaluate(labels: PlaytestLabels, advisor: Advisor, items_at=None) -> list[dict[str, object]]:
    """`items_at(screen) -> (da ghep, manh)`: do doc tu video; None = chua doc."""
    engine = advisor.augment_advisor
    settings = PlanSettings.from_config(engine.config)
    route = (labels.plan or {}).get("route")
    plan = settings.plan_for_route(route)
    rows: list[dict[str, object]] = []
    held: list[str] = []
    for screen in labels.screens:
        if not (screen.verified and screen.picked and screen.offers):
            if screen.picked:
                held.append(screen.picked)
            continue
        choices = [AugmentChoice(list(slot), slot=i) for i, slot in enumerate(screen.offers[-1].cards) if slot]
        state = state_of(screen, held)
        if items_at is not None:
            with_items(state, *items_at(screen))
        off = engine.rank(choices, state).top
        advice = engine.rank_by_plan(choices, state)
        on = advice.top_for(plan.key) if plan else None
        rows.append({
            "stage": screen.stage,
            "picked": screen.picked,
            "off": off.api_name if off else None,
            "on": on,
            "lines": [(line.label, line.entry.api_name, line.warnings)
                      for line in advice.lines],
            "cards": [(c.label, c.entry.api_name) for c in advice.cards],
            "agree": len({advice.top_for(k) for k in MARK_PLANS}) == 1,
        })
        held.append(screen.picked)
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("labels", nargs="*", help="file nhãn; bỏ trống = mọi bản development")
    ap.add_argument("--split", default=str(ROOT / "data/eval/split.json"))
    ap.add_argument("--no-items", action="store_true",
                    help="không đọc đồ từ video (nhanh; ItemFit trung tính)")
    args = ap.parse_args(argv)
    reader = None
    if not args.no_items:
        from src.vision.unit_items import UnitItemReader  # noqa: PLC0415
        reader = UnitItemReader(ROOT / "data/item_icons", ROOT / "data/item_templates")

    split = Path(args.split)
    paths = [Path(p) for p in args.labels] or [
        ROOT / "data/eval/playtest" / f"{vid}.json" for vid in development_ids(split)
    ]
    base_settings = Settings.load()
    total = off_hits = on_hits = main_cover = agree = split_hits = 0
    for path in paths:
        if not path.exists():
            print(f"bỏ qua {path.name}: chưa có nhãn")
            continue
        labels = load(path)
        route = (labels.plan or {}).get("route")
        if not route:
            print(f"bỏ qua {path.name}: chưa có plan.route")
            continue
        advisor = Advisor(settings=base_settings.for_patch(data_patch(split, path.stem)))
        print(f"\n{path.stem} — hướng thật: {route}")
        cap, items_at = None, None
        video = VIDEO_DIR / f"{path.stem}.mp4"
        if reader is not None and video.exists():
            import cv2  # noqa: PLC0415
            cap = cv2.VideoCapture(str(video))
            items_at = lambda screen: items_before(cap, reader, screen.open_s)[1:]  # noqa: E731
        elif reader is not None:
            print(f"  (không có video {video.name}: đồ chưa đọc)")
        rows = evaluate(labels, advisor, items_at)
        if cap is not None:
            cap.release()
        for row in rows:
            total += 1
            off_hits += row["off"] == row["picked"]
            on_hits += row["on"] == row["picked"]
            # Phu: loi nguoi choi chon co nam trong cac dong theo huong / mang nhan the khong.
            main_cover += any(api == row["picked"] for _, api, _ in row["lines"])
            agree += row["agree"]
            # Tach huong: dau huong THAT nam tren the nguoi choi chon (= "bat" tren cac man tach).
            split_hits += not row["agree"] and row["on"] == row["picked"]
            mark = lambda x: "✓" if x == row["picked"] else "✗"  # noqa: E731
            print(f"  {row['stage']}  chọn {row['picked']}  |  tắt {mark(row['off'])} {row['off']}"
                  f"  |  bật {mark(row['on'])} {row['on']}")
            for label, api, warnings in row["lines"]:
                warn = f"  ⚠ {'; '.join(warnings)}" if warnings else ""
                print(f"      {label} → {api}{warn}")
            for label, api in row["cards"]:
                print(f"      thẻ: {label} → {api}")
    if total:
        print(f"\nTop-1 khớp lựa chọn người chơi ({total} màn): "
              f"tắt {off_hits}/{total} · bật {on_hits}/{total}")
        print(f"Lõi đã chọn nằm trong các dòng theo hướng: {main_cover}/{total}")
        print(f"Ba hướng F9/F8/R đồng ý (▸Mọi hướng): {agree}/{total}"
              f" · khi tách hướng, lõi đã chọn mang dấu hướng thật: {split_hits}/{total - agree}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
