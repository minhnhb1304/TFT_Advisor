"""Test tìm khung máu của người chơi trong bảng 8 người (mốc M2).

Bảng 8 người **sắp xếp lại theo máu** sau mỗi vòng, nên ROI cố định đọc trúng
dòng nào là may rủi. Dòng của người chơi phóng to, số máu nằm trong một khung
viền vàng riêng — tìm khung đó bằng so mẫu. Vòng vàng quanh avatar KHÔNG phải
dấu người chơi (là người đang top 1): cách cũ đọc nhầm tên người đó.

Fixture: dải cột phải (x 1700–1900) của khung dev 1920×1080 thật —
minh_01 @1091 s (máu 78, dòng 4) và minh_02 @106 s (máu 100, dòng 8).
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from src.vision.player_row import find_player_row, hp_box

ROOT = Path(__file__).resolve().parent
W, H = 1920, 1080


def real_frame(name: str) -> np.ndarray:
    strip = cv2.imread(str(ROOT / "fixtures" / f"{name}_panel.jpg"))
    frame = np.full((H, W, 3), 25, np.uint8)
    frame[:, 1700:1900] = strip
    return frame


@pytest.mark.parametrize("name,row_top", [("minh_01_hp78", 341), ("minh_02_hp100", 741)])
def test_finds_the_player_box_on_real_frames(name: str, row_top: int):
    row = find_player_row(real_frame(name))
    assert row is not None and row.confident
    assert abs(row.y - row_top) <= 3


def test_box_is_the_digits_not_the_avatar():
    frame = real_frame("minh_01_hp78")
    box = hp_box(frame, find_player_row(frame))
    assert 20 <= box.shape[0] <= 40 and 30 <= box.shape[1] <= 60
    assert box.mean() < 90          # nen khung toi, chu trang it


def test_top1_gold_ring_alone_is_not_the_player():
    """Vòng vàng quanh avatar (người top 1) không đủ: không có khung máu thì None."""
    frame = np.full((H, W, 3), 25, np.uint8)
    cv2.circle(frame, (1880, 200), 24, (40, 190, 235), thickness=6)
    assert find_player_row(frame) is None


def test_empty_frame_is_not_a_crash():
    assert find_player_row(np.zeros((0, 0, 3), np.uint8)) is None
    assert find_player_row(None) is None


@pytest.mark.parametrize("width,height", [(1280, 720), (2560, 1440), (1728, 1080)])
def test_works_at_other_resolutions_and_16_10(width: int, height: int):
    """Mẫu đo ở 1080p: khung khác co theo chiều cao, 16:10 neo phải."""
    src = real_frame("minh_01_hp78")
    scale = height / H
    scaled = cv2.resize(src, (int(W * scale), height), interpolation=cv2.INTER_AREA)
    frame = np.full((height, width, 3), 25, np.uint8)
    sw = min(width, scaled.shape[1])
    frame[:, width - sw:] = scaled[:, scaled.shape[1] - sw:]
    row = find_player_row(frame)
    assert row is not None
    assert abs(row.y - 341 * scale) <= 4
