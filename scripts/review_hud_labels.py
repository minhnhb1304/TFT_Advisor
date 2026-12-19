"""Duyet MU mau + chuoi cua nhan held-out (docs/playtest-fixes/heldout-criteria.md, muc (d) sau sua).

    .venv\\Scripts\\python scripts\\review_hud_labels.py --build-images   # chup anh HUD tu video (mot lan)
    .venv\\Scripts\\python scripts\\review_hud_labels.py                  # mo http://127.0.0.1:8772

Vi sao: bo doc moi lech nhan o 7 man; sua rieng 7 man do la sua theo may. Duyet lai TOAN BO
57 man held-out, chi nhin anh, KHONG hien gia tri nhan cu hay so may doc.

Quy uoc (chot 2026-12-19): mau va chuoi = gia tri HUD CUOI CUNG truoc khi mo man chon loi. Man
chon loi che thanh duoi; chuoi chi cap nhat sau khi combat xong nen cuoi vong truoc = dau vong sau.
Anh: khung cuoi con thay thanh duoi trong 15 s truoc khi mo man, khung cuoi con thay khung mau (bang 8
nguoi hay bi bang thong tin tuong che), va hai khung som hon (-3 s, -6 s).

Luu: ghi gia tri da duyet vao data/eval/hud_review.json VA ap ngay vao file nhan
(data/eval/playtest/<video>.json, truong hud.hp / hud.streak). Moi lan doi gia tri nhan duoc ghi
vao `changes` (cu -> moi, luc nao) - bao cao dem so nhan da sua tu day. "Không rõ" = giu nhan cu.
Held-out da cham thi khoa ghi.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.admin_hub.server import Feature, atomic_write_json, serve_feature  # noqa: E402
from src.eval.dataset_split import HELDOUT_MARKER, heldout_scored  # noqa: E402

PAGE = Path(__file__).with_suffix(".html")
PLAYTEST_DIR = ROOT / "data" / "eval" / "playtest"
REVIEW = ROOT / "data" / "eval" / "hud_review.json"
IMAGES = PLAYTEST_DIR / "snapshots" / "hud_review"        # gitignore (snapshots/): sinh lai duoc
SPLIT = ROOT / "data" / "eval" / "split.json"
LOOKBACK_S = 15.0
EARLIER_S = (3.0, 6.0)
FIELDS = {"hp": (0, 100), "streak": (-30, 30)}


def screen_key(video: str, open_s: float) -> str:
    return f"{video}@{open_s:g}"


def heldout_screens(playtest_dir: Path = PLAYTEST_DIR, split: Path = SPLIT) -> list[dict]:
    """Moi man verified cua video held-out co nhan: {key, video, stage, open_s}."""
    videos = json.loads(split.read_text(encoding="utf-8"))["videos"]
    out = []
    for v in videos:
        path = playtest_dir / f"{v['video_id']}.json"
        if v["role"] == "development" or not path.is_file():
            continue
        for s in json.loads(path.read_text(encoding="utf-8"))["screens"]:
            if s.get("status") == "verified":
                out.append({"key": screen_key(v["video_id"], s["open_s"]), "video": v["video_id"],
                            "stage": s.get("stage") or "", "open_s": s["open_s"]})
    return out


def image_paths(video: str, open_s: float, images: Path = IMAGES) -> list[dict]:
    """Anh da chup cho man (khung cuoi con thay thanh duoi, roi hai khung som hon)."""
    meta = images / video / f"{int(open_s):05d}.json"
    if not meta.is_file():
        return []
    return json.loads(meta.read_text(encoding="utf-8"))


def load_review(path: Path = REVIEW) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"meta": {"convention": "HUD cuối cùng trước khi mở màn chọn lõi (chuỗi: sau combat vòng trước)",
                     "scope": "57 màn verified của video held-out; duyệt mù trên ảnh"},
            "reviews": {}, "changes": []}


def parse_value(raw, field: str) -> int | None:
    """'' / None -> None (chua duyet); so ngoai khoang -> ValueError."""
    if raw is None or raw == "":
        return None
    value = int(raw)
    low, high = FIELDS[field]
    if not low <= value <= high:
        raise ValueError(f"{field} ngoài khoảng [{low}, {high}]: {value}")
    return value


def apply_reviews(payload: dict, review: dict, screens: list[dict], playtest_dir: Path = PLAYTEST_DIR,
                  now: str | None = None) -> tuple[dict, list[str]]:
    """Gop ban duyet vao `review`, ap vao file nhan. Tra (review moi, loi). Co loi thi KHONG ghi gi."""
    known = {s["key"]: s for s in screens}
    rows = (payload or {}).get("reviews") or {}
    errors: list[str] = []
    parsed: dict[str, dict] = {}
    for key, row in rows.items():
        if key not in known:
            errors.append(f"màn không có trong held-out: {key}")
            continue
        entry = {}
        for field in FIELDS:
            unclear = bool(row.get(f"{field}_unclear"))
            try:
                value = None if unclear else parse_value(row.get(field), field)
            except ValueError as exc:
                errors.append(f"{key}: {exc}")
                continue
            entry[field] = value
            entry[f"{field}_unclear"] = unclear
        parsed[key] = entry
    if errors:
        return review, errors

    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    review = {**review, "reviews": {**review.get("reviews", {}), **parsed},
              "changes": list(review.get("changes", []))}
    by_video: dict[str, list[str]] = {}
    for key in parsed:
        by_video.setdefault(known[key]["video"], []).append(key)
    for video, keys in by_video.items():
        path = playtest_dir / f"{video}.json"
        labels = json.loads(path.read_text(encoding="utf-8"))
        dirty = False
        for screen in labels["screens"]:
            key = screen_key(video, screen["open_s"])
            if key not in keys:
                continue
            hud = screen.setdefault("hud", {})
            for field in FIELDS:
                new = parsed[key][field]
                if new is None or hud.get(field) == new:
                    continue
                review["changes"].append({"key": key, "field": field, "old": hud.get(field), "new": new, "at": now})
                hud[field] = new
                dirty = True
        if dirty:
            atomic_write_json(path, labels, indent=2)
    return review, []


class HudReviewFeature(Feature):
    name = "hud-labels"
    title = "Duyệt mù máu + chuỗi (held-out)"
    page = PAGE
    file_suffixes = (".jpg",)

    def __init__(self, review_path: Path = REVIEW, playtest_dir: Path = PLAYTEST_DIR, split: Path = SPLIT,
                 images: Path = IMAGES, scored_marker: Path = ROOT / HELDOUT_MARKER) -> None:
        super().__init__()
        self.review_path, self.playtest_dir, self.split = review_path, playtest_dir, split
        self.images, self.scored_marker = images, scored_marker

    def screens(self) -> list[dict]:
        return heldout_screens(self.playtest_dir, self.split)

    def state(self) -> dict:
        """Anh + gia tri NGUOI DUYET da nhap. Khong co gia tri nhan cu, khong co so may doc (duyet mu)."""
        review = load_review(self.review_path)
        rows = [{**s, "images": image_paths(s["video"], s["open_s"], self.images),
                 "review": review["reviews"].get(s["key"], {})} for s in self.screens()]
        return {"screens": rows, "changed": len(review.get("changes", [])),
                "convention": review["meta"]["convention"]}

    def write_lock(self, freeze: dict) -> str | None:
        if heldout_scored(self.scored_marker) is not None:
            return f"Held-out đã chấm ({HELDOUT_MARKER}): không sửa nhãn sau khi đã chấm."
        return None

    def save(self, payload) -> dict:
        review, errors = apply_reviews(payload, load_review(self.review_path), self.screens(), self.playtest_dir)
        if errors:
            return {"ok": False, "errors": errors}
        atomic_write_json(self.review_path, review, indent=1)
        done = sum(1 for r in review["reviews"].values() if all(
            r.get(f) is not None or r.get(f"{f}_unclear") for f in FIELDS))
        return {"ok": True, "message": f"đã lưu — {done} màn duyệt xong, {len(review['changes'])} giá trị nhãn đã đổi"}

    def summary(self) -> dict:
        review = load_review(self.review_path)
        done = sum(1 for r in review["reviews"].values() if all(
            r.get(f) is not None or r.get(f"{f}_unclear") for f in FIELDS))
        return {"done": done, "total": len(self.screens()), "unit": "màn đã duyệt"}


def make_feature() -> HudReviewFeature:
    return HudReviewFeature()


def build_images(video_dir: Path, images: Path = IMAGES) -> int:
    """Chup anh HUD truoc khi mo man cho moi man held-out (doc video, ghi jpg + json mo ta)."""
    import cv2  # noqa: PLC0415

    from src.capture.regions import anchor_x  # noqa: PLC0415
    from src.capture.video_source import VideoFrameSource  # noqa: PLC0415
    from src.vision.hud_reader import HudReader  # noqa: PLC0415
    from src.vision.player_row import find_player_row  # noqa: PLC0415

    def crops(frame) -> dict:
        h, w = frame.shape[:2]
        panel = frame[int(0.10 * h):int(0.92 * h), int(anchor_x(0.83, w, h, "right")):w]
        bar = frame[int(0.79 * h):int(0.86 * h), int(anchor_x(0.40, w, h, "center")):int(anchor_x(0.72, w, h, "center"))]
        return {"panel": panel, "bar": bar}

    screens = heldout_screens()
    for video in sorted({s["video"] for s in screens}):
        src = VideoFrameSource(str(video_dir / f"{video}.mp4"))
        out_dir = images / video
        out_dir.mkdir(parents=True, exist_ok=True)
        for s in (x for x in screens if x["video"] == video):
            hud = HudReader.load()
            frames = list(src.frames(start=max(0.0, s["open_s"] - LOOKBACK_S), end=s["open_s"], fps=2.0))
            visible = [f for f in frames if hud.read(f.image).bar_visible]
            last = visible[-1] if visible else frames[-1]
            picks = [(last, "cuối cùng thấy thanh dưới" if visible else "KHÔNG thấy thanh dưới trong 15 s")]
            # Bang 8 nguoi hay bi bang thong tin tuong che: them khung cuoi con thay KHUNG MAU (chi de chon anh,
            # trang khong hien so may doc).
            boxed = [f for f in frames if find_player_row(f.image) is not None]
            if boxed and boxed[-1].t != last.t:
                picks.append((boxed[-1], "cuối cùng thấy khung máu"))
            elif not boxed:
                picks[0] = (last, picks[0][1] + " · KHÔNG thấy khung máu")
            for back in EARLIER_S:
                earlier = min(frames, key=lambda f: abs(f.t - (last.t - back)))
                picks.append((earlier, f"sớm hơn {back:g} s"))
            meta = []
            for k, (frame, note) in enumerate(picks):
                entry = {"t": round(frame.t, 2), "note": note}
                for part, img in crops(frame.image).items():
                    name = out_dir / f"{int(s['open_s']):05d}_{k}_{part}.jpg"
                    cv2.imwrite(str(name), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
                    entry[part] = name.relative_to(ROOT).as_posix()
                meta.append(entry)
            (out_dir / f"{int(s['open_s']):05d}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        print(f"{video}: {sum(1 for x in screens if x['video'] == video)} màn", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Duyệt mù máu + chuỗi của nhãn held-out")
    ap.add_argument("--build-images", action="store_true", help="chụp ảnh HUD từ video rồi thoát")
    ap.add_argument("--port", type=int, default=8772)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    if args.build_images:
        from src.utils.paths import video_dir  # noqa: PLC0415

        return build_images(video_dir())
    return serve_feature(make_feature(), args.port, "Mở {url} để duyệt máu + chuỗi. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
