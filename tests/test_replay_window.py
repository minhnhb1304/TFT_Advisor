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
from src.replay import theme, theming
from src.replay.bands import CLOSE, FAR, MATCH, OFF
from src.replay.choice_source import ChoiceLabel, ChoiceSource, LabelScreen
from src.replay.detail import build_detail, plan_parts, plan_sentence, plan_summary
from src.replay.overlay import PickBorder, pick_borders
from src.replay.review import ChoiceVM, build_choice, build_guess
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

def _scored_event(plan_keys=("fast9", "fast8"), **state_kw):
    adv = advisor(FAST9, FAST8)
    st = state(**state_kw)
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


@pytest.mark.parametrize("plan_key", ["fast9", "fast8", None])
def test_slot_rows_show_the_total_the_bubble_compares(plan_key):
    from src.replay.viewmodel import build_view, with_plan_totals
    event = _scored_event()
    choice = build_choice(event, "XP", plan_key)
    _, _, base_slots = build_view(event)
    slots = with_plan_totals(base_slots, event, plan_key)
    by_slot = {s.slot: s for s in slots}
    detail = build_detail(event, plan_key)
    for row in detail.rows:                               # so tren cot == tong tab Chi tiet == tong bong bong so
        assert by_slot[row.slot].score == pytest.approx(row.total)
    assert choice.gap == pytest.approx(
        max(s.score for s in slots) - by_slot[choice.picked_slot].score)
    best = max(slots, key=lambda s: (s.score, -s.slot))   # hang cung thu tu voi o duoc goi y
    assert best.slot == choice.suggested_slot and best.rank == 1
    if plan_key:
        assert any(abs(by_slot[s.slot].score - s.score) > 1e-6 for s in base_slots)   # that su doi so
    assert by_slot[0].score_text.count(".") == 1 and "," not in by_slot[0].score_text


@pytest.mark.parametrize("plan_key", ["fast9", "fast8", None])
def test_sentence_parts_sum_to_the_gap_the_verdict_shows(plan_key):
    from src.replay.review import _ranking
    event = _scored_event()
    ranking, used = _ranking(event.bundle, plan_key)
    parts = plan_parts(ranking, used is not None, "F9")
    gap = ranking.entries[0].total - ranking.entries[1].total
    assert abs(sum(parts.values()) - gap) < 1e-9
    sentence = build_detail(event, plan_key).sentence
    assert "." not in sentence.split("(", 1)[-1].split(")")[0]            # dau phay, khong dau cham
    if used is None:
        assert not any(k.startswith("hợp hướng") or k.startswith("lõi") for k, v in parts.items() if v)


def test_sentence_parts_sum_with_combo_and_off_damage():
    comp = lambda score, **d: ComponentScore("c", score, "ly do", d)    # noqa: E731
    weights = {"base": 0.6, "plan_fit": 0.15, "core_fit": 0.10}
    a = NS(api_name="A", name="A", total=0.6 * 0.5 + 0.15 * 0.2 + 0.03 + 0.10 * 0.4, components={
        "base": comp(0.5), "plan_fit": comp(0.7, combo_delta=0.03), "core_fit": comp(0.7, bonus=0.4, off_damage=False)})
    b = NS(api_name="B", name="B", total=(0.6 * 0.55 + 0.15 * 0.1) * 0.15, components={
        "base": comp(0.55), "plan_fit": comp(0.6, combo_delta=0.0), "core_fit": comp(0.0, bonus=0.0, off_damage=True)})
    ranking = NS(entries=[a, b], weights=weights)
    parts = plan_parts(ranking, True, "F8")
    assert abs(sum(parts.values()) - (a.total - b.total)) < 1e-9
    assert "lõi lệch sát thương" in parts and "hợp hướng F8" in parts
    sentence = plan_sentence(ranking, True, "F8")
    # Cau bang chu theo dai, ten the kia, khong so diem.
    assert sentence.startswith("Hơn hẳn B vì B không hợp loại sát thương") and "." not in sentence
    assert not any(ch.isdigit() for ch in sentence)
    assert plan_sentence(NS(entries=[a], weights=weights), True) == ""
    assert plan_summary(NS(entries=[a], weights=weights), True) == ""


