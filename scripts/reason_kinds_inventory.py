"""Bao nhieu dong ly do hien thi da co kind (P0, plan-reason-phrasing.md)?

    python scripts/reason_kinds_inventory.py            # tren man dev (dau vao lay tu tests/fixtures/reason_golden.json)
    python scripts/reason_kinds_inventory.py --examples 2

Chay moi man dev qua `build_view` + `apply_plan` (None / fast9 / fast8 / reroll), tra moi dong
hien thi ve y cua no (`ideas.lookup*`) va bao theo tung be mat: ti le dong co kind / `raw`,
roi bang kind (so lan, vi du). Muc tieu >= 95% dong co kind. `econ` = loi khuyen kinh te cua
rules_engine tren thanh trang thai (tinh vao muc tieu).
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import reason_golden  # noqa: E402
from src.decision import ideas  # noqa: E402
from src.replay.review import _ranking  # noqa: E402
from src.replay.viewmodel import apply_plan, build_view  # noqa: E402

SURFACES = ("card", "shared", "edge", "note", "econ")
TARGET = 0.95


def entries_of(event: Any, plan_key: str | None) -> dict[str, Any]:
    ranking, _ = _ranking(getattr(event, "bundle", None), plan_key)
    return {e.api_name: e for e in getattr(ranking, "entries", None) or []}


def resolve_all(event: Any):
    """(be mat, huong, chu hien thi, Line cua y) cho moi chuoi nguoi choi thay tren mot man."""
    strip, verdict, slots = build_view(event)
    note_part = event.state_note
    for line in strip.shared:
        found = (ideas.chunks(note_part)[0] if line == note_part and isinstance(note_part, ideas.Part)
                 else ideas.lookup_any(entries_of(event, None).values(), line))
        yield "shared", "none", line, found
    for key in reason_golden.PLAN_KEYS:
        name = reason_golden.plan_name(key)
        got_slots, got = apply_plan(list(slots), verdict, event, key)
        entries = entries_of(event, key)
        for s in got_slots:
            for text in s.reasons:
                yield "card", name, text, ideas.lookup(entries.get(s.api_name), text)
        if got.edge:
            yield "edge", name, got.edge, (got.edge if isinstance(got.edge, ideas.Line)
                                           else ideas.lookup_any([], got.edge))
        if got.note:
            # Chon huong thi ghi chu DOI/CHON lay tu loi khuyen cua huong do (audit-scoring cau 10).
            advice = (getattr(event.bundle, "reroll_by_plan", None) or {}).get(key) or getattr(event.bundle, "reroll", None)
            yield "note", name, got.note, ideas.lookup_note(advice, got.note)
    for found in ideas.chunks(strip.econ):
        yield "econ", "none", str(found), found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixture", default=str(reason_golden.FIXTURE))
    ap.add_argument("--examples", type=int, default=1, help="vi du moi kind")
    args = ap.parse_args(argv)

    fixture = json.loads(Path(args.fixture).read_text(encoding="utf-8"))
    inputs = [{k: v for k, v in row.items() if k != "out"} for row in fixture["screens"]]
    cache: dict[str, Any] = {}
    total: Counter[str] = Counter()
    raw: Counter[str] = Counter()
    kinds: Counter[tuple[str, str]] = Counter()
    examples: dict[str, list[str]] = defaultdict(list)
    raw_examples: dict[str, Counter[str]] = defaultdict(Counter)
    for spec in inputs:
        event = reason_golden.event_of(reason_golden.make_advisor(spec["video"], cache), spec)
        for surface, plan, text, found in resolve_all(event):
            total[surface] += 1
            if ideas.RAW in found.kinds:
                raw[surface] += 1
                raw_examples[surface][text] += 1
            for part in found.parts:
                kinds[(surface, part.kind)] += 1
                if len(examples[part.kind]) < args.examples and str(part) not in examples[part.kind]:
                    examples[part.kind].append(str(part))

    print(f"{len(inputs)} màn dev × {len(reason_golden.PLAN_KEYS)} hướng\n")
    print(f"{'bề mặt':<8}{'dòng':>7}{'có kind':>9}{'raw':>6}{'tỉ lệ':>8}")
    scored = [s for s in SURFACES]
    for surface in SURFACES:
        n = total[surface]
        ok = n - raw[surface]
        print(f"{surface:<8}{n:>7}{ok:>9}{raw[surface]:>6}{(ok / n if n else 1):>8.1%}")
    n_all = sum(total[s] for s in scored)
    ok_all = n_all - sum(raw[s] for s in scored)
    share = ok_all / n_all if n_all else 1.0
    print(f"{'tổng':<8}{n_all:>7}{ok_all:>9}{n_all - ok_all:>6}{share:>8.1%}  (mục tiêu ≥ {TARGET:.0%})")

    by_kind: dict[str, int] = defaultdict(int)
    for (_, kind), n in kinds.items():
        by_kind[kind] += n
    real = {k: n for k, n in by_kind.items() if k != ideas.RAW}
    print(f"\n{len(real)} kind (không tính raw):")
    for kind, n in sorted(real.items(), key=lambda kv: (-kv[1], kv[0])):
        surf = ",".join(sorted({s for (s, k) in kinds if k == kind}))
        print(f"  {kind:<26}{n:>5}  [{surf}]  {' | '.join(examples[kind])[:110]}")
    for surface in SURFACES:
        if raw_examples[surface]:
            print(f"\nraw — {surface}:")
            for text, n in raw_examples[surface].most_common(8):
                print(f"  {n:>3}× {text[:120]}")
    return 0 if share >= TARGET else 1


if __name__ == "__main__":
    raise SystemExit(main())
