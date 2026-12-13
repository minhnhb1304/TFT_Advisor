"""Cache tang 2: `data/reason_llm/<video>.json` - ket qua Gemini theo tung payload (plan-reason-phrasing.md §Du lieu).

Khoa = sha1(payload chuan hoa + prompt_version + model): doi chu mau / prompt / model thi tu het gia tri
(man do tro thanh "truot cache" -> dung cau mau). Moi muc luu: raw (cac lan goi), output (ban cuoi dem di
kiem), vi pham, passed, latency. Server replay chi DOC file nay; chi `scripts/rewrite_reasons.py` ghi.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent.parent
CACHE_DIR = ROOT / "data" / "reason_llm"
VERSION = 1

_memo: dict[Path, tuple[int, dict[str, Any]]] = {}


def cache_key(payload: dict[str, Any], prompt_version: str, model: str) -> str:
    canon = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(f"{prompt_version}|{model}|{canon}".encode("utf-8")).hexdigest()


def cache_path(video: str, root: Path = CACHE_DIR) -> Path:
    return root / f"{video}.json"


def load(video: str, root: Path = CACHE_DIR) -> dict[str, Any]:
    """{key: entry}; thieu file / file hong -> {}. Nho theo mtime de server doc lai re."""
    path = cache_path(video, root)
    try:
        mtime = path.stat().st_mtime_ns
    except OSError:
        return {}
    hit = _memo.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data["entries"] if data.get("version") == VERSION else {}
    except (OSError, ValueError, KeyError, AttributeError):
        entries = {}
    _memo[path] = (mtime, entries)
    return entries


def save(video: str, entries: dict[str, Any], root: Path = CACHE_DIR) -> None:
    """Ghi qua file tam roi `replace`: khong bao gio de file do dang."""
    path = cache_path(video, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"version": VERSION, "video": video, "entries": entries}, fh, ensure_ascii=False,
                      indent=1, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    _memo.pop(path, None)