def test_summary_lists_gap_then_wins_then_losses_by_size():
    comp = lambda score, **d: ComponentScore("c", score, "ly do", d)    # noqa: E731
    weights = {"base": 1.0, "item_fit": 1.0, "tempo_fit": 1.0, "plan_fit": 1.0}
    a = NS(api_name="A", name="A", total=0.5 + 0.9 + 0.1 + 0.30, components={
        "base": comp(0.5), "item_fit": comp(0.9), "tempo_fit": comp(0.1), "plan_fit": comp(0.8, combo_delta=0.0)})
    b = NS(api_name="B", name="B", total=0.45 + 0.8 + 0.15 + 0.34, components={
        "base": comp(0.45), "item_fit": comp(0.8), "tempo_fit": comp(0.15), "plan_fit": comp(0.84, combo_delta=0.0)})
    ranking = NS(entries=[a, b], weights=weights)
    text = plan_summary(ranking, True, "F9")
    gap = a.total - b.total
    assert text == "+0,06: nhờ trang bị +0,10 · nhờ bậc +0,05 · kém nhịp độ 0,05 · kém hợp hướng F9 0,04"
    assert abs(gap - 0.06) < 1e-9 and "." not in text
    assert plan_sentence(ranking, True, "F9").endswith(", dù kém về độ hợp với Máu và cấp")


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


@pytest.fixture(autouse=True)
def _prefs(tmp_path, monkeypatch):
    """Tuy chon cua so (theme, huong dang xem) ghi vao thu muc tam, khong dung .cache/ui_prefs.ini that."""
    monkeypatch.setattr(theming, "PREFS_PATH", tmp_path / "ui_prefs.ini")


@pytest.fixture
def win(app, video):
    from src.replay.window import ReplayWindow

    window = ReplayWindow(video, card_reader="ocr", theme_mode="dark")
    window.show()
    window.scan_worker.wait()
    app.processEvents()                                   # nhan finished_scan (khong thay man nao)
    window._set_markers([ScreenMarker(10.0, 20.0, "3-2"), ScreenMarker(40.0, 50.0, "4-2"),
                         ScreenMarker(70.0, 80.0, "5-2")])
    yield window
    window.close()


def _txt(label):
    """Chu cua nhan, khong ngat ("ô 1" dung NBSP) -> khoang trang thuong de so voi dong goc."""
    return label.text().replace(" ", " ")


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
    assert not win.show_borders                           # mac dinh tat: overlay nhu van that
    _press(win, QtCore.Qt.Key.Key_A)
    assert win.show_borders
    _press(win, QtCore.Qt.Key.Key_A)
    assert not win.show_borders


def test_explain_opens_detail_section_and_next_button_is_n(win):
    win.tabs.setCurrentIndex(1)
    win.btn_explain.click()
    assert win.tabs.currentIndex() == 0 and win.detail_section.is_open       # Giai thich = mo Chi tiet diem ngay trong trang
    win.btn_next.click()
    assert win.screen_index == 0


def test_only_two_tabs_man_nay_and_toan_van(win):
    assert [b.text() for b in win.tabs._buttons] == ["Màn này", "Toàn ván"]
    assert win.tabs.stack.count() == 2 and not hasattr(win, "verdict")        # K5/K6: bo the lon + tab Chi tiet


def test_more_menu_has_three_actions_and_f3_still_works(win):
    texts = [a.text() for a in win.menu_more.actions()]
    assert texts == ["Mở video khác", "Quét lại video", "Đọc lại thẻ"]
    assert win.act_refresh.shortcut().toString() == "F3"                      # hien can phai trong menu
    calls = []
    win.worker.force_refresh = lambda: calls.append("f3")
    _press(win, QtCore.Qt.Key.Key_F3)
    assert calls == ["f3"]
    assert not any(b.text() for b in (win.btn_more, win.btn_theme))           # chi icon, khong chu


def test_prev_next_screen_buttons_jump_like_n_and_shift_n(win):
    assert win.screen_index == -1
    win.btn_next_screen.click()
    assert win.screen_index == 0
    win.btn_next_screen.click()
    assert win.screen_index == 1
    win.btn_prev_screen.click()
    assert win.screen_index == 0


def test_comma_and_period_step_one_frame_only_when_paused(win):
    K = QtCore.Qt.Key
    win.seek_to_frame(100)
    assert win.frame_index == 100
    _press(win, K.Key_Period)
    assert win.frame_index == 101
    _press(win, K.Key_Comma)
    _press(win, K.Key_Comma)
    assert win.frame_index == 99
    win.toggle_play()
    _press(win, K.Key_Period)                                                 # dang phat: khong buoc khung
    assert win.frame_index == 99
    win.toggle_play()


