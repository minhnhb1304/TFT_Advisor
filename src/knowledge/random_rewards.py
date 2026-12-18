"""Loi thuong ngau nhien nhieu loai (data/augment_random_mixed.json): trung lap voi huong.

Loi xuc xac kieu Xuc Xac Ma Phap rai thuong qua vang/tuong, do va suc manh (bang loot 18.6) nen
khong hop rieng huong nao: plan_fit cho trung lap luc chon, va bo qua no trong loi da cam (ket qua
that da ra truoc lan chon sau; phan doc duoc - do - tu vao item_fit/core_fit qua state).
Thieu file -> loi: file nay doi diem, khong phai phan trinh bay.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "data" / "augment_random_mixed.json"


@lru_cache(maxsize=1)
def _names() -> frozenset[str]:
    return frozenset(json.loads(PATH.read_text(encoding="utf-8"))["augments"])


def is_mixed(api: str) -> bool:
    return api in _names()
