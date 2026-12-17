"""Doc data/eval/split.json: vai tro va patch du lieu cua tung video."""

from __future__ import annotations

import json
from pathlib import Path

DEFAULT_SPLIT = "data/eval/split.json"


def data_patch_for(video_id: str, split_path: str | Path = DEFAULT_SPLIT) -> str | None:
    """Patch du lieu dung de cham video nay, None neu video khong co trong split.

    None nghia la dung du lieu hien tai - dung cho video demo hoac ban ghi moi
    chua vao bo danh gia, KHONG dung cho video da co trong split.
    """
    path = Path(split_path)
    if not path.exists():
        return None
    for video in json.loads(path.read_text(encoding="utf-8"))["videos"]:
        if video["video_id"] == video_id:
            return video["data_patch"]
    return None


# Dau "held-out da cham": eval_plan_advice --heldout --freeze-ok ghi sau lan chay thanh cong.
# Co dau thi trang duyet playtest tu choi luu nhan cua video held-out (nhan khong duoc doi sau khi cham).
HELDOUT_MARKER = "data/eval/heldout_scored.json"


def video_role(video_id: str, split_path: str | Path = DEFAULT_SPLIT) -> str | None:
    """Vai tro (development / heldout_...) cua video trong split, None neu khong co."""
    path = Path(split_path)
    if not path.exists():
        return None
    for video in json.loads(path.read_text(encoding="utf-8"))["videos"]:
        if video["video_id"] == video_id:
            return video.get("role", "heldout")
    return None


def heldout_scored(marker: str | Path = HELDOUT_MARKER) -> dict | None:
    """Noi dung dau held-out da cham, None neu chua cham. File hong cung coi la DA cham."""
    path = Path(marker)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"error": f"không đọc được {path.as_posix()}"}


def mark_heldout_scored(videos: list[str], run_file: str, created_utc: str,
                        marker: str | Path = HELDOUT_MARKER) -> None:
    """Ghi (cong don) dau held-out da cham: lan chay, video da cham."""
    path = Path(marker)
    old = heldout_scored(path) or {}
    runs = [r for r in old.get("runs", []) if isinstance(r, dict)]
    runs.append({"created_utc": created_utc, "run_file": run_file, "videos": sorted(videos)})
    data = {"scored": True, "videos": sorted({v for r in runs for v in r["videos"]}), "runs": runs}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