def test_play_button_icon_follows_state(win):
    before = win.btn_play.icon().cacheKey()
    win.toggle_play()
    assert win.btn_play._kind == "pause" and win.btn_play.icon().cacheKey() != before
    win.toggle_play()
    assert win.btn_play._kind == "play"


def test_score_detail_section_is_collapsed_by_default_and_toggles(win):
    assert not win.detail_section.is_open and not win.detail_panel.isVisibleTo(win.detail_section)
    win.detail_section.header.click()
    assert win.detail_section.is_open and win.detail_panel.isVisibleTo(win.detail_section)
    win.detail_section.header.click()
    assert not win.detail_section.is_open


def test_only_the_suggested_row_expands_with_reason_and_delta(win):
    from src.replay.viewmodel import VerdictVM
    from src.replay.widgets import suggestion_extra

    assert suggestion_extra(VerdictVM("CHỌN", 1, "A", 0.04, edge="phần thưởng vòng 3-2 [nguồn]")) == (
        "phần thưởng vòng 3-2", "hơn rõ lõi đứng sau")
    assert suggestion_extra(VerdictVM("ĐỔI", 0, "A", 0.01, note="đổi để tìm lõi tốt hơn"))[1] == "ĐỔI · đổi có lợi"
    _feed(win, picked="XP")
    shown = [c.extra_reason.isVisibleTo(win) for c in win.columns]
    assert shown.count(True) == 1 and win.columns[shown.index(True)]._vm.recommended
    row = win.columns[shown.index(True)]
    assert row.extra_reason.toolTip().startswith(("+", "−")) and not row.extra_delta.isVisibleTo(win)   # chenh lech nam trong tom tat
    assert row.extra_reason.height() <= 2 * win.columns[0].fontMetrics().lineSpacing() + 6


def test_timeline_hover_names_the_screen(win):
    tl = win.timeline
    tl.resize(400, 32)
    tl.set_data(win.duration_s, [10.0, 40.0], [], ["3-2", "4-2"])
    assert tl.tip_at(tl._x(40.0)) == "Màn 4-2"
    assert tl.tip_at(tl._x(25.0)) == ""
    assert tl.height() >= 16 and 2 * 9 >= 16                                   # vung bam cham >= 16 px


def test_key_help_lists_frame_step():
    from src.replay.window import KEY_HELP

    assert any("," in k and "." in k for k, _ in KEY_HELP)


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
    assert _txt(win.bubble).endswith(")") and choice.line in _txt(win.bubble)
    tags = [[t.text() for t in c.tags if t.isVisible()] for c in win.columns]
    assert any("Bạn chọn" in x for x in tags[1])
    assert any("Gợi ý" == x for col in tags for x in col)


def test_timeline_dot_color_comes_from_the_band_of_that_screen(win):
    _feed(win, picked="XP")
    band = win.review.choices["3-2"].band
    colors = win.timeline.dot_colors()
    assert colors[0] == theme.band_ink(band.key)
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


# -- nhat quan: ket qua phan tich ca van thang phat truc tiep -------------------

@pytest.fixture
def stub_advice(monkeypatch):
    """Su kien gia la SimpleNamespace: cho `isinstance(.., AdviceReady)` cua cua so chap nhan chung."""
    from src.replay import window as window_module

    monkeypatch.setattr(window_module, "AdviceReady", NS)


def _label_for(win, picked="XP"):
    label = ChoiceLabel("syn_01.mp4", "standard", "2-1", (LabelScreen("3-2", 10.0, 20.0, picked),))
    win.choices = ChoiceSource(label)


