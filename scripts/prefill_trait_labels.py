"""Dien san va cham nhan bang toc/he cua man chon loi.

    .venv\\Scripts\\python scripts\\prefill_trait_labels.py data\\eval\\playtest\\minh_06.json
    .venv\\Scripts\\python scripts\\prefill_trait_labels.py data\\eval\\playtest\\*.json --score

Moc thoi gian: `at_s` cua offer DAU - luc bo doc lay toc/he dua vao goi y. Trong luc
chon loi nguoi choi van xep lai ban co duoc, nen nhan phai gan voi mot moc cu the.

Dien san: man verified chua co `traits` -> doc bang bo doc that (OcrCardReader), luu
anh bang phong to x2 de kiem, `traits_checked` = false. Nguoi choi sua va danh dau
"da kiem" trong scripts/review_playtest_labels.py. Man da co `traits` khong bi ghi de.

--score: doc lai o cung moc va cham voi cac man `traits_checked` (row recall, dong
thua, dung so luong). Ban may dien san KHONG bao gio duoc tinh la dap an.
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.capture.regions import ScreenRegions  # noqa: E402
from src.capture.video_source import VideoFrameSource  # noqa: E402
from src.eval.playtest_labels import from_dict, save  # noqa: E402
from src.eval.playtest_metrics import TraitReport, score_traits  # noqa: E402
from src.knowledge.name_index import NameIndex  # noqa: E402
from src.live.card_reader import OcrCardReader  # noqa: E402
from src.vision.hud_reader import DEFAULT_REGIONS  # noqa: E402

VIDEO_DIR = Path("D:/workspace/tft_record")
ZOOM = 2


def _video(video: str) -> Path:
    return Path(video) if Path(video).is_absolute() else VIDEO_DIR / video


def prefill(labels_path: Path, reader: OcrCardReader, regions: ScreenRegions) -> int:
    import cv2

    labels = from_dict(json.loads(labels_path.read_text(encoding="utf-8")))
    src = VideoFrameSource(_video(labels.video))
    out_dir = labels_path.parent / "snapshots" / labels_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    filled = 0
    for screen in labels.screens:
        if not screen.verified or screen.traits is not None or not screen.offers:
            continue
        at_s = screen.offers[0].at_s
        frame = src.grab(at_s)
        if frame is None:
            print(f"  {screen.stage} @{at_s:.2f}s: không lấy được khung")
            continue
        crop = regions.crop(frame.image, "hud", "traits")
        target = out_dir / f"traits_{at_s:07.2f}_{screen.stage}.png"
        cv2.imwrite(str(target), cv2.resize(crop, None, fx=ZOOM, fy=ZOOM, interpolation=cv2.INTER_CUBIC))
        screen.traits = reader.read_traits(frame.image)
        screen.traits_snapshot = target.resolve().relative_to(ROOT).as_posix()
        screen.traits_checked = False
        filled += 1
        print(f"  {screen.stage} @{at_s:.2f}s: {screen.traits}")
    if filled:
        save(labels, labels_path)
    return filled


def score(paths: list[Path], reader: OcrCardReader) -> TraitReport:
    report = TraitReport()
    for labels_path in paths:
        labels = from_dict(json.loads(labels_path.read_text(encoding="utf-8")))
        checked = [s for s in labels.screens if s.traits_checked and s.offers]
        if not checked:
            continue
        src = VideoFrameSource(_video(labels.video))
        for screen in checked:
            frame = src.grab(screen.offers[0].at_s)
            read = reader.read_traits(frame.image) if frame is not None else {}
            score_traits(report, f"{labels_path.stem} {screen.stage}", screen.traits or {}, read)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Điền sẵn / chấm nhãn bảng tộc/hệ")
    ap.add_argument("labels", nargs="+", help="file nhãn (chấp nhận glob)")
    ap.add_argument("--score", action="store_true", help="chấm bộ đọc với các màn đã kiểm")
    ap.add_argument("--name-index", default="data/name_index.json")
    args = ap.parse_args(argv)

    paths = sorted({Path(p).resolve() for pat in args.labels for p in (glob.glob(pat) or [pat])})
    regions = ScreenRegions.load(DEFAULT_REGIONS)
    reader = OcrCardReader(regions, NameIndex.load(args.name_index))

    if args.score:
        print(json.dumps(score(paths, reader).to_dict(), ensure_ascii=False, indent=2))
        return 0
    for path in paths:
        print(path.name)
        print(f"  điền sẵn {prefill(path, reader, regions)} màn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
