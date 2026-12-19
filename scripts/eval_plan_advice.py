"""Goi y theo huong co khop lua chon cua nguoi choi khong? (directional augment)

    python scripts/eval_plan_advice.py                    # moi ban development
    python scripts/eval_plan_advice.py data/eval/playtest/minh_05.json ...
    python scripts/eval_plan_advice.py --heldout [--group A B C] --freeze-ok   # MOT lan, sau 2026-12-21

Moi man verified co `picked` va file co `plan.route`: lay offer CUOI (cai nguoi
choi chon tu do), cham hai cach roi so voi `picked`:

  - tat : top-1 cua `rank()`          - dong doi chung, hanh vi hien tai
  - bat : top-1 cua dong huong THAT    - `rank_by_plan()` voi huong cua nhan

Phu (plan-selector.md): "dong y" = ca ba huong F9 / F8 / R cung chon mot the (the hien
`▸Mọi hướng`); khi tach huong, lõi nguoi choi chon co mang dau cua huong THAT khong.

Loi da cam o man truoc di vao state (`state.augments`), nen luong kinh te da cam
duoc do (luat "no suc manh" da bo 2026-12-16). Moi video cham bang du lieu patch CUA NO (split.json `data_patch`).

Gioi han phai noi khi bao cao: `picked` la lua chon cua MOT nguoi choi, khong
phai dap an dung - day la do khop voi chuyen gia, khong phai do chinh xac. Ban
development chi de chinh; so bao cao lay tu held-out.

Chi so dang ky truoc (src/eval/advice_metrics.py): top-1 / xep bet / hang TB / trong delta
cho ngau nhien, chi bac, tat, bat; tach vong va nhom (dev, A = minh, B = dat+chien,
C = maris, held-out gop). Moi lan chay ghi data/eval/runs/advice_<UTC>.json (commit, dirty,
tham so, tung man, tong hop) de lan cham held-out duy nhat kiem lai duoc.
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
from src.eval.advice_metrics import (  # noqa: E402
    BAND_KEYS,
    BAND_LABELS,
    GROUPS,
    PAIRS,
    RANKER_LABELS,
    RANKERS,
    bottom_screens,
    breakdown,
    group_of,
    paired,
    random_metrics,
    screen_metrics,
    summarize,
)
from src.eval.playtest_labels import PlaytestLabels, load, route_at  # noqa: E402
from src.game_state.models import GameState  # noqa: E402
from src.replay.bands import load_thresholds  # noqa: E402
from src.replay.viewmodel import MARK_PLANS  # noqa: E402
from src.utils.paths import video_dir  # noqa: E402
from src.utils.settings import Settings  # noqa: E402

# Thu muc video goc (khong nam trong repo); may khac dat TFT_VIDEO_DIR (audit C4).
VIDEO_DIR = video_dir()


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
    """(t, da ghep, manh) o khung chuan bi (khong co thanh mau do) co NHIEU do nhat (quy ra
    manh) trong `lookback` giay truoc t_open; bang nhau thi lay khung muon nhat - giong
    ItemTracker luc live.

    Do khong tu mat trong mot vong: khung it do hon la khung bi che (minh_07 4-1: khung sau
    giao tranh thieu 2 mon). Khung giao tranh van bo: luc vao tran bo doc co the bat ca do
    tuong dich (minh_04 4-1 giay 1064: 3 Gang Dao Tac) (2026-12-12)."""
    import cv2  # noqa: PLC0415

    from src.live.item_tracker import held_items, item_weight  # noqa: PLC0415
    from src.vision.bench_items import bench_items  # noqa: PLC0415
    from src.vision.unit_items import find_health_bars  # noqa: PLC0415

    best = (None, [], [])
    best_key = (0, float("-inf"))
    t = t_open - 1.0
    while t >= max(0.0, t_open - lookback):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok and not find_health_bars(frame, own=False):
            units = reader.read(frame)
            completed, parts = held_items(units, bench_items(frame, reader))
            key = (item_weight(completed, parts), t)
            if units and (completed or parts) and key > best_key:
                best, best_key = (t, completed, parts), key
        t -= step
    return best


def development_ids(split_path: Path) -> list[str]:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    return [v["video_id"] for v in split["videos"] if v.get("role") == "development"]


def data_patch(split_path: Path, video_id: str) -> str | None:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    for v in split["videos"]:
        if v["video_id"] == video_id:
            return v.get("data_patch")
    return None


def card_scores(entries, slots: list[int], value) -> list[float]:
    """Diem moi the theo thu tu `slots`: the nhieu apiName lay diem cao nhat (cai se hien)."""
    best: dict[int, float] = {}
    for e in entries:
        v = float(value(e))
        best[e.choice_index] = max(best.get(e.choice_index, v), v)
    return [best[s] for s in slots]


def evaluate(labels: PlaytestLabels, advisor: Advisor, items_at=None) -> list[dict[str, object]]:
    """`items_at(screen) -> (da ghep, manh)`: do doc tu video; None = chua doc."""
    engine = advisor.augment_advisor
    settings = PlanSettings.from_config(engine.config)
    rows: list[dict[str, object]] = []
    held: list[str] = []
    for screen in labels.screens:
        if not (screen.verified and screen.picked and screen.offers):
            if screen.picked:
                held.append(screen.picked)
            continue
        plan = settings.plan_for_route(route_at(labels.plan, screen.stage))
        choices = [AugmentChoice(list(slot), slot=i) for i, slot in enumerate(screen.offers[-1].cards) if slot]
        state = state_of(screen, held)
        if items_at is not None:
            with_items(state, *items_at(screen))
        ranking = engine.rank(choices, state)
        off = ranking.top
        advice = engine.rank_by_plan(choices, state)
        on = advice.top_for(plan.key) if plan else None
        slots = [c.slot for c in choices]
        picked_slot = next((c.slot for c in choices if screen.picked in c.api_names), None)
        on_ranking = advice.rankings.get(plan.key) if plan else None
        rows.append({
            "stage": screen.stage,
            "picked": screen.picked,
            "off": off.api_name if off else None,
            "on": on,
            "lines": [(line.label, line.entry.api_name, line.warnings)
                      for line in advice.lines],
            "cards": [(c.label, c.entry.api_name) for c in advice.cards],
            "agree": len({advice.top_for(k) for k in MARK_PLANS}) == 1,
            # Chi so theo THE (src/eval/advice_metrics.py): diem the = diem cao nhat trong o.
            "slot_cards": [list(c.api_names) for c in choices],
            "picked_card": slots.index(picked_slot) if picked_slot is not None else None,
            "card_scores": {
                "tier": card_scores(ranking.entries, slots, lambda e: e.components["base"].score),
                "off": card_scores(ranking.entries, slots, lambda e: e.total),
                "on": card_scores(on_ranking.entries, slots, lambda e: e.total) if on_ranking else None,
            },
        })
        held.append(screen.picked)
    return rows


def split_videos(split_path: Path) -> dict[str, dict]:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    return {v["video_id"]: v for v in split["videos"]}


def heldout_ids(split_path: Path, groups: list[str]) -> list[str]:
    return [vid for vid, v in split_videos(split_path).items()
            if v.get("role") != "development" and group_of(v.get("role"), v.get("player_id")) in groups]


def metric_row(video: str, group: str | None, row: dict, thresholds) -> dict | None:
    """Mot dong chi so (JSON duoc) cho mot man; None neu khong cham duoc (the chon khong co
    tren offer cuoi, hoac khong co xep hang theo huong)."""
    picked, scores = row["picked_card"], row["card_scores"]
    if picked is None or scores["on"] is None:
        return None
    n = len(scores["off"])
    metrics: dict[str, dict] = {"random": random_metrics(n),
                                "tier": screen_metrics(scores["tier"], picked)}
    for key in ("off", "on"):
        metrics[key] = screen_metrics(scores[key], picked, close=thresholds.close, far=thresholds.far)
    return {"video": video, "group": group, "stage": row["stage"], "picked": row["picked"],
            "cards": row["slot_cards"], "picked_card": picked, "n_cards": n,
            "top_off": row["off"], "top_on": row["on"], "scores": scores, "metrics": metrics}


def git_info() -> dict[str, object]:
    import subprocess  # noqa: PLC0415

    def run(*cmd: str) -> str:
        try:
            return subprocess.run(["git", *cmd], cwd=ROOT, capture_output=True, text=True,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return ""
    status = run("status", "--porcelain")
    return {"commit": run("rev-parse", "HEAD") or None, "dirty": bool(status),
            "dirty_files": status.splitlines()}


def _count(x: float) -> str:
    return f"{x:.0f}" if abs(x - round(x)) < 1e-9 else f"{x:.1f}"


def _prop(p: dict, ci: bool = True) -> str:
    if not p["n"]:
        return "—"
    text = f"{_count(p['sum'])}/{p['n']} {p['rate']:.2f}"
    return f"{text} [{p['ci_low']:.2f}–{p['ci_high']:.2f}]" if ci else text


def print_scope(name: str, scope: dict, thresholds) -> None:
    allx = scope["all"]
    print(f"\n== {name} · {allx['n_screens']} màn · {allx['n_games']} ván ==")
    print(f"  {'':<11}{'top-1':<26}{'xếp bét':<26}{'hạng TB':<9}"
          f"trong δ<{thresholds.close:g} (ngẫu nhiên chỉnh)")
    for ranker in RANKERS:
        agg = allx.get(ranker)
        if not agg:
            continue
        ci = ranker != "random"
        within = ""
        if "within" in agg:
            within = f"{_prop(agg['within'])} ({agg['within_random']['mean']:.2f})"
        print(f"  {RANKER_LABELS[ranker]:<11}{_prop(agg['top1'], ci):<26}{_prop(agg['last'], ci):<26}"
              f"{agg['rank']['mean']:<9.2f}{within}")
    stages = [k for k in scope if k not in ("all", "paired", "bottom_on")]
    if stages:
        parts = []
        for st in stages:
            sub = scope[st]
            parts.append(f"{st}: " + " ".join(
                f"{RANKER_LABELS[r]} {_count(sub[r]['top1']['sum'])}/{sub[r]['top1']['n']}"
                for r in ("tier", "off", "on")))
        print("  top-1 theo vòng — " + " · ".join(parts))
        parts = []
        for st in stages:
            sub = scope[st]
            parts.append(f"{st}: " + " ".join(
                f"{RANKER_LABELS[r]} {_count(sub[r]['last']['sum'])}/{sub[r]['last']['n']}"
                for r in ("tier", "off", "on")))
        print("  xếp bét theo vòng — " + " · ".join(parts))
    for ranker in ("off", "on"):
        bands = allx[ranker]["bands"]
        cells = [f"{BAND_LABELS[b]} {_prop(bands[b])}" for b in BAND_KEYS]
        print(f"  dải top1−top2 ({RANKER_LABELS[ranker]}): " + " · ".join(cells))
    # So cap tren cung man (chinh: bat vs chi bac) - chi in, khong doi diem.
    for pr in scope.get("paired", []):
        print(f"  so cặp {RANKER_LABELS[pr['a']]} vs {RANKER_LABELS[pr['b']]}: "
              f"{RANKER_LABELS[pr['a']]} đúng/{RANKER_LABELS[pr['b']]} sai {pr['wins']} · ngược lại {pr['losses']}"
              f" · như nhau {pr['same']} · p hai phía {pr['p_two_sided']:.3f}")
    bottom = scope.get("bottom_on", [])
    print(f"  màn bật xếp bét ({_count(sum(b['credit'] for b in bottom))}):"
          + ("" if bottom else " không có"))
    for b in bottom:
        share = "" if b["credit"] >= 1 - 1e-9 else f" (hòa đáy, {b['credit']:.2f})"
        print(f"    {b['video']} {b['stage']}  chọn {b['picked']}  ·  bật đưa lên {b['top']}{share}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("labels", nargs="*", help="file nhãn; bỏ trống = mọi bản development")
    ap.add_argument("--split", default=str(ROOT / "data/eval/split.json"))
    ap.add_argument("--no-items", action="store_true",
                    help="không đọc đồ từ video (nhanh; ItemFit trung tính)")
    ap.add_argument("--heldout", action="store_true",
                    help="chấm held-out (cần --freeze-ok; chỉ chạy MỘT lần sau khi đóng băng)")
    ap.add_argument("--group", nargs="+", choices=["A", "B", "C"], default=["A", "B", "C"],
                    help="nhóm held-out: A = minh, B = dat/chien, C = maris (VOD giải)")
    ap.add_argument("--freeze-ok", action="store_true",
                    help="cho phép chấm held-out (chỉ sau khi số đã đóng băng)")
    ap.add_argument("--runs-dir", default=str(ROOT / "data/eval/runs"),
                    help="nơi ghi bản ghi lần chạy advice_<UTC>.json")
    args = ap.parse_args(argv)

    from score_expert_form import FREEZE_DATE, freeze_guard, video_roles  # noqa: PLC0415

    split = Path(args.split)
    if args.heldout and args.labels:
        ap.error("--heldout không đi cùng file nhãn chỉ định")
    if args.heldout:
        paths = [ROOT / "data/eval/playtest" / f"{vid}.json" for vid in heldout_ids(split, args.group)]
    else:
        paths = [Path(p) for p in args.labels] or [
            ROOT / "data/eval/playtest" / f"{vid}.json" for vid in development_ids(split)
        ]
    # Chan held-out TRUOC khi cham bat ky man nao (cung co che voi score_expert_form).
    freeze_guard([p.stem for p in paths], video_roles(split), args.freeze_ok)

    reader = None
    if not args.no_items:
        from src.vision.unit_items import UnitItemReader  # noqa: PLC0415
        reader = UnitItemReader(ROOT / "data/item_icons", ROOT / "data/item_templates")

    videos = split_videos(split)
    thresholds = load_thresholds()
    base_settings = Settings.load()
    metric_rows: list[dict] = []
    skipped: list[str] = []
    no_video: list[str] = []
    total = off_hits = on_hits = main_cover = agree = split_hits = 0
    for path in paths:
        if not path.exists():
            print(f"bỏ qua {path.name}: chưa có nhãn")
            skipped.append(f"{path.stem}: chưa có nhãn")
            continue
        labels = load(path)
        route = (labels.plan or {}).get("route")
        if not route:
            print(f"bỏ qua {path.name}: chưa có plan.route")
            skipped.append(f"{path.stem}: chưa có plan.route")
            continue
        advisor = Advisor(settings=base_settings.for_patch(data_patch(split, path.stem)))
        before = (labels.plan or {}).get("before")
        print(f"\n{path.stem} — hướng thật: {route}"
              + (f" (trước {labels.plan['since']}: {before})" if before else ""))
        cap, items_at = None, None
        video = VIDEO_DIR / f"{path.stem}.mp4"
        if reader is not None and video.exists():
            import cv2  # noqa: PLC0415
            cap = cv2.VideoCapture(str(video))
            items_at = lambda screen: items_before(cap, reader, screen.open_s)[1:]  # noqa: E731
        elif reader is not None:
            # Khong doc duoc do thi ItemFit trung tinh -> so khac lan chay that; ghi vao ban ghi (audit C4).
            print(f"  ⚠ KHÔNG CÓ VIDEO {video}: đồ chưa đọc, số sẽ khác lần chạy đủ video", file=sys.stderr)
            no_video.append(path.stem)
        rows = evaluate(labels, advisor, items_at)
        if cap is not None:
            cap.release()
        info = videos.get(path.stem, {})
        group = group_of(info.get("role"), info.get("player_id"))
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
            mrow = metric_row(path.stem, group, row, thresholds)
            if mrow is None:
                print("      (không tính chỉ số: lõi đã chọn không có trên offer cuối hoặc thiếu hướng)")
                skipped.append(f"{path.stem} {row['stage']}: không tính chỉ số")
            else:
                metric_rows.append({**mrow, "placement": labels.final_placement})
    if total:
        print(f"\nTop-1 khớp lựa chọn người chơi ({total} màn): "
              f"tắt {off_hits}/{total} · bật {on_hits}/{total}")
        print(f"Lõi đã chọn nằm trong các dòng theo hướng: {main_cover}/{total}")
        print(f"Ba hướng F9/F8/R đồng ý (▸Mọi hướng): {agree}/{total}"
              f" · khi tách hướng, lõi đã chọn mang dấu hướng thật: {split_hits}/{total - agree}")

    # Chi so theo the, tach nhom va vong (src/eval/advice_metrics.py).
    scope_rows: dict[str, list[dict]] = {g: [r for r in metric_rows if r["group"] == g] for g in GROUPS}
    scope_rows["heldout"] = [r for r in metric_rows if r["group"] in ("A", "B", "C")]
    scope_rows["khac"] = [r for r in metric_rows if r["group"] is None]
    scopes: dict[str, dict] = {}
    for name, sub in scope_rows.items():
        if sub:
            scopes[name] = {**breakdown(sub), "paired": [paired(sub, a, b) for a, b in PAIRS],
                            "bottom_on": bottom_screens(sub, "on")}
    if metric_rows:
        print(f"\nChỉ số theo thẻ (hòa → chia đều; CI Wilson 95%; δ = close {thresholds.close:g}, "
              f"far {thresholds.far:g})")
        for name, scope in scopes.items():
            print_scope({"heldout": "held-out gộp", "khac": "ngoài split"}.get(name, name), scope, thresholds)
        # Theo hang cuoi cua van (tieu chi held-out (c)): chi mo ta, khong kiem dinh, khong loai van.
        print("\nTheo hạng cuối (chỉ mô tả):")
        for name, sub in scope_rows.items():
            if not sub or name == "khac":
                continue
            cells = []
            for side, keep in (("top 4", lambda p: p is not None and p <= 4),
                               ("bot 4", lambda p: p is not None and p >= 5)):
                rows = [r for r in sub if keep(r["placement"])]
                if rows:
                    s = summarize(rows)
                    cells.append(f"{side} {s['n_screens']} màn: top-1 bật {_count(s['on']['top1']['sum'])}"
                                 f" chỉ bậc {_count(s['tier']['top1']['sum'])} · xếp bét bật "
                                 f"{_count(s['on']['last']['sum'])} chỉ bậc {_count(s['tier']['last']['sum'])}")
            print(f"  {({'heldout': 'held-out gộp'}).get(name, name)}: " + (" | ".join(cells) or "thiếu hạng"))

    from datetime import datetime, timezone  # noqa: PLC0415
    now = datetime.now(timezone.utc)
    record = {
        "kind": "eval_plan_advice",
        "created_utc": now.isoformat(timespec="seconds"),
        "git": git_info(),
        "args": vars(args),
        "argv": list(sys.argv[1:] if argv is None else argv),
        "freeze_date": FREEZE_DATE,
        "thresholds": {"close": thresholds.close, "far": thresholds.far},
        "videos": [p.stem for p in paths],
        "skipped": skipped,
        "video_dir": str(VIDEO_DIR),
        "no_video": no_video,
        "legacy": {"screens": total, "off_hits": off_hits, "on_hits": on_hits,
                   "main_cover": main_cover, "agree": agree, "split_hits": split_hits},
        "rows": metric_rows,
        "summaries": scopes,
    }
    runs = Path(args.runs_dir)
    runs.mkdir(parents=True, exist_ok=True)
    out = runs / f"advice_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"\nĐã ghi {out}")
    if args.heldout:
        # Dau "held-out da cham": trang duyet playtest tu choi sua nhan held-out tu day.
        from src.eval.dataset_split import HELDOUT_MARKER, mark_heldout_scored  # noqa: PLC0415
        mark_heldout_scored([p.stem for p in paths], str(out), record["created_utc"], ROOT / HELDOUT_MARKER)
        print(f"Đã ghi dấu held-out đã chấm: {HELDOUT_MARKER} (nhãn held-out khoá trên trang duyệt)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