def test_jump_into_a_cached_screen_shows_the_full_game_result_not_the_live_one(win, stub_advice):
    _label_for(win, "COMBAT")
    full, live = _scored_event(), _scored_event(gold=0, hp=20)    # live: thieu loi cam -> state khac
    win._show_advice(live)
    live_choice = win.review.choices["3-2"]
    win._on_batch_event(0, full)
    win._on_batch_done(True)
    full_choice = win.review.choices["3-2"]
    assert full_choice != live_choice                              # neu bang nhau thi test vo nghia

    _press(win, QtCore.Qt.Key.Key_N)                               # nhay: chi tua video
    assert win.screen_index == 0 and win._choice == full_choice
    win._show_advice(live)                                         # phat truc tiep toi man do
    assert win._choice == full_choice and win.review.choices["3-2"] == full_choice
    assert full_choice.line in _txt(win.bubble)
    assert win.detail_panel.detail == build_detail(full, full_choice.plan_key)
    assert win.timeline.dot_colors()[0] == theme.band_ink(full_choice.band.key)


def test_events_outside_cached_screens_and_before_the_analysis_stay_live(win, stub_advice):
    _label_for(win)
    live = _scored_event(gold=0, hp=20)
    win._show_advice(live)                                         # chua co cache: hanh vi cu
    assert win._current_event is live
    win._on_batch_event(1, _scored_event())                        # cache man 4-2 thoi
    win._show_advice(live)
    assert win._current_event is live


def test_rescan_and_f3_invalidate_the_cache(win, stub_advice):
    win._on_batch_event(0, _scored_event())
    win._on_batch_done(True)
    assert win._full_events and win._full_choices
    win.start_scan()
    assert not win._full_events and not win._full_choices
    win.scan_worker.wait()
    win._on_batch_event(0, _scored_event())
    win.force_refresh()                                            # chay lai ca van (co man) -> cache cu bo
    assert win.analyzing and not win._full_events
    win.worker.cancel_batch()


# -- P4: doan truoc ----------------------------------------------------------------

def _real(win, picked="XP"):
    _label_for(win, picked)
    event = _scored_event()
    win._show_advice(event)
    return event, win.review.choices["3-2"]


def test_build_guess_uses_the_same_ranking_and_adds_the_real_pick():
    event = _scored_event()
    real = build_choice(event, "XP", "fast8")
    for slot in (0, 1, 2):
        guess = build_guess(event, slot, real)
        expect = build_choice(event, event.cards[slot].api_names[0], "fast8")
        assert (guess.band, guess.gap, guess.suggested_slot, guess.plan_key) ==             (expect.band, expect.gap, expect.suggested_slot, expect.plan_key)
        assert guess.line.startswith(f"Bạn đoán ô {slot + 1}") and guess.line.endswith("Người chơi chọn ô 2")
        assert guess.source == "guess"
    assert build_guess(event, real.suggested_slot, real).band is MATCH
    assert build_guess(event, 0, None).line.endswith("chưa rõ người chơi chọn ô nào")
    assert build_guess(event, 2, real).picked_slot == 2
    unread = build_guess(NS(**{**vars(event), "cards": event.cards[:2]}), 2, real)
    assert unread.band is None and "chưa đọc được" in unread.line


def test_guess_mode_hides_the_answer_pauses_and_reveals_after_1_2_3(win):
    K = QtCore.Qt.Key
    event, real = _real(win)
    win.toggle_play()
    _press(win, K.Key_G)
    assert win.guess_mode and not win.is_playing                   # G o ngay man dang hien: an + dung
    assert win._guess_pending is event and win._choice is None and win._overlay is None
    assert "Đoán trước" in _txt(win.bubble) and "Lệch" not in _txt(win.bubble)
    assert not win.review.choices["3-2"].line in _txt(win.bubble)
    assert win.timeline.dot_colors()[0] == DOT_UNKNOWN
    from src.replay.viewmodel import hud_only

    assert win._last_strip == hud_only(win._last_strip)               # thanh duoi khong ro ri goi y
    win.toggle_play()
    assert win.is_playing
    win.toggle_play()
    win._show_advice(event)                                        # su kien tiep theo cua cung man van an
    assert win._guess_pending is event and win._overlay is None

    _press(win, K.Key_1)                                           # doan o 1
    guess = win._guesses["3-2"]
    assert guess.picked_slot == 0 and win._choice == guess and win._guess_pending is None
    assert "Bạn đoán ô 1" in _txt(win.bubble) and f"Người chơi chọn ô {real.picked_slot + 1}" in _txt(win.bubble)
    assert win._overlay is not None
    assert win.timeline.dot_colors()[0] == theme.band_ink(guess.band.key)
    _press(win, K.Key_2)                                           # da doan roi: phim so khong doi ket qua
    assert win._guesses["3-2"] is guess


