"""P6: theme sang / toi / theo he thong cho cua so replay (docs/ui-overhaul/visual-polish.md).

Tuong phan cua MOI cap chu / nen o CA HAI theme, ThemeManager (QSS + palette + tin hieu), widget tu ve
doi mau (pixel test), phim T, luu lua chon, va bo cuc L1-L9 (QTest, offscreen).
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import cv2
import numpy as np
import pytest
from PyQt6 import QtCore, QtGui, QtTest, QtWidgets

from src.replay import theme, theming, widgets
from src.replay.bands import FAR, OFF
from src.replay.scan import ScreenMarker

MODES = ("dark", "light")
# (che do, bang mau): theme sang chi co mot bang (uupm-analytics); theme toi: devtool (mac dinh cua cua so), arena, gaming.
VARIANTS = [("dark", "uupm-devtool"), ("light", "uupm-analytics"), ("dark", "arena"), ("dark", "uupm-gaming")]


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def mode_of(app):
    """`mode_of("light")` doi che do mau hieu luc; tra ve dong bo dark khi test xong (khong ro ri sang test khac)."""
    def switch(mode: str) -> None:
        theme.set_mode(mode)

    yield switch
    theme.set_mode("dark")
    app.setPalette(theming.build_palette("dark"))
    QtGui.QGuiApplication.styleHints().setColorScheme(QtCore.Qt.ColorScheme.Unknown)


@pytest.fixture
def variant_of(mode_of):
    """`variant_of(("dark", "uupm-gaming"))` ap bang mau + che do; tra ve mac dinh khi test xong."""
    def switch(variant) -> None:
        mode, name = variant
        if mode == "dark":
            theme.apply(name)
        mode_of(mode)

    yield switch
    theme.apply("arena")


def _ratio(fg, bgs):
    return min(theme.contrast(fg, bg) for bg in bgs)


# -- tuong phan: chu >= 4,5:1, vien / cham >= 3:1, trong CA HAI theme ---------------------------------

@pytest.mark.parametrize("variant", VARIANTS)
def test_text_tokens_are_readable_on_every_surface(variant, variant_of):
    variant_of(variant)
    mode = variant[0]
    c = theme.C
    surfaces = [c.BG, c.SURFACE_1, c.SURFACE_2]
    for name in ("TEXT", "TEXT_2", "TEXT_MUTED"):
        assert _ratio(getattr(c, name), surfaces) >= 4.5, (mode, name)


@pytest.mark.parametrize("variant", VARIANTS)
def test_ink_colors_are_readable_on_cards(variant, variant_of):
    variant_of(variant)
    mode = variant[0]
    c = theme.C
    cards = [c.SURFACE_1, c.SURFACE_2]
    inks = {name: getattr(c, name) for name in ("ACCENT_INK", "WARN_INK", "OK_INK", "DANGER_INK")}
    inks |= {f"tier {k or '-'}": v for k, v in c.TIER_COLORS.items()}
    inks |= {f"band {k}": theme.band_ink(k) for k in theme.BAND_COLORS}
    inks |= {f"plan {k}": theme.ink(v) for k, v in theme.PLAN_COLORS.items() if not (mode == "light" and k == "cash")}
    for name, color in inks.items():
        assert _ratio(color, cards) >= 4.5, (mode, name, color)


@pytest.mark.parametrize("variant", VARIANTS)
def test_filled_buttons_and_wong_chips_have_readable_text(variant, variant_of):
    variant_of(variant)
    mode = variant[0]
    c = theme.C
    assert theme.contrast(c.ON_ACCENT, c.ACCENT) >= 4.5
    assert theme.contrast(c.ON_WARN, c.WARN) >= 4.5
    for key, fill in theme.PLAN_COLORS.items():           # chip Wong: chu den tren nen Wong, giong nhau o hai theme
        assert theme.contrast(theme.CHIP_TEXT, fill) >= 4.5, key


@pytest.mark.parametrize("variant", VARIANTS)
def test_borders_dots_and_playhead_meet_non_text_contrast(variant, variant_of):
    variant_of(variant)
    mode = variant[0]
    c = theme.C
    assert _ratio(c.BORDER_STRONG, [c.BG, c.SURFACE_1, c.SURFACE_2]) >= 3        # vien nut / o chon
    dots = [theme.band_ink(k) for k in theme.BAND_COLORS] + [theme.DOT_UNKNOWN]
    for color in dots:                                                             # cham man tren thanh tua
        assert _ratio(color, [c.SURFACE_1, c.SURFACE_3]) >= 3, (mode, color)
    # Phan da xem: xam trung tinh (khong phai accent). Cham co vien SURFACE_1 2 px: vien phai tach duoc
    # khoi phan da xem VA cham phai tach duoc khoi vien -> moi cham doc ro tren ca phan da xem lan chua xem.
    assert theme.contrast(c.PROGRESS, c.SURFACE_3) >= 3
    assert theme.contrast(c.PROGRESS, c.SURFACE_1) >= 3                             # vien cham vs phan da xem
    assert c.PROGRESS != c.ACCENT
    for color in dots:
        assert theme.contrast(color, c.SURFACE_1) >= 3, (mode, color)               # cham vs vien
    assert theme.contrast(c.TEXT, c.SURFACE_3) >= 3                                 # vach vi tri


def test_light_ink_colors_follow_the_research_table(mode_of):
    mode_of("light")
    assert [theme.ink(c) for c in ("#E69F00", "#CC79A7", "#56B4E9", "#009E73", "#D55E00")] == [
        "#976800", "#B94786", "#1777AE", "#007F5D", "#BB5300"]
    assert theme.ink("#F0E442") == theme.C.TEXT_2          # vang $ chi la nen chip, khong co ban chu


def test_wong_hues_stay_fixed_and_media_stays_dark(mode_of):
    mode_of("light")
    assert theme.PLAN_COLORS["fast9"] == "#E69F00" and theme.plan_color("cash") == "#F0E442"
    assert theme.MEDIA_BG.lower() < "#202020"               # vung video toi o theme sang
    assert theme.contrast("#ffffff", theme.MEDIA_BG) >= 15


# -- ThemeManager -------------------------------------------------------------------------------------

def test_set_mode_switches_qss_palette_and_signal(app, mode_of):
    manager = theming.ThemeManager(mode="dark")
    seen = []
    manager.changed.connect(seen.append)
    dark_qss = theme.qss()
    manager.set_mode("light", save=False)
    assert manager.effective == "light" and theme.MODE == "light" and seen == ["light"]
    assert theme.qss() != dark_qss and theme.TOKENS["light"]["BG"] in theme.qss()
    assert theme.TOKENS["dark"]["BG"] not in theme.qss()
    assert app.palette().color(QtGui.QPalette.ColorRole.Window).name().lower() == theme.TOKENS["light"]["BG"].lower()
    manager.set_mode("dark", save=False)
    assert app.palette().color(QtGui.QPalette.ColorRole.Window).name().lower() == theme.TOKENS["dark"]["BG"].lower()


def test_system_mode_follows_the_color_scheme(app, mode_of, monkeypatch):
    manager = theming.ThemeManager(mode="system")
    monkeypatch.setattr(manager, "_detect_system", lambda: "light")
    manager._refresh()
    assert manager.effective == "light"
    monkeypatch.setattr(manager, "_detect_system", lambda: "dark")
    seen = []
    manager.changed.connect(seen.append)
    manager._on_system_scheme()                            # tin hieu he thong -> doc lai SAU mot nhip (palette moi cap nhat)
    assert seen == []
    QtTest.QTest.qWait(30)
    assert manager.effective == "dark" and seen == ["dark"]


def test_manager_is_light_or_dark_only_and_cycles(mode_of):
    manager = theming.ThemeManager(mode="system")
    order = [manager.cycle() for _ in range(4)]
    assert order == ["light", "dark", "system", "light"]
    assert manager.effective in ("light", "dark")
    with pytest.raises(ValueError):
        manager.set_mode("sepia")


def test_choice_is_persisted_and_reloaded(tmp_path, mode_of):
    path = tmp_path / "ui.ini"
    theming.ThemeManager(mode="dark", prefs_path=path).set_mode("light")
    assert theming.load_mode(path) == "light"
    assert theming.ThemeManager(prefs_path=path).mode == "light"          # khong truyen mode -> doc lua chon da luu
    assert theming.load_mode(tmp_path / "missing.ini") == "system"
    (tmp_path / "bad.ini").write_text("[replay]\ntheme=neon\n", encoding="utf-8")
    assert theming.load_mode(tmp_path / "bad.ini") == "system"


# -- widget tu ve doi mau theo theme (pixel) -----------------------------------------------------------

def _pixel(widget, x, y):
    return QtGui.QColor(widget.grab().toImage().pixel(x, y)).name().lower()


@pytest.mark.parametrize("mode", MODES)
def test_timeline_repaints_with_the_theme_tokens(app, mode_of, mode):
    tl = widgets.Timeline()
    tl.resize(400, 32)
    tl.set_data(100.0, [50.0], [])
    tl.set_bands([OFF])
    tl.set_position(80.0)
    mode_of(mode)
    c = theme.C
    mid = tl.height() // 2
    assert _pixel(tl, 360, mid) == QtGui.QColor(theme.qcolor(c.SURFACE_3)).name().lower()        # vach chua xem
    assert _pixel(tl, 100, mid) == QtGui.QColor(theme.qcolor(c.PROGRESS)).name().lower()           # vach da xem
    assert _pixel(tl, 200, mid) == QtGui.QColor(theme.qcolor(theme.band_ink("off"))).name().lower()   # cham man
    head = QtGui.QColor(tl.grab().toImage().pixel(320, mid - 9))                                 # vach vi tri
    assert head.lightness() < 100 if mode == "light" else head.lightness() > 150


def test_same_widget_changes_pixels_when_theme_flips(app, mode_of):
    bar = widgets.ScoreBar()
    bar.resize(100, 6)
    bar.set_data(0.0, theme.C.ACCENT_INK)
    mode_of("dark")
    dark = _pixel(bar, 50, 3)
    mode_of("light")
    assert _pixel(bar, 50, 3) != dark


# -- cua so: nut theme, phim T, bo cuc L1-L9 -----------------------------------------------------------

@pytest.fixture(scope="module")
def video(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("vid") / "syn_02.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 90))
    for _ in range(900):
        writer.write(np.zeros((90, 160, 3), np.uint8))
    writer.release()
    return path


@pytest.fixture
def win(app, video, mode_of):
    from src.replay.window import ReplayWindow

    window = ReplayWindow(video, card_reader="ocr", theme_mode="dark")
    window.show()
    window.scan_worker.wait()
    app.processEvents()
    window._set_markers([ScreenMarker(10.0, 20.0, "3-2"), ScreenMarker(40.0, 50.0, "4-2")])
    yield window
    window.close()


def test_t_key_cycles_theme_and_updates_icon_button_and_qss(win):
    assert win.theme.mode == "dark" and win.btn_theme.text() == "" and not win.btn_theme.icon().isNull()
    assert win.btn_theme.toolTip() == "Theme [T]"                               # K3: nut chi co icon
    seen = []
    for expected, label in (("system", "Tự động"), ("light", "Sáng"), ("dark", "Tối")):
        QtTest.QTest.keyClick(win, QtCore.Qt.Key.Key_T)
        QtTest.QTest.qWait(30)
        seen.append(win.theme.mode)
        assert win.theme.mode == expected and label in win.btn_theme.accessibleName()
        assert win.btn_theme.text() == "" and not win.btn_theme.icon().isNull()
    assert seen == ["system", "light", "dark"]


def test_light_theme_restyles_window_qss_and_data_driven_widgets(win):
    win.theme.set_mode("light", save=False)
    assert theme.TOKENS["light"]["BG"] in win.styleSheet()
    assert "#F8FAFC" in win.styleSheet() and theme.TOKENS["dark"]["BG"] not in win.styleSheet()
    assert theme.TOKENS["light"]["SURFACE_1"] in win.columns[0].styleSheet()                 # mau theo du lieu ap lai
    assert "#1E3A8A" in win.bubble.styleSheet()
    win.theme.set_mode("dark", save=False)
    assert "#1E3A8A" not in win.bubble.styleSheet()


def test_theme_choice_persists_through_the_window(win, tmp_path):
    win.theme.set_mode("light")
    assert theming.load_mode() == "light"                  # PREFS_PATH da bi conftest doi sang thu muc tam


def test_key_help_lists_theme_key():
    from src.replay.window import KEY_HELP

    assert "T" in [k for k, _ in KEY_HELP]


def test_video_box_follows_the_frame_aspect_without_empty_bands(win):
    box = win.video_label
    box.set_aspect(1920, 1080)
    assert box.heightForWidth(900) == round(900 * 1080 / 1920)
    assert box.hasHeightForWidth() and box.aspect == pytest.approx(16 / 9)
    win.resize(1440, 860)
    QtTest.QTest.qWait(50)
    assert abs(box.width() / box.height() - box.aspect) < 0.03          # khong dai den trong
    assert win.left_host.maximumWidth() < win.centralWidget().width()    # phan thua nhuong cot phai


def test_one_timeline_under_the_video_and_no_header_markers(win):
    from src.replay import widgets as w

    assert len(win.findChildren(w.Timeline)) == 1
    assert win.timeline.parent() is win.controls and not hasattr(win, "markers_box") and not hasattr(win, "slider")
    header_buttons = [b.text() for b in win._nav.findChildren(QtWidgets.QPushButton)]
    assert not any("(" in t and ":" in t for t in header_buttons)       # khong con nut "3-2 (11:03)"
    assert win.timeline.rounds == [10.0, 40.0]


def test_click_dot_jumps_to_that_screen_and_drag_seeks(win):
    tl = win.timeline
    tl.resize(400, 32)
    tl.set_data(win.duration_s, [10.0, 40.0], [])
    x = int(tl._x(40.0))
    QtTest.QTest.mouseClick(tl, QtCore.Qt.MouseButton.LeftButton, pos=QtCore.QPoint(x, 16))
    assert win.screen_index == 1
    QtTest.QTest.mouseClick(tl, QtCore.Qt.MouseButton.LeftButton, pos=QtCore.QPoint(tl.width() - 5, 16))
    assert win.frame_index / win.fps > 25.0                              # bam nen thanh = tua


def test_typography_spacing_and_control_sizes(win):
    assert theme.TYPE == {"caption": 12, "body": 14, "title": 16, "display": 22}
    assert f"font-size: {theme.TYPE['title']}px" in win.bubble.styleSheet() and "font-weight: 600" in win.bubble.styleSheet()
    assert all(b.height() == 32 for b in win.tabs._buttons)
    for button in (win.btn_next, win.btn_explain, win.btn_back, win.btn_fwd, win.btn_prev_screen, win.btn_next_screen,
                   win.btn_more, win.btn_theme):
        assert 28 <= button.height() <= 32
    assert 36 <= win.btn_play.height() <= 40 and 36 <= win.btn_play.width() <= 40         # K2: Phat = icon dac 36-40 px
    assert win.btn_next.property("role") == "primary" and win.btn_play.property("role") == "primary"   # moi vung mot nut chinh
    assert win.btn_explain.property("role") != "primary"
    assert "N" not in win.btn_next.text() and "[" not in win.btn_next.text()            # K7: phim o chip / tooltip, khong o nhan


def test_conclusion_bubble_never_splits_slot_number(win):
    assert widgets.nb("Bạn chọn ô 2 · gợi ý ô 1 · Ô 3") == "Bạn chọn ô 2 · gợi ý ô 1 · Ô 3"
    win.bubble.set_choice(None, "Màn 3-2: chọn ô 1 hay ô 2")
    assert "ô 1" in win.bubble.text() and "ô 2" in win.bubble.text()
    assert win.bubble.wordWrap() and win.bubble.minimumHeight() >= 48


def test_reason_text_is_bulleted_with_short_lines():
    html = widgets.bullets(["Nên lên cấp 6 quanh 3-2", "x " * 80, "c", "d", "e"])
    assert html.count("• ") == 4                                           # toi da 4 y, moi y mot gach dau dong
    longest = max(len(line.replace("&nbsp;", " ")) for chunk in html.split("<br>") for line in [chunk])
    assert longest < 110
    import textwrap
    assert all(len(l) <= widgets.BULLET_WIDTH for l in textwrap.wrap("y " * 90, widgets.BULLET_WIDTH))


def test_tab_pages_fit_their_content_not_a_tall_box(win):
    win.tabs.setCurrentIndex(1)
    review = win.review_panel
    assert not review.rows.isVisible()                                      # khong co man lech -> khong co o danh sach trong
    win.tabs.setCurrentIndex(0)
    assert win.tabs.stack.sizeHint().height() == win.tabs.stack.currentWidget().sizeHint().height()


def test_theme_cli_option_is_wired():
    import run_replay

    assert "--theme" in open(run_replay.__file__, encoding="utf-8").read()
