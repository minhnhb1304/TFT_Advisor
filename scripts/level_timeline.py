"""Do nhip len cap: moi video, moi ~2 s doc stage/level/xp/vang/mau, ra moc len cap theo round.

Du lieu do duoc (khong phai nhan tay) -> data/eval/level_timeline.json, dung de thiet ke
lai bang nhip len cap theo tung huong (tuning.tempo_fit.level_ups).

Hai tang:
  1. doc tho (cham, OCR) -> cache data/eval/level_timeline_cache/<video>.json, chay lai thi tiep tuc.
  2. lam muot (nhanh): stage chi tien, level chi tang va phai giu >= 2 mau lien tiep.

    .venv/Scripts/python.exe scripts/level_timeline.py --videos minh_01 dat_01 --step 2 --jobs 3
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.paths import video_dir  # noqa: E402

SPLIT = ROOT / "data" / "eval" / "split.json"
PLAYTEST = ROOT / "data" / "eval" / "playtest"
CACHE_DIR = ROOT / "data" / "eval" / "level_timeline_cache"
OUT = ROOT / "data" / "eval" / "level_timeline.json"
VIDEO_DIRS = (video_dir(), Path("D:/tft_records"))
FIELDS = ("stage", "level", "xp", "xp_needed", "gold", "hp")
RE_STAGE = re.compile(r"^(\d)-(\d)$")
MIN_HOLD = 2                      # so mau lien tiep de tin mot gia tri moi
LEVEL_RANGE = (1, 10)
TABLE_ROUNDS = ("2-1", "2-5", "3-2", "3-5", "4-1", "4-2", "4-5", "5-1")


def find_video(stem: str) -> Path:
    for d in VIDEO_DIRS:
        if (d / f"{stem}.mp4").is_file():
            return d / f"{stem}.mp4"
    raise SystemExit(f"khong thay video {stem}.mp4 trong {VIDEO_DIRS}")


def stage_key(s: str) -> tuple[int, int]:
    a, b = s.split("-")
    return int(a), int(b)


# --- tang 1: doc tho ---------------------------------------------------------

def read_raw(video_id: str, step: float) -> dict:
    from src.capture.video_source import VideoFrameSource
    from src.vision.hud_reader import HudReader

    cache = CACHE_DIR / f"{video_id}.json"
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        if data.get("step") == step and data.get("complete"):
            return data
    src = VideoFrameSource(find_video(video_id))
    hud = HudReader.load()
    samples: list[list] = []
    t0 = time.time()
    for frame in src.frames(fps=1.0 / step):
        reading = hud.read(frame.image)
        row = [round(frame.t, 2)]
        for f in FIELDS:
            r = reading.find(f)
            row.append(r.value if r is not None else None)
        samples.append(row)
        if len(samples) % 100 == 0:
            print(f"  {video_id}: {len(samples)} mau, t={frame.t:.0f}s, {time.time() - t0:.0f}s", flush=True)
    data = {"video": video_id, "step": step, "fields": ["t", *FIELDS], "samples": samples,
            "duration_s": round(src.duration, 1), "read_seconds": round(time.time() - t0, 1), "complete": True}
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(data), encoding="utf-8")
    return data


# --- tang 2: lam muot --------------------------------------------------------

def _confirmed(values: list, start: int, n: int):
    """Gia tri v neu mau start..start+n-1 deu bang v (khong None)."""
    v = values[start]
    if v is None or start + n > len(values):
        return None
    return v if all(values[start + k] == v for k in range(n)) else None


def smooth(raw: dict) -> dict:
    rows = raw["samples"]
    idx = {f: i + 1 for i, f in enumerate(FIELDS)}
    ts = [r[0] for r in rows]
    col = {f: [r[idx[f]] for r in rows] for f in FIELDS}
    stages = [v if isinstance(v, str) and RE_STAGE.match(v) else None for v in col["stage"]]
    levels = [v if isinstance(v, int) and LEVEL_RANGE[0] <= v <= LEVEL_RANGE[1] else None for v in col["level"]]
    golds = [v if isinstance(v, int) else None for v in col["gold"]]

    # stage: chi tien, can MIN_HOLD mau; mau nao khong du dieu kien thi giu stage cu
    cur_stage: str | None = None
    stage_at: list[str | None] = []
    stage_starts: dict[str, int] = {}
    for i in range(len(rows)):
        v = _confirmed(stages, i, MIN_HOLD)
        if v and (cur_stage is None or stage_key(v) > stage_key(cur_stage)):
            cur_stage = v
            stage_starts.setdefault(v, i)
        stage_at.append(cur_stage)

    # level: chi tang, can MIN_HOLD mau
    cur_level: int | None = None
    level_at: list[int | None] = []
    events = []
    for i in range(len(rows)):
        v = _confirmed(levels, i, MIN_HOLD)
        if v is not None and (cur_level is None or v > cur_level):
            if cur_level is not None:
                before = next((golds[j] for j in range(i - 1, max(-1, i - 6), -1) if golds[j] is not None), None)
                after = next((golds[j] for j in range(i, min(len(rows), i + 4)) if golds[j] is not None), None)
                xp_before = next((col["xp"][j] for j in range(i - 1, max(-1, i - 6), -1)
                                  if isinstance(col["xp"][j], int)), None)
                events.append({"t": ts[i], "stage": stage_at[i], "from": cur_level, "to": v,
                               "gold_before": before, "gold_after": after, "xp_before": xp_before,
                               "jump": v - cur_level > 1})
            cur_level = v
        level_at.append(cur_level)

    round_starts = {}
    for st, i in sorted(stage_starts.items(), key=lambda kv: stage_key(kv[0])):
        gold = next((golds[j] for j in range(i, min(len(rows), i + 4)) if golds[j] is not None), None)
        round_starts[st] = {"t": ts[i], "level": level_at[i], "gold": gold}

    n = len(rows)
    dropped = {f: sum(1 for v in col[f] if v is None) for f in FIELDS}
    dropped["stage_invalid"] = sum(1 for a, b in zip(col["stage"], stages) if a is not None and b is None)
    dropped["level_out_of_range"] = sum(1 for a, b in zip(col["level"], levels) if a is not None and b is None)
    return {"events": events, "round_starts": round_starts,
            "quality": {"samples": n, "unread": dropped,
                        "stage_changes": len(stage_starts), "level_final": cur_level,
                        "level_jumps": sum(e["jump"] for e in events)}}


# --- driver ------------------------------------------------------------------

def load_meta(video_id: str) -> dict:
    d = json.loads((PLAYTEST / f"{video_id}.json").read_text(encoding="utf-8"))
    plan = d.get("plan") or {}
    return {"route": plan.get("route"), "before": plan.get("before"), "since": plan.get("since"),
            "final_placement": d.get("final_placement")}


def process(args: tuple[str, float]) -> dict:
    vid, step = args
    t0 = time.time()
    raw = read_raw(vid, step)
    out = {"video": vid, **load_meta(vid), **smooth(raw)}
    out["quality"]["read_seconds"] = raw.get("read_seconds")
    out["quality"]["wall_seconds"] = round(time.time() - t0, 1)
    return out


def dev_videos() -> list[str]:
    d = json.loads(SPLIT.read_text(encoding="utf-8"))
    return [v["video_id"] for v in d["videos"] if v.get("role") == "development"]


def print_table(results: list[dict]) -> None:
    print(f"\n{'video':8} {'route':14} pl | round reaching level 4..9 (gold after) | level@" + " ".join(TABLE_ROUNDS))
    for r in results:
        reach = {}
        for e in r["events"]:
            for lv in range(e["from"] + 1, e["to"] + 1):
                reach.setdefault(lv, f"{e['stage']}({e['gold_after']})")
        lv_s = " ".join(f"L{lv}:{reach.get(lv, '-')}" for lv in range(4, 10))
        at = " ".join(str((r["round_starts"].get(s) or {}).get("level", "-")) for s in TABLE_ROUNDS)
        route = (f"{r['before']}>" if r["before"] else "") + str(r["route"])
        print(f"{r['video']:8} {route:14} {r['final_placement']} | {lv_s} | {at}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--videos", nargs="*", help="mac dinh: moi video role=development")
    ap.add_argument("--step", type=float, default=2.0, help="giay giua hai mau")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)

    vids = args.videos or dev_videos()
    t0 = time.time()
    jobs = [(v, args.step) for v in vids]
    if args.jobs > 1 and len(jobs) > 1:
        with ProcessPoolExecutor(max_workers=args.jobs) as ex:
            results = list(ex.map(process, jobs))
    else:
        results = [process(j) for j in jobs]
    out = {"step_s": args.step, "min_hold_samples": MIN_HOLD, "videos": results}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print_table(results)
    for r in results:
        q = r["quality"]
        print(f"{r['video']}: {q['samples']} mau, unread={q['unread']}, final level={q['level_final']}, "
              f"jumps={q['level_jumps']}, doc {q['read_seconds']}s")
    print(f"tong {time.time() - t0:.0f}s -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