def test_guess_keys_do_nothing_when_not_waiting_and_g_toggles_off(win):
    K = QtCore.Qt.Key
    _real(win)
    _press(win, K.Key_1)
    assert not win._guesses
    _press(win, K.Key_G)
    _press(win, K.Key_G)
    assert not win.guess_mode and win._guess_pending is None
    assert win._choice == win.review.choices["3-2"] and win._overlay is not None


def test_n_jump_in_guess_mode_hides_the_cached_screen_too(win, stub_advice):
    _real(win)
    win._on_batch_event(1, _scored_event())
    _press(win, QtCore.Qt.Key.Key_G)
    win.go_to_screen(0)
    assert win._guess_pending is not None and win._choice is None


def test_help_lists_the_guess_keys():
    from src.replay.window import KEY_HELP

    keys = [k for k, _ in KEY_HELP]
    assert "G" in keys and "1 / 2 / 3" in keys


def test_timeline_playhead_is_visible_and_dots_are_drawn_above_it(win):
    from PyQt6 import QtGui

    tl = win.timeline
    tl.resize(400, 30)
    tl.set_data(100.0, [50.0], [])
    tl.set_bands([OFF])                                     # cham dac (chua biet = vong rong)
    tl.set_position(50.0)
    img = tl.grab().toImage()
    x, mid = tl.width() // 2, tl.height() // 2
    head = QtGui.QColor(img.pixel(x, mid - 7))              # phan vach nho ra tren cham
    dot = QtGui.QColor(img.pixel(x, mid))
    assert head.lightness() > 150                           # TEXT la rgba(): tung ve ra mau den
    assert dot.name() == QtGui.QColor(theme.BAND_COLORS["off"]).name().lower()  # cham de len vach


def test_opening_score_detail_folds_plan_block_and_closing_restores_it(win):
    win.plans._lines = [object()]                        # co dong huong: khoi "Theo huong di" dang hien
    win.plans.set_folded(False)
    assert win.plans.isVisibleTo(win.plans.parentWidget())
    win.detail_section.set_open(True)                    # Chi tiet mo -> gap khoi huong de vua khung, khong cuon
    assert not win.plans.isVisibleTo(win.plans.parentWidget())
    win.plans.set_data([])                               # cap nhat du lieu luc dang mo van khong hien lai
    assert not win.plans.isVisibleTo(win.plans.parentWidget())
    win.detail_section.set_open(False)
    win.plans._lines = [object()]
    win.plans.set_folded(False)
    assert win.plans.isVisibleTo(win.plans.parentWidget())


# -- thanh chon huong (plan-selector phase 4) ---------------------------------

def test_plan_bar_moves_video_overlay_and_keeps_detail_on_the_labelled_plan(win):
    event, real = _real(win)
    assert win.plan_choice is None and win.plan_bar.plan() is None               # D2: mac dinh Moi huong
    slots, verdict, _, marks = win._overlay
    assert marks and {k for m in marks for k in m.plans} <= {"fast9", "fast8", "reroll"}
    rankings = event.bundle.plans.rankings
    slot_of = {c.api_names[0]: c.slot for c in event.cards}
    for index, key in enumerate(("fast9", "fast8", "reroll"), start=1):
        win.plan_bar.buttons()[index].click()
        slots, verdict, _, marks = win._overlay
        assert win.plan_choice == key and marks == []                            # da chon huong: an dau
        if verdict.action == "CHỌN" and key in rankings:                       # huong khong co xep hang -> xep hang chung
            assert verdict.slot == slot_of[rankings[key].top.api_name]
            assert [s.slot for s in slots if s.recommended] == [verdict.slot]
        assert win._choice == real                                               # D1: review giu huong trong nhan
    assert theming.load_plan() == "reroll"                                       # luu lai, mo lai van giu
    win.plan_bar.buttons()[0].click()
    assert win.plan_choice is None and theming.load_plan() is None and win._overlay[3]


def test_panel_chips_spell_out_plan_names(app):
    """Chip panel ghi du ten huong (khop chip `Fast8/9` tren the); token o cho khac giu ngan."""
    from src.replay.viewmodel import PlanLineVM
    from src.replay.widgets import PlanRow

    row = PlanRow()
    row.set_data(PlanLineVM(label="Muốn lên 9 / Mạnh ngay, chơi ở 8 / Reroll",
                            plans=["fast9", "fast8", "reroll"], api_name="X", name="X",
                            tokens=["F9", "F8", "R"]))
    assert [c.text() for c in row.chips] == ["Fast 9", "Fast 8", "Reroll"]


