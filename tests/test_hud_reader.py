"""Test bo doc HUD hud_reader (src/vision/hud_reader.py).

Kiem tra:
- Crop HUD tong hop (synthetic frame)
- Tat ca validation bounds:
  * gold: 0-999 (1000 bi tu choi)
  * level: 1-10 (11, 0 bi tu choi)
  * xp: 0-99 (100 bi tu choi)
  * hp: 0-100 (101, -1 bi tu choi)
  * stage: RE_STAGE (chuoi sai bi tu choi)
- bar_visible=False khi o gold la dia hinh / khong co thanh HUD
- Thieu ROI nem HudReadError ngay luc khoi tao
- Cac file config chua day du cac ROI can thiet
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pytest

from src.capture.regions import Region, ScreenRegions
from src.vision.hud_reader import (
    FRACTION_FIELDS,
    HUD_FIELDS,
    FieldRead,
    HudReadError,
    HudReader,
    HudReading,
)

cv2 = pytest.importorskip("cv2")

ROOT = Path(__file__).resolve().parent.parent


def _make_test_regions(exclude_field: str | None = None) -> ScreenRegions:
    """Tao ScreenRegions tren bo nho kich thuoc 1920x1080."""
    boxes = {
        "stage": (768, 5, 815, 34),
        "gold": (1022, 882, 1058, 910),
        "level": (348, 882, 415, 914),
        "xp": (455, 882, 520, 914),
        "hp": (1810, 265, 1860, 305),
    }
    if exclude_field:
        boxes.pop(exclude_field, None)

    return ScreenRegions(
        screens={
            "hud": {
                name: Region.from_pixels(*px, 1920, 1080)
                for name, px in boxes.items()
            }
        },
        blockers={},
        meta={"reference_size": [1920, 1080]},
    )


def _draw_player_hp_box(frame: np.ndarray, top: int = 380) -> None:
    """Dan khung so mau cua nguoi choi (mau that, cat tu khung dev) vao cot ben phai.

    O mau doc theo KHUNG RIENG cua dong nguoi choi chu khong theo ROI co dinh
    (bang 8 nguoi sap lai theo mau). Khung test vi the phai co khung do, neu
    khong bo doc se bao "khong thay khung mau" - dung nhu tren khung that.
    """
    tpl = cv2.imread(str(ROOT / "data" / "hp_box_templates" / "two_digit.png"), cv2.IMREAD_GRAYSCALE)
    th, tw = tpl.shape
    frame[top:top + th, 1771:1771 + tw] = cv2.cvtColor(tpl, cv2.COLOR_GRAY2BGR)


def _make_frame(bar_visible: bool = True, player_box: bool = True) -> np.ndarray:
    """Tao frame 1920x1080 co hoac khong co thanh HUD o o gold."""
    frame = np.full((1080, 1920, 3), 120, dtype=np.uint8)  # Nen xam trung tinh
    if player_box:
        _draw_player_hp_box(frame)

    if bar_visible:
        # To o gold: nen toi (den 0) va chu sang (trang 255) de thoa man hud_bar_present
        # gold box: (1022, 882, 1058, 910)
        frame[882:910, 1022:1058] = 0
        frame[890:905, 1030:1045] = 255

    return frame


def test_missing_roi_raises_at_construction() -> None:
    # Thieu field hp trong ScreenRegions phai nem HudReadError ngay
    regions = _make_test_regions(exclude_field="hp")
    with pytest.raises(HudReadError, match="thieu ROI 'hp'"):
        HudReader(regions)


def test_empty_frame_raises_hud_read_error() -> None:
    reader = HudReader(_make_test_regions(), call=lambda img: ["1"])
    with pytest.raises(HudReadError, match="khung hinh rong"):
        reader.read(np.zeros((0, 0, 3), dtype=np.uint8))

    with pytest.raises(HudReadError, match="khung hinh rong"):
        reader.read(None)  # type: ignore[arg-type]


def test_bar_visible_false_on_terrain_crop() -> None:
    # Frame khong co thanh HUD: o gold khong dat nguong tuong phan
    frame = _make_frame(bar_visible=False)
    reader = HudReader(_make_test_regions(), call=lambda img: ["10"])

    reading = reader.read(frame)
    assert reading.bar_visible is False

    # gold, level, xp phai bao present=False
    for field in ("gold", "level", "xp"):
        f_read = reading.get(field)  # type: ignore[arg-type]
        assert f_read.present is False
        assert f_read.value is None
        assert "thanh HUD không hiển thị" in f_read.reason


def test_validation_bounds_accepted_values() -> None:
    frame = _make_frame(bar_visible=True)

    # Fake OCR tra ve cac gia tri hop le cho tung field
    canned = {
        "stage": ["3-2"],
        "gold": ["50"],
        "level": ["7"],
        "xp": ["20"],
        "hp": ["85"],
    }
    # Dem luot goi theo thu tu HUD_FIELDS = ("stage", "gold", "level", "xp", "hp")
    call_idx = 0

    def fake_call(img: np.ndarray) -> list[str]:
        nonlocal call_idx
        field = HUD_FIELDS[call_idx % len(HUD_FIELDS)]
        call_idx += 1
        return canned[field]

    reader = HudReader(_make_test_regions(), call=fake_call)
    reader._bar_dx = 0.0    # chot san bo cuc: buoc do bo cuc goi OCR them, lech thu tu o tren
    reading = reader.read(frame)

    assert reading.bar_visible is True
    assert reading.get("stage").value == "3-2"
    assert reading.get("stage").present is True
    assert reading.get("stage").reason == "hợp lệ"

    assert reading.get("gold").value == 50
    assert reading.get("gold").present is True

    assert reading.get("level").value == 7
    assert reading.get("level").present is True

    assert reading.get("xp").value == 20
    assert reading.get("xp").present is True

    assert reading.get("hp").value == 85
    assert reading.get("hp").present is True


@pytest.mark.parametrize(
    ("field", "ocr_val", "expected_err_pattern"),
    [
        ("gold", "1000", "vàng ngoài khoảng"),
        ("gold", "-1", "vàng ngoài khoảng"),
        ("level", "11", "cấp độ ngoài khoảng"),
        ("level", "0", "cấp độ ngoài khoảng"),
        ("xp", "100", "kinh nghiệm ngoài khoảng"),
        ("hp", "105", "máu ngoài khoảng"),
        ("stage", "stage 2", "giai đoạn không khớp"),
        ("stage", "4/2", "giai đoạn không khớp"),
    ],
)
def test_validation_bounds_rejected_values(
    field: str,
    ocr_val: str,
    expected_err_pattern: str,
) -> None:
    frame = _make_frame(bar_visible=True)

    def fake_call(img: np.ndarray) -> list[str]:
        return [ocr_val]

    reader = HudReader(_make_test_regions(), call=fake_call)
    reading = reader.read(frame)

    f_read = reading.get(field)  # type: ignore[arg-type]
    assert f_read.value is None
    assert f_read.present is True
    assert expected_err_pattern in f_read.reason


def test_hud_reading_to_dict() -> None:
    field_reads = (
        FieldRead("stage", "4-2", "4-2", True, "hợp lệ", 5.2),
        FieldRead("gold", 50, "50", True, "hợp lệ", 4.1),
        FieldRead("level", 8, "Cap 8", True, "hợp lệ", 3.8),
        FieldRead("xp", 10, "10/60", True, "hợp lệ", 3.5),
        FieldRead("hp", 100, "100", True, "hợp lệ", 2.9),
    )
    reading = HudReading(fields=field_reads, _bar_visible=True)
    d = reading.to_dict()
    assert d["bar_visible"] is True
    assert d["fields"]["stage"]["value"] == "4-2"
    assert d["fields"]["gold"]["value"] == 50
    assert d["fields"]["gold"]["latency_ms"] == 4.1


@pytest.mark.parametrize(
    "cfg_path",
    [
        ROOT / "config" / "screen_regions.yaml",
        ROOT / "config" / "screen_regions.s7h-jHMpFmQ.yaml",
        ROOT / "config" / "screen_regions.5tshRxYLwv8.yaml",
    ],
)
def test_config_files_have_all_hud_regions(cfg_path: Path) -> None:
    if not cfg_path.exists():
        pytest.skip(f"{cfg_path} chua ton tai")
    regs = ScreenRegions.load(cfg_path)
    for field in HUD_FIELDS:
        if field in FRACTION_FIELDS:
            continue        # doc theo ty le khung, khong co trong config
        region = regs.region("hud", field)
        assert region.w > 0
        assert region.h > 0


# --- Thanh XP "hien_co/can" -----------------------------------------------------


def _read_xp_text(text: str):
    reader = HudReader(_make_test_regions(), call=lambda img: [text])
    reading = reader.read(_make_frame(bar_visible=True))
    return reading.get("xp"), reading.get("xp_needed")


@pytest.mark.parametrize("text", ["12/56", "12 / 56", "12|56", "12l56", r"12\56"])
def test_xp_bar_splits_current_and_needed(text: str) -> None:
    """Mau so la so cua client - OCR hay doc nham "/" nen chap nhan cac bien the."""
    xp, needed = _read_xp_text(text)
    assert (xp.value, needed.value) == (12, 56)
    assert needed.present is True


def test_xp_current_not_below_needed_is_a_misread() -> None:
    xp, needed = _read_xp_text("56/56")
    assert xp.value is None and needed.value is None
    assert "đọc nhầm" in xp.reason


def test_xp_without_denominator_keeps_current_only() -> None:
    xp, needed = _read_xp_text("20")
    assert xp.value == 20
    assert needed.value is None
    assert "mẫu số" in needed.reason


def test_hidden_bar_hides_xp_needed_too() -> None:
    reader = HudReader(_make_test_regions(), call=lambda img: ["12/56"])
    reading = reader.read(_make_frame(bar_visible=False))
    assert reading.get("xp_needed").present is False


# --- Chuỗi thắng/thua (M2) --------------------------------------------------


def _paint_streak_icon(frame: np.ndarray, hue: int) -> None:
    """Vẽ biểu tượng lửa: hue 10 ≈ cam (thắng), hue 100 ≈ xanh (thua)."""
    h, w = frame.shape[:2]
    x0, x1 = int(0.578 * w), int(0.591 * w)
    y0, y1 = int(0.812 * h), int(0.838 * h)
    patch = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    patch[:, :] = (hue, 200, 220)
    frame[y0:y1, x0:x1] = cv2.cvtColor(patch, cv2.COLOR_HSV2BGR)


def _streak_reader(text: str) -> HudReader:
    return HudReader(_make_test_regions(), call=lambda img: [text])


def test_streak_orange_icon_is_a_win_streak() -> None:
    frame = _make_frame()
    _paint_streak_icon(frame, hue=10)
    read = _streak_reader("3").read(frame).get("streak")
    assert read.value == 3
    assert "thắng" in read.reason


def test_streak_blue_icon_is_a_loss_streak() -> None:
    """Cùng con số, khác màu biểu tượng → khác dấu. Đo trên bản record 2026-09-16."""
    frame = _make_frame()
    _paint_streak_icon(frame, hue=100)
    read = _streak_reader("1").read(frame).get("streak")
    assert read.value == -1
    assert "thua" in read.reason


def test_streak_cache_sees_the_icon_colour() -> None:
    """Thua 1 -> thắng 1: ô số y hệt, chỉ màu lửa đổi — không được trả lại kết quả cũ."""
    reader = _streak_reader("1")
    lose, win = _make_frame(), _make_frame()
    _paint_streak_icon(lose, hue=100)
    _paint_streak_icon(win, hue=10)
    assert reader.read(lose).get("streak").value == -1
    assert reader.read(win).get("streak").value == 1


def test_streak_is_not_read_when_the_bar_is_hidden() -> None:
    """Thanh dưới ẩn (VOD giải, màn chọn lõi): không đọc nền bàn cờ thành số chuỗi."""
    frame = _make_frame(bar_visible=False)
    _paint_streak_icon(frame, hue=10)
    read = _streak_reader("5").read(frame).get("streak")
    assert read.value is None and read.present is False


def test_streak_without_icon_is_zero() -> None:
    read = _streak_reader("7").read(_make_frame()).get("streak")
    assert read.value == 0
    assert read.present is True


def test_stage_dot_is_read_as_dash() -> None:
    """16:10: OCR đọc gạch thành chấm ("4.2") — vẫn là vòng 4-2."""
    reader = HudReader(_make_test_regions(), call=lambda img: ["4.2"])
    assert reader._read_stage(np.full((30, 50, 3), 200, np.uint8), 0.0).value == "4-2"


def test_stage_one_is_read_from_the_shifted_box_only_for_stage_one() -> None:
    """Màn 1 thanh trên hẹp hơn, "1-4" lệch phải; ô lệch đó ở màn sau là biểu tượng, không nhận."""
    frame = _make_frame()
    assert HudReader(_make_test_regions(), call=lambda img: ["1-4"])._read_stage_one(frame, 0.0).value == "1-4"
    assert HudReader(_make_test_regions(), call=lambda img: ["3-1"])._read_stage_one(frame, 0.0) is None


def test_hp_without_player_box_is_reported_missing() -> None:
    """Không thấy khung máu thì bỏ trống, KHÔNG đọc ROI cố định — đó là máu người khác."""
    frame = _make_frame(player_box=False)
    read = HudReader(_make_test_regions(), call=lambda img: ["85"]).read(frame).get("hp")
    assert read.value is None
    assert read.present is False
    assert "khung máu" in read.reason


# --- bo cuc thanh duoi: 18.6 lech trai 105 px (BAR_LAYOUTS) ------------------


def _shifted_bar_frame(dx_px: int) -> np.ndarray:
    """Khung co thanh duoi lech dx_px; o XP that to mau 77 de nhan ra crop."""
    frame = _make_frame(bar_visible=False)
    frame[882:910, 1022 + dx_px:1058 + dx_px] = 0
    frame[890:905, 1030 + dx_px:1045 + dx_px] = 255
    frame[882:914, 455 + dx_px:520 + dx_px] = 77
    return frame


@pytest.mark.parametrize("dx_px", [0, -105])
def test_bar_layout_is_found_where_xp_reads_as_a_fraction(monkeypatch, dx_px: int) -> None:
    from src.vision import hud_reader as mod
    from src.vision.ocr_engine import DigitRead

    seen: list[bool] = []

    def fake_digits(crop: np.ndarray, **_: Any) -> DigitRead:
        is_xp = bool((crop == 77).mean() > 0.9)
        seen.append(is_xp)
        return DigitRead(text="2/20" if is_xp else "45%", value=2 if is_xp else 45, reason="")

    monkeypatch.setattr(mod, "read_digits", fake_digits)
    reader = HudReader(_make_test_regions(), call=lambda img: ["3-2"])
    reading = reader.read(_shifted_bar_frame(dx_px))

    assert reading.bar_visible is True
    assert reader._bar_dx == pytest.approx(dx_px / 1920)
    assert (reading.get("xp").value, reading.get("xp_needed").value) == (2, 20)


def test_bar_layout_stays_unlocked_while_xp_never_reads_as_a_fraction() -> None:
    reader = HudReader(_make_test_regions(), call=lambda img: ["45%"])
    reader.read(_make_frame(bar_visible=True))
    assert reader._bar_dx is None
