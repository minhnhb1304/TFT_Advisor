"""Dai chenh diem dung chung cho live va replay - thuan Python, khong Qt (P0.1).

`gap` = diem tong the goi y - diem tong the duoc so, cung mot `Ranking`.
Nguong nam o config/ui_bands.yaml, KHONG hard-code: thieu hoac sai file thi bao
loi ro, khong roi ve mac dinh im lang (so tren man hinh phai truy duoc ve file).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "ui_bands.yaml"


class BandConfigError(RuntimeError):
    """config/ui_bands.yaml thieu, hong hoac nguong khong hop le."""


@dataclass(frozen=True)
class Band:
    key: str      # match | close | off | far
    label: str    # chu luon di kem mau
    mark: str     # hinh di kem mau (khong chi dua vao mau)


MATCH = Band("match", "Khớp", "✓")
CLOSE = Band("close", "Sát nút", "≈")
OFF = Band("off", "Lệch", "!")
FAR = Band("far", "Lệch xa", "!!")
BANDS = (MATCH, CLOSE, OFF, FAR)


@dataclass(frozen=True)
class Thresholds:
    close: float
    far: float


def load_thresholds(path: str | Path = CONFIG_PATH) -> Thresholds:
    path = Path(path)
    if not path.exists():
        raise BandConfigError(f"thiếu {path}: cần `close` và `far` (chạy scripts/calibrate_bands.py)")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise BandConfigError(f"{path} không phải YAML hợp lệ: {exc}") from exc
    if not isinstance(data, dict):
        raise BandConfigError(f"{path}: cần một bảng `close`, `far`")
    values: dict[str, float] = {}
    for key in ("close", "far"):
        raw = data.get(key)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise BandConfigError(f"{path}: `{key}` phải là số, đang là {raw!r}")
        values[key] = float(raw)
    if not 0 < values["close"] < values["far"]:
        raise BandConfigError(f"{path}: cần 0 < close < far, đang là {values['close']} / {values['far']}")
    return Thresholds(**values)


@lru_cache(maxsize=1)
def thresholds() -> Thresholds:
    return load_thresholds()


def band_of(gap: float, *, same_card: bool) -> Band:
    """Dai cua mot lua chon: chon dung the goi y -> Khop, con lai theo do chenh."""
    if same_card:
        return MATCH
    t = thresholds()
    gap = abs(gap)
    if gap < t.close:
        return CLOSE
    return OFF if gap < t.far else FAR


def is_clear_lead(top1_minus_top2: float) -> bool:
    """Live: chi noi bat the khi no vuot ro the ke (cung nguong `close` voi replay)."""
    return top1_minus_top2 >= thresholds().close