def test_plan_reasons_put_plan_fit_first_and_never_contradict():
    """Da chon huong: y dau noi hop / khong hop huong; "Khong hop" thi bo cau "Hop" cung the; <= 3 y."""
    from src.replay.viewmodel import MAX_REASONS, SlotVM, with_plan_reasons

    comp = lambda name, score, reason, **d: ComponentScore(name, score, reason, d)    # noqa: E731
    off = NS(api_name="A", components={
        "off_plan": comp("off_plan", 0.7, "Không hợp Reroll: dành cho Fast 9"),
        "plan_fit": comp("plan_fit", 0.6, "Hợp Reroll: lõi cho vàng")})
    fits = NS(api_name="B", components={
        "plan_fit": comp("plan_fit", 0.6, "Hợp Reroll: lõi cho vàng · Đã có 2 lõi sức mạnh")})
    slots = [SlotVM(0, "A", api_name="A", reasons=["Bậc S theo chuyên gia"]),
             SlotVM(1, "B", api_name="B", reasons=["x", "y", "z"])]
    a, b = with_plan_reasons(slots, NS(entries=[off, fits]))
    assert a.reasons == ["Không hợp Reroll: dành cho Fast 9", "Bậc S theo chuyên gia"]
    assert b.reasons[0].startswith("Hợp Reroll") and len(b.reasons) == MAX_REASONS


def test_scarce_line_shows_once_when_already_on_the_strip():
    """D1 (nguoi dung 2026-12-17): cau "Chưa có lõi kinh tế, 4-2..." da len dai chung thi bo khoi cot (dung o)."""
    from src.decision.scoring.plan_fit import ECON_SCARCE_TEXT
    from src.replay.viewmodel import SlotVM, StripVM, without_strip_scarce

    slots = [SlotVM(i, n, api_name=n, reasons=[f"Hợp Fast 9: {n}", ECON_SCARCE_TEXT]) for i, n in enumerate("ABC")]
    everyone = without_strip_scarce(slots, StripVM(shared=[ECON_SCARCE_TEXT]))
    assert all(ECON_SCARCE_TEXT not in s.reasons for s in everyone)
    some = without_strip_scarce(slots, StripVM(shared=[f"Ô 2, Ô 3: {ECON_SCARCE_TEXT}"]))
    assert [ECON_SCARCE_TEXT in s.reasons for s in some] == [True, False, False]
    assert without_strip_scarce(slots, StripVM(shared=["khác"])) == slots


def test_any_idea_on_the_strip_is_not_repeated_in_columns():
    """S3: tong quat hoa D1 - y bat ky da len dai (ke ca "Ô N: ...") khong lap lai o cot cua o do."""
    from src.replay.viewmodel import SlotVM, StripVM, without_strip_scarce

    slots = [SlotVM(i, n, api_name=n, reasons=["Y chung", "Y rieng"]) for i, n in enumerate("ABC")]
    out = without_strip_scarce(slots, StripVM(shared=["Y chung", "Ô 1, Ô 3: Y rieng"]))
    assert [s.reasons for s in out] == [[], ["Y rieng"], []]


def test_note_drops_slot_prefix_only_under_its_headline():
    """D2 (nguoi dung 2026-12-17): tieu de "ĐỔI Ô 1 · X" ngay tren -> ghi chu bo "Đổi ô 1 (X): "; o khac giu."""
    from src.replay.viewmodel import VerdictVM, note_under_headline

    note = "Đổi ô 1 (Ăn Mòn): yếu hơn mặt bằng lõi có thể ra. Vẫn giữ được ô 2 (Song Vệ)."
    assert note_under_headline(VerdictVM("ĐỔI", 0, "Ăn Mòn", note=note)) == \
        "Yếu hơn mặt bằng lõi có thể ra. Vẫn giữ được ô 2 (Song Vệ)."
    assert note_under_headline(VerdictVM("ĐỔI", 1, "Song Vệ", note=note)) == note
    assert note_under_headline(VerdictVM("CHỌN", 2, "X", note="[⚠ bậc theo TFT Academy]")) == "[⚠ bậc theo TFT Academy]"
