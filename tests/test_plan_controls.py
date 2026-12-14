"""Cum nut live keo tha (plan-selector phase 5): vi tri theo ti le, luu, tin hieu, overlay theo huong.

Offscreen - KHONG kiem duoc tren game that (dung test live tu 2026-12-02): focus game khi bam nut chua do.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6 import QtCore, QtWidgets

from src.live.events import AdviceReady
from src.overlay.plan_controls import DEFAULT_POS, PlanControls, fraction, load_pos, place, save_pos
from src.replay.overlay import OverlayMode
from tests.test_plan_selector import AGREE, SPLIT

AREA = QtCore.QRect(100, 50, 1920, 1080)
SIZE = QtCore.QSize(360, 32)


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_place_and_fraction_round_trip():
    pos = place((0.5, 0.16), AREA, SIZE)
    assert pos == QtCore.QPoint(100 + 960 - 180, 50 + round(0.16 * 1080) - 16)
    x, y = fraction(pos, AREA, SIZE)
    assert abs(x - 0.5) < 1e-3 and abs(y - 0.16) < 1e-3


def test_place_clamps_inside_the_game_area():
    assert place((0.0, 0.0), AREA, SIZE) == AREA.topLeft()
    corner = place((1.0, 1.0), AREA, SIZE)
    assert corner.x() + SIZE.width() == AREA.right() + 1 and corner.y() + SIZE.height() == AREA.bottom() + 1


def test_position_persists_and_bad_values_fall_back(tmp_path):
    path = tmp_path / "prefs.ini"
    assert load_pos(path) == DEFAULT_POS
    save_pos((0.25, 0.8), path)
    assert load_pos(path) == (0.25, 0.8)
    save_pos((3.0, 0.5), path)
    assert load_pos(path) == DEFAULT_POS


def test_controls_take_no_focus_and_emit_plan_and_mode(app, tmp_path):
    controls = PlanControls(tmp_path / "prefs.ini")
    flags = controls.windowFlags()
    assert flags & QtCore.Qt.WindowType.WindowDoesNotAcceptFocus and flags & QtCore.Qt.WindowType.Tool
    assert controls.testAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
    assert controls.plan() is None                                             # D2: mac dinh Moi huong
    got: list = []
    controls.plan_changed.connect(got.append)
    controls.mode_changed.connect(got.append)
    controls.plans.button(3).click()
    controls.modes.button(1).click()
    assert got == ["reroll", OverlayMode.FULL] and controls.plan() == "reroll"


def test_drag_saves_the_new_fraction(app, tmp_path):
    path = tmp_path / "prefs.ini"
    controls = PlanControls(path)
    controls.follow(AREA)
    controls.move(place((0.2, 0.9), AREA, controls.size()))
    controls._drag = QtCore.QPoint(0, 0)                    # nhu vua nhan chuot o tay nam
    controls.mouseReleaseEvent(None)
    x, y = load_pos(path)
    assert abs(x - 0.2) < 0.01 and abs(y - 0.9) < 0.01


def advice(ev):
    return AdviceReady(t=1.0, stage="3-2", bundle=ev.bundle, state=None, cards=ev.cards, rerolls=None)


def test_live_overlay_follows_the_selected_plan_across_screens(app):
    from src.overlay.live_window import LiveOverlay

    view = LiveOverlay(regions=None, preview=True)
    view.on_event(advice(SPLIT), visible=True)
    slots, verdict, _, marks = view._advice
    assert verdict.slot == 0 and {m.slot for m in marks} == {0, 1} and view.wants_controls()
    view.set_plan("reroll")
    slots, verdict, _, marks = view._advice
    assert verdict.slot == 1 and marks == []
    view.on_event(advice(AGREE), visible=True)               # man sau: van giu huong da chon
    assert view.plan_choice == "reroll" and view._advice[3] == []
    view.set_plan(None)
    assert view._advice[3][0].agree


def test_live_overlay_chips_carry_score_of_selected_plan(app):
    from src.overlay.live_window import LiveOverlay
    from src.replay.overlay import scored_chips

    view = LiveOverlay(regions=None, preview=True)
    view.on_event(advice(SPLIT), visible=True)
    for plan in (None, "reroll"):
        view.set_plan(plan)
        slots, _, cards, marks = view._advice
        shown = {c.slot: s for c, s in scored_chips(slots, cards, marks)}
        for slot in slots:
            assert shown.get(slot.slot, "") == (f"{slot.score:.2f}".replace(".", ",") + f" · #{slot.rank}"
                                                 if slot.score is not None else "")
