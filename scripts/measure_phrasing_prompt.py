"""So v2 (cache co san, khong goi mang) voi prompt hien hanh tren mau CO DINH (seed 20261214) cac man dev.

    python scripts/measure_phrasing_prompt.py <file ket qua .json>     # goi Gemini ~N lan; 429 -> dung ngay, chay lai de tiep tuc

Chi lay muc v2 dung duoc lai tu dev_targets() (dau vao that); khong ghi data/reason_llm.
"""
import json, random, statistics, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.stdout.reconfigure(encoding="utf-8")
import rewrite_reasons as rr
from src.phrasing import cache, client, gate
from src.utils.settings import Settings
SEED, N = 20261214, 40     # mau <= N: chi co muc dev dung lai duoc
cfg = Settings.load().phrasing; model = cfg["model"]
# GateInput that cho moi khoa v2
gis = {}
for t in rr.dev_targets():
    for pk, gi in rr.inputs_of(t, int(cfg["max_line_chars"])):
        p = gi.payload()
        if p["blocks"] or "edge" in p:
            gis[cache.cache_key(p, "v2", model)] = (t[0], gi)
v2 = {}
for v in {x[0] for x in gis.values()}:
    for k, e in cache.load(v).items():
        if k in gis and e.get("prompt_version") == "v2": v2[k] = e
keys = sorted(v2); print("v2 co gi:", len(v2), "/ cache", sum(len(cache.load(v)) for v in {x[0] for x in gis.values()}))
random.Random(SEED).shuffle(keys); sample = keys[:N]
def stats(rows, label):
    n = len(rows); f = sum(r["first_try"] for r in rows); p = sum(r["passed"] for r in rows)
    one = sorted(r["latency_ms"] for r in rows if len(r["raw"]) == 1); two = sorted(r["latency_ms"] for r in rows if len(r["raw"]) >= 2)
    allv = sorted(r["latency_ms"] for r in rows)
    pct = lambda xs, q: f"{xs[min(len(xs)-1, int(q*len(xs)))]:.0f}" if xs else "-"
    rule = Counter(v.split()[0] for r in rows for v in r["first_violations"])
    print(f"{label}: n={n} first-try {f}/{n}={f/n:.1%} after-repair {p}/{n}={p/n:.1%} | rules {dict(sorted(rule.items()))}")
    print(f"   latency all med {statistics.median(allv):.0f} p90 {pct(allv,.9)} | 1-call n={len(one)} med {statistics.median(one) if one else '-'} p90 {pct(one,.9)} | 2-call n={len(two)} med {statistics.median(two) if two else '-'} p90 {pct(two,.9)}")
rows2 = [v2[k] for k in sample]
stats(rows2, "v2 (cong cu, luu san)")
# v2 raw[0] cham lai bang cong moi (G8 long hon)
re2 = []
for k in sample:
    e = v2[k]; out, found = client.Rephraser(model)._check(e["raw"][0], gis[k][1])
    re2.append({"first_try": not found, "passed": e["passed"], "latency_ms": e["latency_ms"], "raw": e["raw"], "first_violations": [str(x) for x in found]})
stats(re2, "v2 lan dau cham lai bang cong moi (G8 moi)")
out_path = Path(sys.argv[1]); done = {}
if out_path.exists(): done = json.loads(out_path.read_text(encoding="utf-8"))
reph = client.Rephraser(model, cfg["fallback_models"])
for n, k in enumerate(sample, 1):
    if k in done: continue
    try: res = reph.run(gis[k][1])
    except Exception as exc:
        print(f"[{n}] LOI {type(exc).__name__} code={getattr(exc,'code',None)}: {str(exc)[:200]}"); print("DUNG, cho quota"); break
    done[k] = res.to_dict(); out_path.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
    print(f"[{n}] {'OK' if res.passed else 'FAIL'} {'sua' if res.repaired else ''} {res.latency_ms:.0f}ms")
if done:
    stats([done[k] for k in sample if k in done], f"v3 (n done={len(done)})")
    stats([v2[k] | {} for k in sample if k in done], "v2 cung tap con")
    print("v3 first violations sample:"); [print("  ", v[:150]) for k in sample if k in done for v in done[k]["first_violations"][:2]]
