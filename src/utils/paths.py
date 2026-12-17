"""Duong dan ngoai repo (video ghi hinh), doi bang bien moi truong."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_VIDEO_DIR = r"D:\workspace\tft_record"


def video_dir() -> Path:
    """Thu muc video goc (khong nam trong repo); may khac dat TFT_VIDEO_DIR (audit C10)."""
    return Path(os.environ.get("TFT_VIDEO_DIR") or DEFAULT_VIDEO_DIR)
