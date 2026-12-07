"""Dai chenh diem + token + mau Wong (docs/ui-overhaul/shared-semantics.md, P0)."""

from __future__ import annotations

import colorsys

import pytest

from src.decision.scoring.plan_fit import PlanSettings
from src.decision.scoring.types import ScoringConfig
from src.replay import bands, theme
from src.replay.bands import BandConfigError, band_of, is_clear_lead, load_thresholds

# Nen chip tren video (src/replay/overlay.py): QColor(12, 12, 16, 225)
CHIP_BG = (12, 12, 16, 225)


def test_committed_bands_thresholds_locked():
    t = load_thresholds()
    assert (t.close, t.far) == (0.02, 0.10)      # chot 2026-12-03 tu dev; khong chinh sau 12-21


def test_committed_bands_boundaries():
    assert band_of(0.0199, same_card=False).key == "close"
    assert band_of(0.02, same_card=False).key == "off"
    assert band_of(0.0999, same_card=False).key == "off"
    assert band_of(0.10, same_card=False).key == "far"
    assert band_of(0.3, same_card=False).key == "far"


def test_same_card_is_always_match():
    for gap in (0.0, 0.05, 0.5):
        b = band_of(gap, same_card=True)
        assert (b.key, b.label, b.mark) == ("match", "Khớp", "✓")


def test_band_labels_and_marks():
    got = {b.key: (b.label, b.mark) for b in bands.BANDS}
    assert got == {"match": ("Khớp", "✓"), "close": ("Sát nút", "≈"),
                   "off": ("Lệch", "!"), "far": ("Lệch xa", "!!")}


def test_clear_lead_uses_close_threshold():
    assert not is_clear_lead(0.0199)
    assert is_clear_lead(0.02)


def test_missing_config_raises_clear_error(tmp_path):
    with pytest.raises(BandConfigError, match="ui_bands.yaml|thiếu"):
        load_thresholds(tmp_path / "ui_bands.yaml")


@pytest.mark.parametrize("text", ["close: 0.02\n", "close: abc\nfar: 0.1\n", "close: 0.1\nfar: 0.05\n",
                                  "[1, 2]\n", "close: 0.02\nfar: true\n"])
def test_invalid_config_raises(tmp_path, text):
    path = tmp_path / "ui_bands.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(BandConfigError):
        load_thresholds(path)


def test_every_plan_key_has_token():
    plans = PlanSettings.from_config(ScoringConfig.load(theme.WEIGHTS_PATH)).plans
    assert plans
    for p in plans:
        assert theme.PLAN_TOKENS[p.key] == p.token and p.token
        assert p.key in theme.PLAN_COLORS
    assert theme.PLAN_TOKENS == {"fast9": "F9", "fast8": "F8", "reroll": "R"}


def test_wong_plan_and_band_colors():
    assert theme.PLAN_COLORS == {"fast9": "#E69F00", "fast8": "#CC79A7",
                                 "reroll": "#56B4E9"}
    # Fast8/9: hai nua F9 | F8, khong mau rieng (luc cu trung dai "Khop")
    assert theme.plan_fills("fast89") == ("#E69F00", "#CC79A7")
    assert theme.plan_fills("reroll") == ("#56B4E9",)
    assert theme.plan_color("fast89") == "#E69F00"
    assert theme.BAND_COLORS["match"] not in theme.plan_fills("fast89")
    assert theme.BAND_COLORS == {"match": "#009E73", "close": theme.TEXT_2,
                                 "off": "#E69F00", "far": "#D55E00"}


def test_live_overlay_plan_colors_match_theme():
    """Overlay trong tran khong import replay nen giu ban sao: phai trung mau theme (hoc mau mot lan)."""
    from src.overlay.widgets import augment_panel

    live = {k: "#%02X%02X%02X" % rgb for k, rgb in augment_panel.PLAN_COLORS.items()}
    assert live == theme.PLAN_COLORS
    assert augment_panel.PLAN_SPLIT == theme.PLAN_SPLIT


def _hue(hex_color: str) -> tuple[float, float]:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, sat, _ = colorsys.rgb_to_hsv(r, g, b)
    return hue * 360, sat


def test_no_red_green_pair():
    arena = theme.PALETTES["arena"]
    colors = [*theme.PLAN_COLORS.values(), arena["OK"], arena["DANGER"],
              *(c for c in theme.BAND_COLORS.values() if c.startswith("#"))]
    reds = [c for c in colors if (_hue(c)[0] >= 345 or _hue(c)[0] <= 15) and _hue(c)[1] > 0.4]
    greens = [c for c in colors if 75 <= _hue(c)[0] <= 150 and _hue(c)[1] > 0.4]
    assert not (reds and greens), (reds, greens)


def test_contrast_helper_reference_values():
    assert theme.contrast("#000000", "#ffffff") == pytest.approx(21.0, rel=1e-3)
    assert theme.contrast("#ffffff", "#ffffff") == pytest.approx(1.0)
    assert theme.contrast("rgba(255,255,255,1.0)", (0, 0, 0, 255)) == pytest.approx(21.0, rel=1e-3)


@pytest.mark.parametrize("color", [*theme.PLAN_COLORS.values(), *theme.BAND_COLORS.values()])
def test_signal_colors_readable_on_chip(color):
    assert theme.contrast(color, CHIP_BG) >= 4.5
