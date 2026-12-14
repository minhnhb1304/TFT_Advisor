"""Gemini dien dat lai cau ly do -> `data/reason_llm/<video>.json` (tang 2). CHO DUY NHAT goi mang cua phrasing.

    python scripts/rewrite_reasons.py --dev                  # chay thu: dem muc con thieu cache, KHONG goi mang
    python scripts/rewrite_reasons.py --dev --fill           # goi Gemini cho muc con thieu (tiep tuc duoc)
    python scripts/rewrite_reasons.py --video minh_07 --fill # phan tich video that qua ReplayService (cung cau cua web)
    python scripts/rewrite_reasons.py --dev --fill --force   # goi lai ca muc da co
    python scripts/rewrite_reasons.py --video minh_07 --events all --fill --prune   # moi moc; bo muc cache khong con dung
    python scripts/rewrite_reasons.py --video minh_07 --events all --stage 2-1 --fill   # chi man 2-1 (de thu / chup man hinh)

Moi man x moi huong (Moi huong / F9 / F8 / Reroll): dung `GateInput` nhu replay web -> payload -> Gemini ->
cong kiem -> sua 1 lan -> ghi cache. Cau truc v4: 1 cau boi canh + 1 cau moi the + duoi so sanh. `--dev` dung dau vao da cap dong trong tests/fixtures/reason_golden.json
(loi da cam + do tu video, moc cuoi cua man); `--video` lay moc that cua video (`--events all`: moi moc).
Khoa cache = sha1(payload + prompt_version + model): khong doi chu mau thi khong ton goi them.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.phrasing import cache  # noqa: E402
from src.phrasing.client import PROMPT_VERSION, Rephraser  # noqa: E402
from src.phrasing.inputs import build_input  # noqa: E402
from src.replay.viewmodel import apply_plan, build_view  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

PLAN_KEYS = (None, "fast9", "fast8", "reroll")
Target = tuple[str, str, Any, Any]          # (video, man, event, rarity_of)


def dev_targets() -> list[Target]:
    import reason_golden  # noqa: PLC0415

    rows = json.loads(reason_golden.FIXTURE.read_text(encoding="utf-8"))["screens"]
    advisors: dict = {}
    return [(r["video"], r["stage"], reason_golden.event_of(reason_golden.make_advisor(r["video"], advisors),
                                                            {k: v for k, v in r.items() if k != "out"}), None)
            for r in rows]


def video_targets(video: str, every_event: bool) -> list[Target]:
    """Phan tich video bang ReplayService va giu cac moc that (cache dia tam thoi, khong dung `.cache/replay_web`)."""
    from src.replay_web import service as svc_mod  # noqa: PLC0415

    class Capture(svc_mod.ReplayService):
        captured: dict[int, tuple[list[Any], Any]] = {}

        def _publish(self, gen, i, events, choices, held, rarity_of, status):
            self.captured[i] = (list(events), rarity_of)
            super()._publish(gen, i, events, choices, held, rarity_of, status)

    path = next((d / f"{video}.mp4" for d in svc_mod.VIDEO_DIRS if (d / f"{video}.mp4").is_file()), None)
    if path is None:
        raise SystemExit(f"không thấy video {video}.mp4")
    svc = Capture(cache_dir=tempfile.mkdtemp(prefix="rewrite_reasons_"))
    svc.open(path)
    time.sleep(1.0)
    while svc.status()["phase"] in ("scanning", "analyzing"):
        time.sleep(1.0)
    svc.stop()
    out: list[Target] = []
    for i in sorted(svc.captured):
        events, rarity_of = svc.captured[i]
        for event in (events if every_event else events[-1:]):
            out.append((video, str(getattr(event, "stage", i)), event, rarity_of))
    return out


def inputs_of(target: Target):
    """Moi huong -> (key huong, GateInput) nhu `serialize.plan_views`."""
    _, _, event, rarity_of = target
    for key in PLAN_KEYS:
        strip, verdict, slots = build_view(event, rarity_of=rarity_of)
        slots, verdict = apply_plan(slots, verdict, event, key)
        yield key, build_input(event, strip, verdict, slots, key)


def run_with_backoff(rephraser: Rephraser, gi, tries: int = 4, wait_s: float = 25.0):
    """Han muc theo phut (429 o ca hai model): doi roi thu lai, loi khac nem ra ngay."""
    for attempt in range(tries):
        try:
            return rephraser.run(gi)
        except Exception as exc:  # noqa: BLE001
            if getattr(exc, "code", None) != 429 or attempt + 1 == tries or "PerDay" in str(exc):
                raise                                  # het han muc NGAY: doi qua ngay moi, khong the cho
            print(f"  429 het han muc, doi {wait_s:.0f}s (lan {attempt + 1}/{tries - 1})")
            time.sleep(wait_s)


def summarize(done: list[dict[str, Any]]) -> None:
    n = len(done)
    if not n:
        return
    lat = sorted(d["latency_ms"] for d in done)
    first, final = sum(d["first_try"] for d in done), sum(d["passed"] for d in done)
    print(f"\n== {n} lan goi ==")
    print(f"qua cong lan dau: {first}/{n} = {first / n:.1%} | sau sua: {final}/{n} = {final / n:.1%} | "
          f"da sua: {sum(d['repaired'] for d in done)}")
    print(f"tre ms: trung vi {statistics.median(lat):.0f}, p90 {lat[min(n - 1, int(0.9 * n))]:.0f}, max {lat[-1]:.0f}")
    total = first_ok = final_ok = 0
    by_rule: Counter = Counter()
    by_kind: Counter = Counter()
    for d in done:
        for b in d["blocks_total"]:
            total += 1
            first_ok += b not in d["first_failed"]
            final_ok += b not in d["failed"]
        for v in d["first_violations"]:
            rule, where = v.split()[0], v.split()[1].rstrip(":")
            by_rule[rule] += 1
            for kind in set(d["kinds"].get(where, [])):
                by_kind[(rule, kind)] += 1
    print(f"theo khoi: lan dau {first_ok}/{total} | sau sua {final_ok}/{total}")
    print("vi pham lan dau theo luat:", dict(by_rule.most_common()))
    print("vi pham lan dau theo (luat, kind):", by_kind.most_common(12))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--video")
    group.add_argument("--dev", action="store_true")
    ap.add_argument("--fill", action="store_true", help="goi Gemini cho muc con thieu")
    ap.add_argument("--force", action="store_true", help="goi lai ca muc da co (kem --fill)")
    ap.add_argument("--prune", action="store_true", help="bo muc cache cua video nay khong con payload nao tro toi")
    ap.add_argument("--events", choices=("last", "all"), default="last", help="--video: moc cuoi man / moi moc")
    ap.add_argument("--stage", help="chi man nay (vd 2-1); khong dung chung --prune")
    args = ap.parse_args(argv)

    cfg = Settings.load().phrasing
    model = str(cfg["model"])
    rephraser = Rephraser(model, cfg["fallback_models"])
    targets = dev_targets() if args.dev else video_targets(args.video, args.events == "all")
    if args.stage:
        if args.prune:
            raise SystemExit("--stage chi la mot phan cua video: khong dung chung --prune")
        targets = [t for t in targets if t[1] == args.stage]
    todo: dict[str, tuple[str, dict, Any, str, str]] = {}      # key -> (video, payload, gate_input, man, huong)
    have = empty = 0
    entries: dict[str, dict] = {}
    wanted: dict[str, set[str]] = {}                 # video -> khoa cache con duoc dung
    for target in targets:
        video = target[0]
        entries.setdefault(video, dict(cache.load(video)))
        for plan_key, gi in inputs_of(target):
            payload = gi.payload()
            if not payload["blocks"] and "edge" not in payload:
                empty += 1
                continue
            key = cache.cache_key(payload, PROMPT_VERSION, model)
            wanted.setdefault(video, set()).add(key)
            if key in entries[video] and not args.force:
                have += 1
            else:
                todo.setdefault(key, (video, payload, gi, target[1], plan_key or "all"))
    print(f"{len(targets)} man | co san {have} | can goi {len(todo)} | khong co gi de viet lai {empty} | model {model}")
    stale = {v: [k for k in ents if k not in wanted.get(v, set())] for v, ents in entries.items()}
    if args.prune:
        print(f"muc khong con dung: {sum(map(len, stale.values()))} {'(se bo)' if args.fill else '(them --fill de bo)'}")
    if not args.fill:
        print("(chay thu: them --fill de goi Gemini)")
        return 0

    done: list[dict[str, Any]] = []
    errors = 0
    for n, (key, (video, payload, gi, stage, plan)) in enumerate(todo.items(), 1):
        try:
            res = run_with_backoff(rephraser, gi)
        except Exception as exc:  # noqa: BLE001 - loi mang / quota: ghi nhan, di tiep
            errors += 1
            print(f"[{n}/{len(todo)}] {video} {stage} {plan}: LOI {type(exc).__name__}: {str(exc)[:120]}")
            if errors >= 5 or "PerDay" in str(exc):
                print("dung (het han muc / 5 loi lien tiep); da luu cac muc xong, chay lai --fill de lap not.")
                break
            continue
        errors = 0
        kinds = {k: sorted({i.kind for i in b.sendable}) for k, b in gi.blocks.items()}
        kinds["edge"] = sorted({i.kind for i in gi.edge.ideas}) if gi.edge else []
        entry = {**res.to_dict(), "model": model, "prompt_version": PROMPT_VERSION, "video": video, "stage": stage,
                 "plan": plan, "payload": payload, "kinds": kinds,
                 "blocks_total": list(payload["blocks"]) + (["edge"] if "edge" in payload else [])}
        entries[video][key] = entry
        done.append(entry)
        print(f"[{n}/{len(todo)}] {video} {stage} {plan}: {'OK' if res.passed else 'FAIL'}"
              f"{' (sua)' if res.repaired else ''} {res.latency_ms:.0f}ms truot={','.join(res.failed) or '-'}")
        if n % 10 == 0:
            cache.save(video, entries[video])
    for video, ents in entries.items():
        if args.prune:
            for k in stale[video]:
                ents.pop(k, None)
        if args.prune or any(d["video"] == video for d in done):
            cache.save(video, ents)
    summarize(done)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
