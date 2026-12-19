"""Do chinh xac doc man hinh tren held-out: nhan NHAP may doc (ban dau tien trong git) so voi nhan da duyet.

    python scripts/eval_draft_accuracy.py            # moi video held-out co nhan
    python scripts/eval_draft_accuracy.py dat_02     # mot video
    python scripts/eval_draft_accuracy.py --drafts <thu muc>   # nhap sinh lai bang code hien tai (<video_id>.json)

Tieu chi held-out (d), docs/playtest-fixes/heldout-criteria.md: so nay la so "TRUOC KHI SUA" bao cao; sua bo doc
sau do thi so do lai ghi ro la "sau sua". Khong dong vao diem chon loi (eval_plan_advice cham tren nhan da duyet).

Nhap = phien ban CU NHAT cua file nhan trong git (moi nhanh) ma moi man con status=draft, la dau ra cua
scripts/draft_playtest_labels.py luc gan nhan. Chi so:
  - the: moi o cua moi offer da duyet; dung neu apiName dau cua o nhap nam trong o da duyet. Offer ghep theo at_s.
  - offer: ca 3 o dung. reroll: rerolled_slot khop.
  - HUD: tung truong (gold, level, xp, hp, streak) tren man co gia tri da duyet; nhap rong = sai.
  - toc/he: ca bang khop dung, chi man da kiem (traits_checked).
  - vong: truong stage cua nhap (nhap co the da gan theo thu tu man khi o vong bi che - xem notes).
Nhom: man hinh tu quay 16:9 (minh, chien) / 16:10 (dat) / VOD giai (maris).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "data" / "eval" / "playtest"
HUD_FIELDS = ("gold", "level", "xp", "hp", "streak")
GROUP_OF = {"minh": "16:9 tự quay", "chien": "16:9 tự quay", "dat": "16:10", "maris": "VOD giải"}
SCREEN_GAP_S = 30.0
OFFER_GAP_S = 2.0


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")


def draft_of(video: str) -> tuple[str, dict]:
    """(commit, nhan) ban cu nhat cua file nhan con o trang thai nhap (moi nhanh: ban nhap co the chi nam
    o checkpoint ngoai main, vd minh_11-14 / chien_01 o 4f339c4). Khong co ban nhap -> loi, khong so nham."""
    rel = f"data/eval/playtest/{video}.json"
    for commit in reversed(git("log", "--all", "--format=%h", "--", rel).split()):
        data = json.loads(git("show", f"{commit}:{rel}"))
        screens = data.get("screens") or []
        if screens and all(s.get("status") == "draft" for s in screens):
            return commit, data
    raise SystemExit(f"{video}: không tìm thấy bản nháp (mọi màn status=draft) trong git")


def nearest(items: list[dict], key: str, value: float, gap: float, used: set[int]) -> dict | None:
    best = min((i for i in range(len(items)) if i not in used and items[i].get(key) is not None),
               key=lambda i: abs(items[i][key] - value), default=None)
    if best is None or abs(items[best][key] - value) > gap:
        return None
    used.add(best)
    return items[best]


def compare(video: str, draft: dict, done: dict) -> dict[str, list[int]]:
    """{chi so: [dung, tong]} cho mot video."""
    out: dict[str, list[int]] = defaultdict(lambda: [0, 0])

    def add(name: str, ok: bool) -> None:
        out[name][0] += ok
        out[name][1] += 1

    used_screens: set[int] = set()
    for vs in done["screens"]:
        if vs.get("status") != "verified":
            continue
        ds = nearest(draft["screens"], "open_s", vs["open_s"], SCREEN_GAP_S, used_screens)
        add("màn tìm thấy", ds is not None)
        if ds is None:
            continue
        add("vòng", ds.get("stage") == vs.get("stage"))
        used_offers: set[int] = set()
        for vo in vs.get("offers", []):
            do = nearest(ds.get("offers", []), "at_s", vo["at_s"], OFFER_GAP_S, used_offers)
            add("offer tìm thấy", do is not None)
            dcards = do["cards"] if do else []
            hits = []
            for i, slot in enumerate(vo["cards"]):
                got = dcards[i][0] if i < len(dcards) and dcards[i] else None
                hits.append(got is not None and got in slot)
                add("thẻ", hits[-1])
            add("offer đủ 3 thẻ", bool(hits) and all(hits))
            if do is not None:
                add("ô đổi (reroll)", do.get("rerolled_slot") == vo.get("rerolled_slot"))
        vhud, dhud = vs.get("hud") or {}, ds.get("hud") or {}
        for f in HUD_FIELDS:
            if vhud.get(f) is not None:
                add(f"HUD {f}", dhud.get(f) == vhud[f])
        if vs.get("traits_checked"):
            add("tộc/hệ (cả bảng)", (ds.get("traits") or {}) == (vs.get("traits") or {}))
    return out


def heldout_videos() -> list[tuple[str, str]]:
    split = json.loads((ROOT / "data" / "eval" / "split.json").read_text(encoding="utf-8"))["videos"]
    return [(v["video_id"], v["player_id"]) for v in split
            if v["role"] != "development" and (LABELS / f"{v['video_id']}.json").exists()]


def fmt(ok: int, n: int) -> str:
    return f"{ok}/{n} {ok / n:.3f}" if n else "—"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Độ chính xác đọc màn hình trên held-out (nháp so với nhãn đã duyệt)")
    ap.add_argument("videos", nargs="*")
    ap.add_argument("--drafts", help="thư mục nháp <video_id>.json; bỏ trống = bản nháp trong git")
    args = ap.parse_args(argv)
    wanted = set(args.videos)
    videos = [(v, p) for v, p in heldout_videos() if not wanted or v in wanted]
    by_group: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for video, player in videos:
        if args.drafts:
            path = Path(args.drafts) / f"{video}.json"
            if not path.exists():
                print(f"{video}: thiếu nháp {path}")
                continue
            commit, draft = path.name, json.loads(path.read_text(encoding="utf-8"))
        else:
            commit, draft = draft_of(video)
        done = json.loads((LABELS / f"{video}.json").read_text(encoding="utf-8"))
        res = compare(video, draft, done)
        print(f"{video} (nháp {commit}): thẻ {fmt(*res['thẻ'])} · offer đủ {fmt(*res['offer đủ 3 thẻ'])}")
        for group in (GROUP_OF.get(player, player), "tổng"):
            for k, (ok, n) in res.items():
                by_group[group][k][0] += ok
                by_group[group][k][1] += n
    names = list(dict.fromkeys(k for g in by_group.values() for k in g))
    groups = [g for g in ("16:9 tự quay", "16:10", "VOD giải", "tổng") if g in by_group]
    print(f"\n{'':<20}" + "".join(f"{g:<22}" for g in groups))
    for k in names:
        print(f"{k:<20}" + "".join(f"{fmt(*by_group[g][k]):<22}" for g in groups))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
