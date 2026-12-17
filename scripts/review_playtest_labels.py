"""Cong cu xem lai nhan playtest: mo mot trang trong trinh duyet, sua roi luu (moc M0).

    .venv\\Scripts\\python scripts\\review_playtest_labels.py data\\eval\\playtest\\<id>.json \\
        --video "D:\\workspace\\tft_record\\<file>.mp4"

Trang chay o 127.0.0.1, KHONG mo ra ngoai may. Moi offer hien anh chup kem ba o
nhap ten loi (go tieng Viet, co goi y), o chon o vua reroll, va nut chen/xoa offer.
Moi man co them khung toc/he (anh bang + tung dong ten/so luong) neu da chay
scripts/prefill_trait_labels.py.
`--video` la tuy chon, chi can khi muon chup them anh cho offer chen tay.

Huong dan kiem tay tung buoc: docs/playtest-fixes/labeling-guide.md
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import re

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.admin_hub.server import Feature, Reply, atomic_write_json, json_reply, serve_feature  # noqa: E402
from src.eval.dataset_split import HELDOUT_MARKER, heldout_scored, video_role  # noqa: E402
from src.eval.playtest_labels import ENCOUNTERS, PLANS, from_dict  # noqa: E402
from src.eval.playtest_review import (  # noqa: E402
    augment_options, capture_snapshot, resolve_slot, save_payload, trait_options,
)
from src.knowledge.name_index import NameIndex  # noqa: E402

PAGE = Path(__file__).parent / "review_playtest_labels.html"
PLAYTEST_DIR = ROOT / "data" / "eval" / "playtest"
# video <stem>.mp4, de trang trong hub chup duoc anh; may khac dat TFT_VIDEO_DIR (audit C10)
VIDEO_DIR = Path(os.environ.get("TFT_VIDEO_DIR", r"D:\workspace\tft_record"))
HUB_PREFIX = "/review/playtest/"
SPLIT = ROOT / "data" / "eval" / "split.json"
HELDOUT_SCORED = ROOT / HELDOUT_MARKER
RE_STEM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.\-]*$")


_OPTIONS: dict = {}


def _name_options(name_index: str = "data/name_index.json") -> dict:
    """Goi y ten loi/toc (tai tu NameIndex mot lan, dung chung cho moi file nhan)."""
    if name_index not in _OPTIONS:
        index = NameIndex.load(name_index)
        traits = trait_options(index)
        _OPTIONS[name_index] = {"options": augment_options(index),
                                "known": set(index.display.get("augments", {})),
                                "traits": traits, "known_traits": {t["api"] for t in traits}}
    return _OPTIONS[name_index]


def _write_labels(labels, path: Path) -> None:
    atomic_write_json(path, labels.to_dict(), indent=2)


class PlaytestFeature(Feature):
    name = "playtest"
    title = "Duyệt nhãn playtest"
    page = PAGE
    file_suffixes = (".jpg", ".jpeg", ".png")

    def __init__(self, labels_path: Path, video: str | None = None, name_index: str = "data/name_index.json") -> None:
        super().__init__()
        self.labels_path = labels_path
        self.video = video
        self.name_index = name_index

    def state(self) -> dict:
        opts = _name_options(self.name_index)
        data = json.loads(self.labels_path.read_text(encoding="utf-8"))
        return {"labels": data, "options": opts["options"], "traits": opts["traits"],
                "encounters": ENCOUNTERS, "plans": PLANS,
                "path": str(self.labels_path), "has_video": bool(self.video)}

    def write_lock(self, freeze: dict) -> str | None:
        """Nhan playtest van gan duoc khi dong bang; chi khoa nhan held-out sau khi held-out da cham."""
        role = video_role(self.labels_path.stem, SPLIT)
        if role in (None, "development") or heldout_scored(HELDOUT_SCORED) is None:
            return None
        return (f"Held-out đã chấm ({HELDOUT_MARKER}): nhãn {self.labels_path.stem} ({role}) bị khoá, "
                "không sửa nhãn sau khi đã chấm.")

    def save(self, payload) -> dict:
        opts = _name_options(self.name_index)
        _, errors = save_payload(payload or {}, self.labels_path, opts["known"], opts["known_traits"],
                                 write=_write_labels)
        if errors:
            return {"ok": False, "errors": errors}
        verified = sum(1 for s in from_dict(payload).screens if s.verified)
        print(f"đã lưu {self.labels_path.name} — {verified} màn verified", flush=True)
        return {"ok": True, "verified": verified}

    def post(self, sub: str, payload) -> Reply | None:
        payload = payload or {}
        if sub == "api/resolve":
            return json_reply(200, {"api": resolve_slot(payload.get("text", ""),
                                                        _name_options(self.name_index)["options"])})
        if sub == "api/snapshot":
            if not self.video:
                return json_reply(400, {"error": "chưa truyền --video nên không chụp được ảnh"})
            try:
                rel = capture_snapshot(self.video, float(payload["at_s"]),
                                       self.labels_path.parent / "snapshots" / self.labels_path.stem, "manual")
                return json_reply(200, {"snapshot": Path(rel).resolve().relative_to(ROOT).as_posix()})
            except Exception as exc:            # noqa: BLE001 - loi nao cung phai hien ra trang
                return json_reply(400, {"error": str(exc)})
        return None

    def summary(self) -> dict:
        data = json.loads(self.labels_path.read_text(encoding="utf-8"))
        screens = data.get("screens") or []
        return {"done": sum(1 for x in screens if x.get("status") == "verified"), "total": len(screens),
                "unit": "màn đã xác nhận"}


_FEATURES: dict[str, PlaytestFeature] = {}


def feature_for(labels_path: Path, video: str | None = None) -> PlaytestFeature:
    """Mot Feature cho moi file nhan (cache theo duong dan de khoa ghi dung chung)."""
    key = str(Path(labels_path).resolve())
    if key not in _FEATURES:
        _FEATURES[key] = PlaytestFeature(Path(key), video)
    elif video and not _FEATURES[key].video:
        _FEATURES[key].video = video
    return _FEATURES[key]


def playtest_resolver(path: str) -> tuple[str, Feature] | None:
    """`/review/playtest/<stem>/...` -> (tien to, Feature). Chi nhan file data/eval/playtest/<stem>.json co that."""
    if not path.startswith(HUB_PREFIX):
        return None
    stem = path[len(HUB_PREFIX):].split("/", 1)[0]
    if not RE_STEM.match(stem) or ".." in stem:
        return None
    target = PLAYTEST_DIR / f"{stem}.json"
    if not target.is_file() or target.resolve().parent != PLAYTEST_DIR.resolve():
        return None
    video = VIDEO_DIR / f"{stem}.mp4"
    return f"{HUB_PREFIX}{stem}/", feature_for(target, str(video) if video.is_file() else None)


def _missing(data: dict) -> list[str]:
    """Viec con thieu cua mot file nhan: man chua verified, chua gan huong bai, chua co hang."""
    screens = data.get("screens") or []
    out = []
    if any(x.get("status") != "verified" for x in screens):
        out.append("màn chưa xác nhận")
    if not (data.get("plan") or {}).get("route"):
        out.append("hướng bài")
    if data.get("final_placement") is None:
        out.append("hạng")
    return out


def playtest_files() -> list[dict]:
    """Moi file nhan trong data/eval/playtest/ kem tien do (man verified / tong man) va viec con thieu, cho hub."""
    rows = []
    for f in sorted(PLAYTEST_DIR.glob("*.json")):
        try:
            missing = _missing(json.loads(f.read_text(encoding="utf-8")))
            rows.append({"stem": f.stem, **feature_for(f).summary(), "missing": missing})
        except (OSError, ValueError):
            rows.append({"stem": f.stem, "done": 0, "total": 0, "unit": "màn đã xác nhận", "missing": ["file lỗi"]})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Xem lại và sửa nhãn playtest trong trình duyệt")
    ap.add_argument("labels")
    ap.add_argument("--video", help="để chụp thêm ảnh cho offer chèn tay")
    ap.add_argument("--name-index", default="data/name_index.json")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)

    labels_path = Path(args.labels).resolve()
    if not labels_path.is_file():
        print(f"không thấy file nhãn: {labels_path}")
        return 1

    feature = feature_for(labels_path, args.video)
    feature.name_index = args.name_index
    return serve_feature(feature, args.port, f"Mở {{url}} để xem lại {labels_path.name}. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
