"""Nhan do tren tuong (I4, docs/item-reading/evaluation.md): chon khung, may dien truoc, ban sua.

    # 1. Chon khung tu video development, chay bo doc, ghi file nhan dien san
    .venv\\Scripts\\python scripts\\review_item_labels.py build --per-video 7
    # 2. Mo trang review (127.0.0.1:8768) de sua va danh dau da kiem
    .venv\\Scripts\\python scripts\\review_item_labels.py serve
    # 2b. Them / dien san thanh do chua lap (kho do du bi) cho file nhan da co
    .venv\\Scripts\\python scripts\\review_item_labels.py --labels ... bench
    # 3. Cat o da kiem lam mau trong game cho bo doc
    .venv\\Scripts\\python scripts\\review_item_labels.py templates

Mac dinh chi lay video role=development trong split.json. Nhan held-out (kiem cuoi)
nam o file RIENG va khong bao gio duoc cat lam mau:
    ... review_item_labels.py --labels data/eval/items/unit_items_heldout.json build --videos minh_11 ...
 Khung chon theo nhip `--step` giay,
bo khung co thanh mau do (giao tranh / xem nha khac), giu khung co >= `--min-cells` o icon,
roi lay deu theo thoi gian `--per-video` khung.
Anh khung luu o data/eval/items/frames/ (khong commit); file nhan thi commit.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import cv2

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.admin_hub.server import Feature, atomic_write_json, serve_feature  # noqa: E402
from src.vision.bench_items import read_bench  # noqa: E402
from src.vision.unit_items import UnitItemReader, find_health_bars  # noqa: E402

LABELS = ROOT / "data/eval/items/unit_items.json"
SPLIT = ROOT / "data/eval/split.json"
FRAMES = ROOT / "data/eval/items/frames"
TEMPLATES = ROOT / "data/item_templates"
# Thu muc video goc (khong nam trong repo); may khac dat TFT_VIDEO_DIR (audit C10).
VIDEO_DIR = Path(os.environ.get("TFT_VIDEO_DIR", r"D:\workspace\tft_record"))
PAGE = Path(__file__).with_suffix(".html")
# Nhan dac biet ngoai apiName: o bat nham (khong phai icon) / do dac biet ngoai pham vi
# (do anh sang, do tao tac... - chi doc do thuong, bo doc phai tra "chua ro").
NOT_ITEM, OTHER = "__not_item__", "__other__"
# O trong tren thanh do chua lap (kho do du bi).
EMPTY = "__empty__"
# Vat pham dung mot lan, gan nhu luc nao cung nam o kho do (co so luot): nam cham thao do,
# bua ren thao + doi do cung bac. Khong phai do de goi y - bo doc phai tra "chua ro".
REMOVER, REFORGER = "__remover__", "__reforger__"
CONSUMABLE_ICONS = {REMOVER: "data/consumable_icons/remover.png",
                    REFORGER: "data/consumable_icons/reforger.png"}


def item_options() -> list[dict]:
    """apiName + ten tieng Viet/Anh cho moi mon co icon."""
    names: dict[str, dict] = {}
    for loc in ("vi_vn", "en_us"):
        data = json.loads((ROOT / f"data/cdragon_cache/{loc}.json").read_text(encoding="utf-8"))
        for it in data.get("items") or []:
            names.setdefault(it["apiName"], {})[loc] = it.get("name") or ""
    out = []
    for icon in sorted((ROOT / "data/item_icons").glob("*.png")):
        n = names.get(icon.stem, {})
        out.append({"api": icon.stem, "vi": n.get("vi_vn", ""), "en": n.get("en_us", ""),
                    "icon": icon.relative_to(ROOT).as_posix()})
    return out


def heldout_videos(split: Path) -> set[str]:
    data = json.loads(split.read_text(encoding="utf-8"))
    return {v["video_id"] for v in data["videos"] if v["role"] == "heldout"}


def dev_videos(split: Path) -> list[str]:
    data = json.loads(split.read_text(encoding="utf-8"))
    return [v["video_id"] for v in data["videos"] if v["role"] == "development"]


def unit_rows(units) -> list[dict]:
    return [{"bar": [u.bar.x, u.bar.y, u.bar.w, u.bar.h],
             "cells": [{"box": [c.x, c.y, c.size], "pred": c.api_name, "score": c.score,
                        "candidates": [list(x) for x in c.candidates], "label": c.api_name}
                       for c in u.cells]}
            for u in units]


def bench_rows(frame, reader: UnitItemReader) -> list[dict]:
    """10 o thanh do chua lap: o trong -> EMPTY, o khong chac -> nhan None."""
    rows = []
    for slot in read_bench(frame, reader):
        x, y, s = slot.box
        if slot.empty:
            rows.append({"box": [x, y, s], "pred": EMPTY, "score": 0.0, "candidates": [], "label": EMPTY})
            continue
        top3 = reader.classify(frame[y:y + s, x:x + s])[3]
        rows.append({"box": [x, y, s], "pred": slot.api_name, "score": slot.score,
                     "candidates": [list(c) for c in top3], "label": slot.api_name})
    return rows


def build(args) -> int:
    reader = UnitItemReader()
    FRAMES.mkdir(parents=True, exist_ok=True)
    old = json.loads(LABELS.read_text(encoding="utf-8")) if LABELS.is_file() else {"frames": []}
    kept = {f["id"]: f for f in old["frames"] if f.get("verified")}
    frames = list(kept.values())
    for vid in args.videos or dev_videos(ROOT / "data/eval/split.json"):
        cap = cv2.VideoCapture(str(VIDEO_DIR / f"{vid}.mp4"))
        if not cap.isOpened():
            print(f"{vid}: không mở được video, bỏ qua")
            continue
        duration = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 60)
        hits = []
        t = args.start
        while t < duration:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, frame = cap.read()
            if not ok:
                break
            # Chi khung CHUAN BI (luc bo doc that chay): co thanh mau do = dang
            # giao tranh hoac xem nha khac. Thanh shop khong dung duoc vi nguoi
            # choi mo shop ca luc giao tranh (minh_06 giay 1085).
            if find_health_bars(frame, own=False):
                t += args.step
                continue
            units = reader.read(frame)
            n = sum(len(u.cells) for u in units)
            if n >= args.min_cells:
                hits.append((t, frame, units))
            t += args.step
        cap.release()
        pick = [hits[round(i * (len(hits) - 1) / max(1, args.per_video - 1))]
                for i in range(min(args.per_video, len(hits)))] if hits else []
        for t, frame, units in pick:
            fid = f"{vid}@{t:.0f}"
            if fid in kept:
                continue
            image = FRAMES / f"{vid}_{t:.0f}.jpg"
            cv2.imwrite(str(image), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            frames.append({"id": fid, "video": vid, "t": round(t, 1),
                           "image": image.relative_to(ROOT).as_posix(),
                           "size": [frame.shape[1], frame.shape[0]],
                           "verified": False, "missed": 0, "note": "",
                           "units": unit_rows(units), "bench": bench_rows(frame, reader)})
        print(f"{vid}: {len(hits)} khung có đồ, lấy {len(pick)}")
    frames.sort(key=lambda f: (f["video"], f["t"]))
    LABELS.parent.mkdir(parents=True, exist_ok=True)
    LABELS.write_text(json.dumps({"version": 1, "frames": frames}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    print(f"ghi {LABELS.relative_to(ROOT)}: {len(frames)} khung ({len(kept)} đã kiểm giữ nguyên)")
    return 0


def bench(args) -> int:
    """Dien san thanh do chua lap cho khung chua co `bench` (khong dung toi nhan do tren tuong)."""
    reader = UnitItemReader()
    data = json.loads(LABELS.read_text(encoding="utf-8"))
    filled = 0
    for f in data["frames"]:
        if "bench" in f:
            continue
        image = cv2.imread(str(ROOT / f["image"]))
        if image is None:
            print(f"thiếu ảnh {f['image']}, bỏ qua")
            continue
        f["bench"] = bench_rows(image, reader)
        filled += 1
    LABELS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"điền sẵn thanh đồ cho {filled}/{len(data['frames'])} khung")
    return 0


def templates(args) -> int:
    data = json.loads(LABELS.read_text(encoding="utf-8"))
    leaked = sorted({f["video"] for f in data["frames"]} & heldout_videos(SPLIT))
    if leaked:
        print(f"{LABELS.name} có khung của video held-out {leaked}: không cắt mẫu (rò dữ liệu)")
        return 1
    count = 0
    for f in data["frames"]:
        if not f.get("verified") or (args.exclude and f["video"] in args.exclude):
            continue
        image = cv2.imread(str(ROOT / f["image"]))
        if image is None:
            print(f"thiếu ảnh {f['image']}, bỏ qua")
            continue
        for u, unit in enumerate(f["units"]):
            for k, cell in enumerate(unit["cells"]):
                label = cell.get("label")
                if not label or label in (NOT_ITEM, OTHER, REMOVER, REFORGER):
                    continue
                x, y, s = cell["box"]
                out = TEMPLATES / label / f"{f['id'].replace('@', '_')}_{u}_{k}.png"
                out.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(out), image[y:y + s, x:x + s])
                count += 1
    print(f"ghi {count} mẫu vào {TEMPLATES.relative_to(ROOT)}")
    return 0


class ItemLabelsFeature(Feature):
    name = "item-labels"
    title = "Duyệt nhãn đồ trên tướng"
    page = PAGE
    file_suffixes = (".png", ".jpg", ".jpeg")

    def __init__(self, options: list[dict] | None = None) -> None:
        super().__init__()
        self.options = options if options is not None else item_options()

    def state(self) -> dict:
        data = json.loads(LABELS.read_text(encoding="utf-8"))
        return {"labels": data, "options": self.options,
                "special": {"not_item": NOT_ITEM, "other": OTHER, "empty": EMPTY,
                            "remover": REMOVER, "reforger": REFORGER},
                "special_icons": CONSUMABLE_ICONS,
                "path": LABELS.relative_to(ROOT).as_posix() if ROOT in LABELS.parents else str(LABELS)}

    def save(self, payload) -> dict:
        payload = payload or {}
        known = {o["api"] for o in self.options} | {NOT_ITEM, OTHER, REMOVER, REFORGER}
        errors = [f"{f['id']}: ô {u}.{k} chưa có nhãn hợp lệ"
                  for f in payload.get("frames", []) if f.get("verified")
                  for u, unit in enumerate(f["units"])
                  for k, cell in enumerate(unit["cells"]) if cell.get("label") not in known]
        errors += [f"{f['id']}: thanh đồ ô {k + 1} chưa có nhãn hợp lệ"
                   for f in payload.get("frames", []) if f.get("verified")
                   for k, cell in enumerate(f.get("bench") or [])
                   if cell.get("label") not in known | {EMPTY}]
        if errors:
            return {"ok": False, "errors": errors[:20]}
        atomic_write_json(LABELS, payload)
        verified = sum(1 for f in payload["frames"] if f.get("verified"))
        print(f"đã lưu — {verified}/{len(payload['frames'])} khung đã kiểm", flush=True)
        return {"ok": True, "verified": verified}

    def summary(self) -> dict:
        frames = json.loads(LABELS.read_text(encoding="utf-8")).get("frames", []) if LABELS.is_file() else []
        return {"done": sum(1 for f in frames if f.get("verified")), "total": len(frames),
                "unit": "khung đã kiểm"}


def serve(args) -> int:
    if not LABELS.is_file():
        print("chưa có file nhãn — chạy `build` trước")
        return 1
    return serve_feature(ItemLabelsFeature(), args.port, "Mở {url} để sửa nhãn đồ. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


def main(argv: list[str] | None = None) -> int:
    global LABELS
    ap = argparse.ArgumentParser(description="Nhãn đồ trên tướng: chọn khung, review, cắt mẫu")
    ap.add_argument("--labels", default=str(LABELS), help="file nhãn (held-out: unit_items_heldout.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--videos", nargs="*", help="mặc định: mọi video development")
    b.add_argument("--per-video", type=int, default=7)
    b.add_argument("--step", type=float, default=15.0)
    b.add_argument("--start", type=float, default=60.0)
    b.add_argument("--min-cells", type=int, default=2)
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8768)
    s.add_argument("--no-browser", action="store_true")
    sub.add_parser("bench")
    t = sub.add_parser("templates")
    t.add_argument("--exclude", nargs="*", help="video không lấy mẫu (để đo chéo)")
    args = ap.parse_args(argv)
    LABELS = Path(args.labels).resolve()
    return {"build": build, "serve": serve, "bench": bench, "templates": templates}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
