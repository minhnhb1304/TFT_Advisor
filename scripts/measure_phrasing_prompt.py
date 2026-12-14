"""Do prompt hien hanh (v4) tren mau CO DINH 28 man dev (data/eval/phrasing_sample.json, seed 20261214) va so voi v2.

    python scripts/measure_phrasing_prompt.py <file ket qua .json>     # goi Gemini ~28 lan; 429 -> dung ngay, chay lai de tiep tuc

Mau luu san: moi man (video, stage, huong) + so lieu v2 da do (prompt v2 khong con trong cache sau `--prune`).
Khong ghi data/reason_llm. Man khong con gi de viet lai o v4 (payload rong) bi bo, in ra so luong.
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")

import rewrite_reasons as rr  # noqa: E402
from src.phrasing import client  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

SAMPLE = ROOT / "data" / "eval" / "phrasing_sample.json"


def pct(xs: list[float], q: float) -> str:
    return f"{xs[min(len(xs) - 1, int(q * len(xs)))]:.0f}" if xs else "-"


def stats(rows: list[dict], label: str) -> None:
    n = len(rows)
    if not n:
        return
    first, final = sum(r["first_try"] for r in rows), sum(r["passed"] for r in rows)
    allv = sorted(r["latency_ms"] for r in rows)
    one = sorted(r["latency_ms"] for r in rows if r["calls"] == 1)
    two = sorted(r["latency_ms"] for r in rows if r["calls"] >= 2)
    rule = Counter(v.split()[0] for r in rows for v in r["first_violations"][:1])     # luat dau tien cua moi man
    allrule = Counter(v.split()[0] for r in rows for v in r["first_violations"])
    med = lambda xs: f"{statistics.median(xs):.0f}" if xs else "-"  # noqa: E731
    print(f"{label}: n={n} lan dau {first}/{n}={first / n:.1%} | sau sua {final}/{n}={final / n:.1%}")
    print(f"   luat truot dau tien {dict(sorted(rule.items()))} | moi vi pham {dict(sorted(allrule.items()))}")
    print(f"   tre ms: chung trung vi {med(allv)} p90 {pct(allv, .9)} | 1 lan goi n={len(one)} trung vi {med(one)} "
          f"p90 {pct(one, .9)} | 2 lan goi n={len(two)} trung vi {med(two)} p90 {pct(two, .9)}")


def main() -> int:
    cfg = Settings.load().phrasing
    sample = json.loads(SAMPLE.read_text(encoding="utf-8"))
    wanted = {tuple(v["screen"]): k for k, v in sample.items()}
    gis = {}
    for target in rr.dev_targets():
        for plan_key, gi in rr.inputs_of(target):
            ident = (target[0], target[1], plan_key)
            payload = gi.payload()
            if ident in wanted and (payload["blocks"] or "edge" in payload):
                gis[wanted[ident]] = gi
    keys = [k for k in sample if k in gis]
    print(f"mau {len(sample)} man, con gi de viet lai o {client.PROMPT_VERSION}: {len(keys)}")
    rows2 = [{**sample[k]["v2"]} for k in keys]
    stats(rows2, "v2 (luu san)")
    out_path = Path(sys.argv[1])
    done = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {}
    reph = client.Rephraser(str(cfg["model"]), cfg["fallback_models"])
    for n, k in enumerate(keys, 1):
        if k in done:
            continue
        try:
            res = reph.run(gis[k])
        except Exception as exc:  # noqa: BLE001
            print(f"[{n}] LOI {type(exc).__name__} code={getattr(exc, 'code', None)}: {str(exc)[:200]}")
            print("DUNG, cho quota")
            break
        done[k] = res.to_dict()
        out_path.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
        print(f"[{n}] {'OK' if res.passed else 'FAIL'} {'sua' if res.repaired else ''} {res.latency_ms:.0f}ms")
    if done:
        got = [k for k in keys if k in done]
        stats([{**done[k], "calls": len(done[k]["raw"])} for k in got], f"{client.PROMPT_VERSION} (xong {len(got)})")
        stats([rows2[keys.index(k)] for k in got], "v2 cung tap con")
        print("vi pham dau tien cua tung man truot lan dau:")
        for k in got:
            for v in done[k]["first_violations"][:2]:
                print("  ", v[:170])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
