"""TFT Advisory Agent - trinh xem lai ban record kem co van.

    .venv\\Scripts\\python run_replay.py --video "D:\\tft_records\\van1.mp4"
    .venv\\Scripts\\python run_replay.py --video <file> --card-reader ocr|gemini|hybrid  (mac dinh ocr)
    .venv\\Scripts\\python run_replay.py --web [--video <file>] [--port 8772] [--no-browser] [--trust-cache]  (ban web, docs/replay-web)

Tu moc M1 (docs/playtest-fixes/core-session.md), file nay chi con la VO:
toan bo phan quyet dinh nam trong `src/live/LiveSession` - dung lop ma vo live
(overlay trong tran) se dung. Nho the hanh vi tren ban record bang hanh vi
trong tran, va mot lan sua loi doc the co hieu luc cho ca hai.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Xem lại bản record kèm cố vấn lõi")
    ap.add_argument("--video", "-v", help="đường dẫn video (.mp4, .mkv)")
    ap.add_argument("--regions", default="config/screen_regions.yaml")
    ap.add_argument("--card-reader", choices=("ocr", "gemini", "hybrid"), default="ocr")
    ap.add_argument("--analysis-fps", type=float, default=5.0,
                    help="số lần đọc mỗi giây video khi đang phát")
    ap.add_argument("--patch", default="auto",
                    help="patch dữ liệu: auto = theo data/eval/split.json (video ngoài split dùng dữ liệu hiện tại)")
    ap.add_argument("--palette", default="uupm-devtool",
                    help="bảng màu của theme tối (theme sáng có token riêng): uupm-devtool (mặc định), arena, neon, ember, citrus, magenta, hextech, geist, linear, semi, teal, violet, uupm-gaming")
    ap.add_argument("--theme", choices=("system", "light", "dark"), default=None,
                    help="giao diện: system (theo hệ thống) | light | dark; bỏ trống = lựa chọn đã lưu (phím T đổi lúc chạy)")
    ap.add_argument("--web", action="store_true", help="bản web chạy local (docs/replay-web); không cờ này = replay PyQt")
    ap.add_argument("--port", type=int, default=8772, help="cổng của bản web (chỉ 127.0.0.1)")
    ap.add_argument("--no-browser", action="store_true", help="bản web: không tự mở trình duyệt")
    ap.add_argument("--trust-cache", action="store_true",
                    help="bản web: nạp cache khớp video+patch+bộ đọc dù code/dữ liệu đã đổi (pill ghi 'cache cũ'); dùng cho buổi demo")
    args = ap.parse_args(argv)
    # Duong dan trong src/ tuong doi voi goc repo: chay tu thu muc khac van dung (audit A2).
    if args.video:
        args.video = str(Path(args.video).resolve())
    os.chdir(ROOT)

    if args.web:
        return _web(args)

    from PyQt6 import QtWidgets  # noqa: PLC0415 - nap tre de --help khong can Qt

    from src.replay.window import ReplayWindow  # noqa: PLC0415

    app = QtWidgets.QApplication(sys.argv)
    video = args.video
    if not video:
        video, _ = QtWidgets.QFileDialog.getOpenFileName(
            None, "Chọn video trận đấu", str(ROOT), "Video (*.mp4 *.mkv *.avi *.mov)"
        )
        if not video:
            print("Chưa chọn video nào.")
            return 0

    window = ReplayWindow(
        video,
        regions_path=args.regions,
        card_reader=args.card_reader,
        analysis_fps=args.analysis_fps,
        palette=args.palette,
        patch=args.patch,
        theme_mode=args.theme,
    )
    window.show()
    window.raise_()
    window.activateWindow()
    return app.exec()


def _web(args: argparse.Namespace) -> int:
    """Ban web: khong nap Qt. Mo san `--video` neu co, con lai chon trong trang."""
    from src.replay_web.server import serve  # noqa: PLC0415
    from src.replay_web.service import ReplayService  # noqa: PLC0415

    service = ReplayService(regions_path=args.regions, card_reader=args.card_reader,
                            analysis_fps=args.analysis_fps, patch=args.patch, trust_cache=args.trust_cache)
    if args.video:
        try:
            service.open(args.video)
        except ValueError as exc:
            print(f"Không mở được video: {exc}")
    return serve(service, args.port, no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
