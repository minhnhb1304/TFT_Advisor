"""P3: bo cuc, phim, tab Chi tiet, cham timeline theo dai, vien goi y/da chon (QTest, offscreen)."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from types import SimpleNamespace as NS

import cv2
import numpy as np
import pytest
from PyQt6 import QtCore, QtTest, QtWidgets

from src.decision.scoring.types import ComponentScore
from src.replay import theme
from src.replay.bands import CLOSE, FAR, MATCH, OFF
from src.replay.choice_source import ChoiceLabel, ChoiceSource, LabelScreen
from src.replay.detail import build_detail
from src.replay.overlay import PickBorder, pick_borders
from src.replay.review import ChoiceVM
from src.replay.scan import ScreenMarker
from src.replay.widgets import DOT_UNKNOWN
from tests.test_plan_fit import FAST8, FAST9, advisor, state


def _choice(suggested, picked, band):
    return ChoiceVM("3-2", None, suggested, picked, 0.0, band, "label", "")


# -- vien tren video (luat 7): ham thuan ------------------------------------

def test_borders_suggested_only_when_nothing_picked():
    assert pick_borders(_choice(1, None, None)) == [PickBorder(1, "suggested")]


def test_borders_same_card_is_one_border():
    assert pick_borders(_choice(2, 2, MATCH)) == [PickBorder(2, "both", MATCH)]


def test_borders_differ_gives_solid_suggested_and_dashed_picked_in_band():
    out = pick_borders(_choice(0, 2, FAR))
    assert out == [PickBorder(0, "suggested"), PickBorder(2, "picked", FAR)]


def test_borders_nothing_without_choice_or_slots():
    assert pick_borders(None) == []
    assert pick_borders(_choice(None, None, None)) == []
    assert pick_borders(_choice(None, 1, None)) == [PickBorder(1, "picked", None)]


# -- tab Chi tiet: goc + delta = tong ---------------------------------------

def _scored_event(plan_keys=("fast9", "fast8")):
    adv = advisor(FAST9, FAST8)
    st = state()
    names = ["ECO", "XP", "COMBAT"]
    plans = adv.rank_by_plan(names, st)
    for line in plans.lines:                              # config thu trong test khong co token: gan tay nhu config that
        for plan in line.plans:
            object.__setattr__(plan, "token", {"fast9": "F9", "fast8": "F8"}[plan.key])
    cards = tuple(NS(slot=i, title=n.title(), api_names=(n,), confidence=1.0, reason="")
                  for i, n in enumerate(names))
    bundle = NS(ranking=adv.rank(names, st), plans=plans, reroll=None, economy=[], stale_data=[])
    return NS(t=12.0, stage="3-2", cards=cards, bundle=bundle, state=None, rerolls=None,
              card_icons={}, latency_ms={})


@pytest.mark.parametrize("plan_key", ["fast9", "fast8", None])
def test_detail_rows_sum_to_the_ranking_total(plan_key):
    detail = build_detail(_scored_event(), plan_key)
    assert len(detail.rows) == 3
    for row in detail.rows:
        assert row.parts_sum == pytest.approx(row.total, abs=0.005)
        assert abs(row.other) < 0.005
        if plan_key is None:
            assert row.plan == 0.0 and row.base == pytest.approx(row.total)
    assert (detail.plan_key is None) == (plan_key is None)


def test_detail_plan_delta_is_the_weighted_distance_from_neutral():
    event = _scored_event()
    row = build_detail(event, "fast9").rows[0]            # ECO: fast9 thich eco
    assert row.plan > 0 and row.plan == pytest.approx(
        event.bundle.plans.rankings["fast9"].weights["plan_fit"]
        * (event.bundle.plans.rankings["fast9"].entries[0].components["plan_fit"].score - 0.5), abs=0.05)


def test_detail_core_part_and_off_damage_keep_the_sum():
    comp = lambda score, **d: ComponentScore("c", score, "ly do", d)    # noqa: E731
    weights = {"base": 0.6, "plan_fit": 0.15, "core_fit": 0.10}
    normal = NS(api_name="A", name="A", total=0.6 * 0.5 + 0.15 * 0.2 + 0.10 * 0.4, components={
        "base": comp(0.5), "plan_fit": comp(0.7, combo_delta=0.0), "core_fit": comp(0.7, bonus=0.4, off_damage=False)})
    off = NS(api_name="B", name="B", total=(0.6 * 0.5 + 0.15 * 0.2) * 0.15, components={
        "base": comp(0.5), "plan_fit": comp(0.7, combo_delta=0.0), "core_fit": comp(0.0, bonus=0.0, off_damage=True)})
    ranking = NS(entries=[normal, off], weights=weights)
    event = NS(cards=(NS(slot=0, title="A", api_names=("A",)), NS(slot=1, title="B", api_names=("B",))),
               bundle=NS(ranking=None, plans=NS(rankings={"fast8": ranking}, lines=[])))
    rows = build_detail(event, "fast8").rows
    assert [r.off_damage for r in rows] == [False, True]
    for row in rows:
        assert row.parts_sum == pytest.approx(row.total) and row.other == pytest.approx(0.0, abs=1e-9)
    assert rows[1].core < 0


def test_detail_borrowed_line_lists_other_plans_with_their_slot():
    event = _scored_event()
    text = build_detail(event, "fast8").borrowed
    assert text.startswith("Hướng khác: ") and "→ ô" in text and "F8" not in text


# -- cua so (offscreen) -------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("vid") / "syn_01.mp4")
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (160, 90))
    for _ in range(900):                                  # 90 s
        writer.write(np.zeros((90, 160, 3), np.uint8))
    writer.release()
    return path


@pytest.fixture
def win(app, video):
    from src.replay.window import ReplayWindow

    window = ReplayWindow(video, card_reader="ocr")
    window.show()
    window.scan_worker.wait()
    app.processEvents()                                   # nhan finished_scan (khong thay man nao)
    window._set_markers([ScreenMarker(10.0, 20.0, "3-2"), ScreenMarker(40.0, 50.0, "4-2"),
                         ScreenMarker(70.0, 80.0, "5-2")])
    yield window
    window.close()


def _press(win, key, mod=QtCore.Qt.KeyboardModifier.NoModifier):
    QtTest.QTest.keyClick(win, key, mod)


def test_n_and_shift_n_move_between_screens(win):
    K = QtCore.Qt.Key
    assert win.screen_index == -1
    _press(win, K.Key_N)
    assert win.screen_index == 0 and win.frame_index / win.fps == pytest.approx(8.0, abs=0.2)
    _press(win, K.Key_N)
    assert win.screen_index == 1
    _press(win, K.Key_N, QtCore.Qt.KeyboardModifier.ShiftModifier)
    assert win.screen_index == 0
    _press(win, K.Key_End)
    assert win.screen_index == 2
    _press(win, K.Key_N)                                  # het man: dung yen
    assert win.screen_index == 2
    _press(win, K.Key_Home)
    assert win.screen_index == 0


def test_question_mark_opens_the_key_help_and_esc_closes_only_it(win):
    K = QtCore.Qt.Key
    assert win.help_dialog is None
    _press(win, K.Key_Question)
    assert win.help_dialog is not None and win.help_dialog.isVisible()
    _press(win, K.Key_Escape)
    assert not win.help_dialog.isVisible() and win.isVisible()


def test_a_toggles_the_on_video_borders(win):
    assert win.show_borders
    _press(win, QtCore.Qt.Key.Key_A)
    assert not win.show_borders
    _press(win, QtCore.Qt.Key.Key_A)
    assert win.show_borders


def test_explain_opens_detail_tab_and_next_button_is_n(win):
    win.btn_explain.click()
    assert win.tabs.currentIndex() == 1
    win.btn_next.click()
    assert win.screen_index == 0


def _feed(win, picked="XP"):
    """Man 3-2 (12 s) co nhan 'standard' -> xep hang theo huong F8; nguoi choi chon `picked`."""
    label = ChoiceLabel("syn_01.mp4", "standard", "2-1", (LabelScreen("3-2", 10.0, 20.0, picked),))
    win.choices = ChoiceSource(label)
    win._show_advice(_scored_event())


def test_detail_tab_sums_equal_total_for_the_shown_screen(win):
    _feed(win)
    detail = win.detail_panel.detail
    assert detail is not None and detail.plan_key == "fast8"
    for row in detail.rows:
        assert row.parts_sum == pytest.approx(row.total, abs=0.005)
    assert "Xếp hạng theo hướng" in win.detail_panel.label.text()


def test_bubble_and_card_marks_follow_the_choice(win):
    _feed(win, picked="XP")
    choice = win.review.choices["3-2"]
    assert choice.picked_slot == 1 and choice.band is not None
    assert win.bubble.text().endswith(")") and choice.line in win.bubble.text()
    tags = [[t.text() for t in c.tags if t.isVisible()] for c in win.columns]
    assert any("Bạn chọn" in x for x in tags[1])
    assert any("Gợi ý" == x for col in tags for x in col)


def test_timeline_dot_color_comes_from_the_band_of_that_screen(win):
    _feed(win, picked="XP")
    band = win.review.choices["3-2"].band
    colors = win.timeline.dot_colors()
    assert colors[0] == theme.BAND_COLORS[band.key]
    assert colors[1:] == [DOT_UNKNOWN, DOT_UNKNOWN]
    assert win.review_panel.summary.text().startswith(("Khớp", "Chưa"))


def test_review_tab_lists_mismatch_as_clickable_row_that_seeks(win):
    _feed(win, picked="XP")
    choice = win.review.choices["3-2"]
    if choice.band is MATCH:
        pytest.skip("lua chon trung goi y")
    assert win.review_panel.rows.count() == 1
    win.review_panel.rows.itemClicked.emit(win.review_panel.rows.item(0))
    assert win.screen_index == 0


def test_backward_seek_resets_icon_picks_but_keeps_the_review(win):
    _feed(win)
    win.choices.note_screen("4-2")
    win.choices.note_held("DA_X")
    win.seek_to_seconds(30.0)
    win.seek_to_seconds(5.0)
    assert win.choices.pick_for(45.0, "4-2") is None
    assert "3-2" in win.review.choices


def test_band_objects_are_the_shared_ones():
    assert {MATCH.key, CLOSE.key, OFF.key, FAR.key} <= set(theme.BAND_COLORS)
