"""Khoa so sanh "goi y vs lua chon nguoi choi" cua video held-out cho toi khi held-out da duoc cham.

Replay (web + PyQt) hien dau khop/lech giua goi y va loi nguoi choi chon; voi video held-out dieu do
cho tac gia nhin truoc ket qua truoc ngay dong bang. `heldout_locked` la mot cong tac chung:
  - video role "development" -> khong khoa;
  - video held-out (hoac khong co trong split, giong `freeze_guard`) -> khoa
    cho toi khi file danh dau `data/eval/heldout_scored.json` ton tai
    (do `scripts/eval_plan_advice.py --heldout --freeze-ok` ghi; module nay KHONG ghi file do).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPLIT_PATH = ROOT / "data" / "eval" / "split.json"
SCORED_MARKER = ROOT / "data" / "eval" / "heldout_scored.json"
FREEZE_DATE_TEXT = "21/12"
LOCK_NOTE = f"Video held-out: ẩn so sánh với lựa chọn người chơi tới khi chấm (sau {FREEZE_DATE_TEXT})"


def _roles(split_path: Path) -> dict[str, str]:
    try:
        split = json.loads(split_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {v["video_id"]: v.get("role", "heldout") for v in split.get("videos", []) if "video_id" in v}


def heldout_locked(video_id: str, split_path: Path | str = SPLIT_PATH,
                   marker_path: Path | str = SCORED_MARKER) -> bool:
    """True neu video la held-out va held-out chua duoc cham (chua co file danh dau)."""
    if _roles(Path(split_path)).get(video_id, "heldout") == "development":
        return False
    return not Path(marker_path).exists()
