"""Bac hiem cua man chon loi (1 bac / 2 vang / 3 kim cuong) doc tu MAU icon the.

Khung the la skin (day leo), giong nhau o moi bac - bac chi hien o mau icon:
bac/xam, vang, tim-hong. Ba the cua mot luot chao luon cung bac (124/124 luot co
nhan, 2026-12-02), nen chi nhan khi CA BA icon cung ra mot bac: luc the dang mo
(icon toi, kim cuong trong nhu bac) hoac chuot dang de len mot the (icon sang
choi) thi ba o khong khop va tra None.

Do tren 12 video (moi 0,1 s tu luc mo man den 2 s sau luot chao dau): 1017 khung
ra bac, sai 0; con lai None. Khong chac thi None - nguoi goi phai doc chu.
"""

from __future__ import annotations

import cv2
import numpy as np

from .held_augments import card_icon

SLOTS = 3
BRIGHT_V = 140                 # chi xet diem sang cua icon, nen toi khong tinh
BRIGHT_SHARE = (0.05, 0.6)     # it hon: icon chua hien; nhieu hon: the bi chuot de len / khong phai the
GOLD_HUE = (12, 35)            # OpenCV hue 0-180
PRISMATIC_HUE = (125, 170)
GOLD_MIN = 0.5
PRISMATIC_MIN = 0.1
SILVER_GREY_MIN = 0.08
SILVER_GOLD_MAX = 0.05
SILVER_PRISMATIC_MAX = 0.03


def icon_rarity(icon: np.ndarray) -> int | None:
    """Bac cua MOT icon the, None neu khong chac."""
    hsv = cv2.cvtColor(icon, cv2.COLOR_BGR2HSV)
    h, s, v = (hsv[..., i].astype(np.int32) for i in range(3))
    bright = v > BRIGHT_V
    share = bright.mean() if bright.size else 0.0
    if not BRIGHT_SHARE[0] <= share <= BRIGHT_SHARE[1]:
        return None
    n = bright.sum()
    gold = ((h >= GOLD_HUE[0]) & (h <= GOLD_HUE[1]) & (s > 90) & bright).sum() / n
    prismatic = ((h >= PRISMATIC_HUE[0]) & (h <= PRISMATIC_HUE[1]) & (s > 40) & bright).sum() / n
    grey = ((s < 50) & bright).sum() / n
    if gold > GOLD_MIN:
        return 2
    if prismatic > PRISMATIC_MIN:
        return 3
    if grey > SILVER_GREY_MIN and gold < SILVER_GOLD_MAX and prismatic < SILVER_PRISMATIC_MAX:
        return 1
    return None


def screen_rarity(image: np.ndarray) -> int | None:
    """Bac cua ca man chon loi: ba o cung bac thi tra bac do, khong thi None."""
    found = {icon_rarity(card_icon(image, slot)) for slot in range(SLOTS)}
    return found.pop() if len(found) == 1 else None
