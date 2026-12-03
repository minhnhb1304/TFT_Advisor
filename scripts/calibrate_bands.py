"""Hieu chuan nguong dai chenh diem (`close`, `far`) tren ban DEVELOPMENT.

    python scripts/calibrate_bands.py

Chay engine tren man dev (giong eval_plan_advice.py), in phan bo:
  - top1 - top2  : khe giua hai the dau cua tung xep hang theo huong va chung;
  - top1 - picked: the nguoi choi chon thua the goi y bao nhieu (cung xep hang).
De xuat `close` tu khe tu nhien, `far` tu phan vi tren cua top1 - picked.

CHI dev. KHONG chay tren held-out va khong chinh lai sau 2026-12-21 (tuan 12).
"""

from __future__ import annotations

import argparse
from pathlib import Path
import statistics
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from eval_plan_advice import data_patch, development_ids, state_of  # noqa: E402
from src.decision.advisor import Advisor  # noqa: E402
from src.decision.augment_advisor import AugmentChoice  # noqa: E402
from src.eval.playtest_labels import load  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

FAR_PERCENTILE = 0.75


def pct(values: list[float], q: float) -> float:
    s = sorted(values)
    return s[min(len(s) - 1, round(q * (len(s) - 1)))]


def describe(name: str, values: list[float]) -> None:
    if not values:
        print(f"  {name:<14} (không có số liệu)")
        return
    print(f"  {name:<14} n={len(values):<3} min {min(values):.3f}  p25 {pct(values, .25):.3f}  "
          f"med {statistics.median(values):.3f}  p75 {pct(values, .75):.3f}  max {max(values):.3f}")


def collect(paths: list[Path], split: Path):
    base = Settings.load()
    gaps_by_plan: dict[str, list[float]] = {}
    picked_gaps: list[float] = []
    missing: list[str] = []
    for path in paths:
        labels = load(path)
        advisor = Advisor(settings=base.for_patch(data_patch(split, path.stem)))
        engine = advisor.augment_advisor
        held: list[str] = []
        for screen in labels.screens:
            if not (screen.verified and screen.picked and screen.offers):
                if screen.picked:
                    held.append(screen.picked)
                continue
            choices = [AugmentChoice(list(c), slot=i) for i, c in enumerate(screen.offers[-1].cards) if c]
            state = state_of(screen, held)
            rankings = {"chung": engine.rank(choices, state)}
            rankings.update(engine.rank_by_plan(choices, state).rankings)
            for key, ranking in rankings.items():
                totals = {e.api_name: e.total for e in ranking.entries}
                ordered = sorted(totals.values(), reverse=True)
                if len(ordered) >= 2:
                    gaps_by_plan.setdefault(key, []).append(ordered[0] - ordered[1])
                if screen.picked in totals:
                    picked_gaps.append(ordered[0] - totals[screen.picked])
                elif key == "chung":
                    missing.append(f"{path.stem} {screen.stage}: {screen.picked}")
            held.append(screen.picked)
    return gaps_by_plan, picked_gaps, missing


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--split", default=str(ROOT / "data/eval/split.json"))
    args = ap.parse_args(argv)
    split = Path(args.split)
    paths = [ROOT / "data/eval/playtest" / f"{v}.json" for v in development_ids(split)]
    paths = [p for p in paths if p.exists()]

    by_plan, picked_gaps, missing = collect(paths, split)
    print(f"Dev: {len(paths)} video\n\ntop1 − top2")
    for key in ["chung", *sorted(k for k in by_plan if k != "chung")]:
        describe(key, by_plan.get(key, []))
    print("\ntop1 − picked (mọi xếp hạng gộp)")
    describe("tất cả", picked_gaps)
    nonzero = [g for g in picked_gaps if g > 1e-9]
    describe("picked≠top1", nonzero)
    if missing:
        print("\nPicked KHÔNG nằm trong offer cuối (báo riêng, không tính):")
        print("  " + "; ".join(missing))

    small = sorted(g for values in by_plan.values() for g in values if g > 1e-9)
    if small:
        print(f"\n5 khe top1 − top2 nhỏ nhất > 0: {', '.join(f'{g:.3f}' for g in small[:5])}")
    if nonzero:
        print("Phân vị top1 − picked (≠ top1): " + "  ".join(
            f"p{int(q * 100)} {pct(nonzero, q):.3f}" for q in (0.5, 0.6, 0.75, 0.9)))
        print(f"Đề xuất far = p{int(FAR_PERCENTILE * 100)} của top1 − picked (≠ top1) = "
              f"{pct(nonzero, FAR_PERCENTILE):.3f}")
    print("Đề xuất close: khe tự nhiên 0,015–0,022 ⇒ 0.02 (Q1); đối chiếu bảng trên.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
