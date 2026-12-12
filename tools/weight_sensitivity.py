"""Do nhay cua trong so cong thuc diem tren tap development (2026-12-12).

    .venv\\Scripts\\python tools\\weight_sensitivity.py            # ca ba phan
    .venv\\Scripts\\python tools\\weight_sensitivity.py --no-items # bo doc do tu video (nhanh)

Ba cau hoi, deu chi chay tren dev (held-out KHONG bao gio vao day):
  1. Ablation: dua tung thanh phan ve trung tinh (0.5) -> bao nhieu man doi top-1, doi dung/sai.
  2. Quet item_fit 0..0.40, cac trong so tang 1 con lai co gian theo ti le (tong = 1).
  3. Kiem dinh cheo bo mot van: chon item_fit tot nhat tren 8 van, cham van thu 9.
Chi so: top-1 khop lua chon nguoi choi (hoa chia deu) va ti le xep bet, giong
scripts/eval_plan_advice.py. Doc do tu video mot lan cho moi man roi dung lai.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import eval_plan_advice as E  # noqa: E402
from src.decision.advisor import Advisor  # noqa: E402
from src.decision.scoring.types import ComponentScore  # noqa: E402
from src.eval.advice_metrics import screen_metrics  # noqa: E402
from src.eval.playtest_labels import load  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

TIER1 = ("base", "board_fit", "econ_fit", "item_fit", "tempo_fit")
SPLIT = ROOT / "data/eval/split.json"


def neutralize(engine, name: str | None):
    """Thay `score_one` de thanh phan `name` luon trung tinh (0.5); None = tra lai ban goc."""
    original = type(engine).score_one.__get__(engine)
    if name is None:
        engine.score_one = original
        return

    def score_one(api_name, state):
        total, comps = original(api_name, state)
        comp = comps.get(name)
        if comp is not None:
            total -= engine.config.weight(name) * (comp.score - 0.5)
            comps = {**comps, name: ComponentScore(name, 0.5, "trung tính (ablation)")}
        return total, comps

    engine.score_one = score_one


def load_games(with_items: bool) -> list[dict]:
    games = []
    reader = None
    if with_items:
        from src.vision.unit_items import UnitItemReader  # noqa: PLC0415
        reader = UnitItemReader(ROOT / "data/item_icons", ROOT / "data/item_templates")
    base = Settings.load()
    for vid in E.development_ids(SPLIT):
        path = ROOT / "data/eval/playtest" / f"{vid}.json"
        if not path.exists():
            continue
        labels = load(path)
        if not (labels.plan or {}).get("route"):
            print(f"bỏ qua {vid}: chưa có plan.route")
            continue
        advisor = Advisor(settings=base.for_patch(E.data_patch(SPLIT, vid)))
        items = {}
        video = E.VIDEO_DIR / f"{vid}.mp4"
        if reader is not None and video.exists():
            import cv2  # noqa: PLC0415
            cap = cv2.VideoCapture(str(video))
            for screen in labels.screens:
                items[screen.open_s] = E.items_before(cap, reader, screen.open_s)[1:]
            cap.release()
        games.append({"video": vid, "labels": labels, "advisor": advisor, "items": items})
    return games


def run(games: list[dict]) -> dict[str, list[dict]]:
    """video -> [{stage, top1_off, top1_on, last_off, last_on, top_off, top_on}] voi cau hinh dang dat."""
    out = {}
    for g in games:
        items_at = (lambda s, g=g: g["items"].get(s.open_s, ([], []))) if g["items"] else None
        rows = []
        for row in E.evaluate(g["labels"], g["advisor"], items_at):
            picked, scores = row["picked_card"], row["card_scores"]
            if picked is None or scores["on"] is None:
                continue
            off, on = screen_metrics(scores["off"], picked), screen_metrics(scores["on"], picked)
            rows.append({"stage": row["stage"], "top1_off": off["top1"], "top1_on": on["top1"],
                         "last_off": off["last"], "last_on": on["last"],
                         "top_off": row["off"], "top_on": row["on"]})
        out[g["video"]] = rows
    return out


def total(res: dict[str, list[dict]], key: str, skip: str | None = None) -> float:
    return sum(r[key] for v, rows in res.items() if v != skip for r in rows)


def n_screens(res: dict[str, list[dict]], skip: str | None = None) -> int:
    return sum(len(rows) for v, rows in res.items() if v != skip)


def set_tier1(games: list[dict], weights: dict[str, float]) -> None:
    for g in games:
        g["advisor"].augment_advisor.config.weights.update(weights)


def set_tuning_weight(games: list[dict], block: str, value: float) -> None:
    for g in games:
        g["advisor"].augment_advisor.config.tuning.setdefault(block, {})["weight"] = value


def scaled(base: dict[str, float], item: float) -> dict[str, float]:
    """item_fit = `item`, bon trong so con lai giu ti le voi nhau, tong = 1."""
    rest = {k: v for k, v in base.items() if k != "item_fit"}
    s = sum(rest.values())
    return {**{k: v * (1 - item) / s for k, v in rest.items()}, "item_fit": item}


def flips(ref: dict, alt: dict, key: str) -> tuple[int, float]:
    """(so man doi top-1, thay doi top-1 rong) giua hai lan chay."""
    tkey = "top_" + key.split("_")[1]
    changed = sum(1 for v in ref for a, b in zip(ref[v], alt[v]) if a[tkey] != b[tkey])
    return changed, total(alt, key) - total(ref, key)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-items", action="store_true", help="không đọc đồ từ video")
    ap.add_argument("--step", type=float, default=0.05)
    ap.add_argument("--max-item", type=float, default=0.40)
    args = ap.parse_args(argv)

    games = load_games(not args.no_items)
    base_w = {k: games[0]["advisor"].augment_advisor.config.weight(k) for k in TIER1}
    ref = run(games)
    n = n_screens(ref)
    print(f"\nDev: {len(games)} ván, {n} màn. Trọng số hiện tại: {base_w}")
    print(f"Hiện tại: top-1 tắt {total(ref, 'top1_off'):.1f}/{n} · bật {total(ref, 'top1_on'):.1f}/{n}"
          f" · xếp bét bật {total(ref, 'last_on'):.1f}/{n}")

    print("\n== 1. Ablation: đưa một thành phần về trung tính ==")
    print(f"{'thành phần':<12} {'tắt: đổi top-1':>15} {'Δ top-1 tắt':>12} {'bật: đổi top-1':>15} {'Δ top-1 bật':>12}")
    for name in TIER1:
        for g in games:
            neutralize(g["advisor"].augment_advisor, name)
        alt = run(games)
        for g in games:
            neutralize(g["advisor"].augment_advisor, None)
        c_off, d_off = flips(ref, alt, "top1_off")
        c_on, d_on = flips(ref, alt, "top1_on")
        print(f"{name:<12} {c_off:>15} {d_off:>+12.1f} {c_on:>15} {d_on:>+12.1f}")
    for block in ("plan_fit", "core_fit"):
        keep = games[0]["advisor"].augment_advisor.config.tuning.get(block, {}).get("weight")
        set_tuning_weight(games, block, 0.0)
        alt = run(games)
        set_tuning_weight(games, block, keep)
        c_on, d_on = flips(ref, alt, "top1_on")
        print(f"{block:<12} {'—':>15} {'—':>12} {c_on:>15} {d_on:>+12.1f}")

    print("\n== 2. Quét item_fit (4 trọng số còn lại co giãn theo tỉ lệ) ==")
    grid = [round(i * args.step, 4) for i in range(int(round(args.max_item / args.step)) + 1)]
    sweep = {}
    for w in grid:
        set_tier1(games, scaled(base_w, w))
        sweep[w] = run(games)
        res = sweep[w]
        print(f"item_fit={w:.2f}  top-1 tắt {total(res, 'top1_off'):5.1f}/{n} · bật {total(res, 'top1_on'):5.1f}/{n}"
              f" · xếp bét bật {total(res, 'last_on'):4.1f}/{n}"
              + ("   ← hiện tại" if abs(w - base_w["item_fit"]) < 1e-9 else ""))
    set_tier1(games, base_w)

    print("\n== 3. Kiểm định chéo bỏ một ván (chọn item_fit theo top-1 bật trên 8 ván) ==")
    held_sum = in_sum = 0.0
    for g in games:
        vid = g["video"]

        def key(w, vid=vid):
            # Bang nhau: chon gan trong so hien tai (tien nghiem) - khong thuong cho viec doi.
            return (total(sweep[w], "top1_on", skip=vid), -abs(w - base_w["item_fit"]))
        best = max(grid, key=key)
        held = total({vid: sweep[best][vid]}, "top1_on")
        cur = total({vid: sweep[base_w["item_fit"]][vid]}, "top1_on") if base_w["item_fit"] in sweep else float("nan")
        held_sum += held
        in_sum += cur
        print(f"bỏ {vid:<8} → chọn item_fit={best:.2f} · ván bỏ ra: {held:.1f}/{len(sweep[best][vid])}"
              f" (trọng số hiện tại: {cur:.1f})")
    print(f"Tổng trên ván bỏ ra: chọn theo 8 ván {held_sum:.1f}/{n} · giữ trọng số hiện tại {in_sum:.1f}/{n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
