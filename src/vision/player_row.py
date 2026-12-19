"""Tim O MAU CUA NGUOI CHOI trong bang 8 nguoi ben phai man hinh (moc M2).

Vi sao can: bang 8 nguoi SAP XEP LAI THEO MAU sau moi vong. Mot ROI co dinh
doc trung dong nao do tuy luc - do dung la loi da do duoc tren ban record
2026-09-16: `hud_acc[hp]` chi 0,27-0,36, va hai lan doc ra mau cua nguoi khac
(88 thay vi 78; 93 thay vi 73).

Dau hieu nhan dien (do 2026-12-19 tren ca 28 video co nhan): dong cua nguoi
choi PHONG TO, khong co ten, so mau nam trong mot KHUNG RIENG vien vang hai net
co mui nhon ben trai. Bay dong con lai chi co ten + o so nho, khong vien.
Cach cu "vong vang quanh avatar" sai tren 18.6: vong vang la dau cua nguoi
DANG TOP 1, nen doc nham ten nguoi do ("Hattoria") hoac khong thay gi -
held-out chi dung 0,77.

Cach doc: so mau (template matching) khung do tren cot avatar, mot mau cho
khung 2 chu so va mot cho khung "100" (rong hon ~13 px). Mau cat tu khung
DEV (minh_01 @1091 s, minh_02 @106 s); phan so ben trong bi che (mask) nen
mau khong phu thuoc gia tri mau. Khong khop du (panel bi che, chuyen canh)
thi tra None - goi ben bo trong, khong doan bua.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from ..capture.regions import ScreenRegions, anchor_x

TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "data" / "hp_box_templates"
# (file, cot dau - cot cuoi cua vung so bi che) - do tren mau 1080p
TEMPLATES = (("two_digit.png", 18, 52), ("hundred.png", 14, 64))
DIGIT_ROWS = (12, 36)               # hang cua vung so trong mau (bi che)

# Vung tim theo ty le khung 16:9, neo phai: cot o mau + avatar; bo vung chu chay tren/duoi.
SEARCH_COLUMN = (0.8958, 0.9792)    # x 1720-1880 tren khung 1920
PANEL_ROWS = (0.10, 0.92)
# Do tren 1230 khung (28 video): khop dung 0,6-1,0; vi tri khac <= 0,55.
MIN_SCORE = 0.6
# O so ben trong khung (px o 1080p, tinh tu goc trai-tren cua khung khop)
INNER_TOP, INNER_BOTTOM, INNER_LEFT, INNER_RIGHT_PAD = 8, 40, 10, 4


@dataclass(frozen=True)
class PlayerRow:
    """Khung so mau cua nguoi choi (toa do tren khung goc)."""

    x: int
    y: int
    width: int
    height: int
    score: float
    scale: float = 1.0

    @property
    def center_y(self) -> int:
        return self.y + self.height // 2

    @property
    def confident(self) -> bool:
        return self.score >= MIN_SCORE


@lru_cache(maxsize=1)
def _templates() -> tuple[tuple[np.ndarray, np.ndarray], ...]:
    import cv2  # noqa: PLC0415

    out = []
    for name, mx0, mx1 in TEMPLATES:
        tpl = cv2.imread(str(TEMPLATE_DIR / name), cv2.IMREAD_GRAYSCALE)
        if tpl is None:
            raise FileNotFoundError(f"thiếu mẫu khung máu {TEMPLATE_DIR / name}")
        mask = np.full(tpl.shape, 255, np.uint8)
        mask[DIGIT_ROWS[0]:DIGIT_ROWS[1], mx0:mx1] = 0
        out.append((tpl, mask))
    return tuple(out)


def find_player_row(image: np.ndarray, regions: ScreenRegions | None = None) -> PlayerRow | None:
    """Tra ve khung so mau cua nguoi choi, hoac None neu khong khop du."""
    import cv2  # noqa: PLC0415

    if image is None or image.size == 0 or image.ndim != 3:
        return None
    h, w = image.shape[:2]
    y0, y1 = int(PANEL_ROWS[0] * h), int(PANEL_ROWS[1] * h)
    x0, x1 = (int(anchor_x(v, w, h, "right")) for v in SEARCH_COLUMN)
    strip = image[y0:y1, x0:x1]
    if strip.size == 0:
        return None
    scale = h / 1080.0                  # UI co theo chieu cao; mau do o 1080p
    gray = cv2.cvtColor(strip, cv2.COLOR_BGR2GRAY)
    if abs(scale - 1.0) > 1e-3:
        gray = cv2.resize(gray, None, fx=1 / scale, fy=1 / scale, interpolation=cv2.INTER_AREA)

    best: PlayerRow | None = None
    for tpl, mask in _templates():
        if gray.shape[0] < tpl.shape[0] or gray.shape[1] < tpl.shape[1]:
            continue
        res = cv2.matchTemplate(gray, tpl, cv2.TM_CCOEFF_NORMED, mask=mask)
        res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
        _, score, _, (lx, ly) = cv2.minMaxLoc(res)
        if best is None or score > best.score:
            th, tw = tpl.shape
            best = PlayerRow(x=x0 + int(lx * scale), y=y0 + int(ly * scale), width=int(tw * scale),
                             height=int(th * scale), score=float(score), scale=scale)
    return best if best is not None and best.confident else None


def hp_box(image: np.ndarray, row: PlayerRow) -> np.ndarray:
    """Cat o so mau ben trong khung."""
    h, w = image.shape[:2]
    s = row.scale
    top = max(0, row.y + int(INNER_TOP * s))
    bottom = min(h, row.y + int(INNER_BOTTOM * s))
    left = max(0, row.x + int(INNER_LEFT * s))
    right = min(w, row.x + row.width - int(INNER_RIGHT_PAD * s))
    return image[top:bottom, left:right]
