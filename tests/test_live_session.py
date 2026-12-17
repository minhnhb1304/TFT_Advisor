"""Test lõi dùng chung cho replay và live (mốc M1).

Mọi tình huống ở đây đều lấy từ buổi test 2026-09-16 và đo được trong
docs/playtest-fixes/eval-dataset.md — đặc biệt là ba lỗi đã làm hỏng buổi đó:
đọc một lần rồi thôi, đọc HUD đúng lúc HUD bị che, và coi việc ẩn màn chọn lõi
là đóng màn.

Không cần OCR, không cần Gemini, không cần Qt: mọi bộ đọc đều được tiêm vào.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pytest

from src.capture.frame_source import Frame
from src.capture.regions import Region, ScreenRegions
from src.live.events import AdviceReady, Cleared, Idle, Status
from src.live.session import LiveSession
from src.vision.augment_reader import CardRead
from src.vision.hud_reader import FieldRead, HudReading
from src.vision.reroll_buttons import ButtonRead, RerollButtonReading

cv2 = pytest.importorskip("cv2")

W, H = 1920, 1080


def regions() -> ScreenRegions:
    return ScreenRegions(
        screens={
            "hud": {"traits": Region.from_pixels(0, 258, 238, 792, W, H)},
            "augment_select": {
                "card_text_0": Region.from_pixels(410, 515, 690, 700, W, H),
                "card_text_1": Region.from_pixels(820, 515, 1100, 700, W, H),
                "card_text_2": Region.from_pixels(1230, 515, 1510, 700, W, H),
            },
        },
        blockers={},
        meta={"set": "TFTSet18"},
    )


def frame(t: float, cards: tuple[int, int, int] = (60, 60, 60)) -> Frame:
    """Khung hình với ba ô có độ sáng cho trước — đổi số = đổi nội dung thẻ."""
    image = np.zeros((H, W, 3), np.uint8)
    for slot, value in enumerate(cards):
        x0 = (410, 820, 1230)[slot]
        image[515:700, x0:x0 + 280] = value
    return Frame(image=image, t=t, ref=f"test@{t}")


def buttons(states: tuple[str, str, str]) -> RerollButtonReading:
    return RerollButtonReading(tuple(
        ButtonRead(i, s, 0.9, 30.0, 0.0, "test") for i, s in enumerate(states)
    ))


class FakeButtonReader:
    def __init__(self) -> None:
        self.states: tuple[str, str, str] = ("active", "active", "active")
        self.present = True

    def read(self, image) -> RerollButtonReading:
        if not self.present:
            return RerollButtonReading(tuple(
                ButtonRead(i, "unknown", 0.1, 0.0, 0.0, "không có màn") for i in range(3)
            ))
        return buttons(self.states)


class FakeHudReader:
    def __init__(self, gold: int = 32, level: int = 6, stage: str = "3-2") -> None:
        self.values = {"gold": gold, "level": level, "stage": stage, "hp": 88, "xp": 4, "xp_needed": 10}
        self.calls = 0

    def read(self, image) -> HudReading:
        self.calls += 1
        return HudReading(fields=tuple(
            FieldRead(k, v, str(v), True, "test", 1.0) for k, v in self.values.items()
        ))


@dataclass
class FakeCardReader:
    """Trả tên lõi theo ĐỘ SÁNG của ô — mô phỏng 'thẻ đổi thì đọc ra tên khác'."""

    name: str = "fake"
    calls: list[tuple[int, int]] = field(default_factory=list)
    trait_calls: int = 0

    def read_slot(self, image, slot: int, stage: str = "", peers=()) -> CardRead:
        x0 = (410, 820, 1230)[slot]
        value = int(image[600, x0 + 10, 0])
        self.calls.append((slot, value))
        return CardRead(slot, f"card{value}", "", (f"DA_{value}",), 1.0, "ok")

    def read_traits(self, image) -> dict[str, int]:
        self.trait_calls += 1
        return {"Vanguard": 2}


class FakeAdvisor:
    def __init__(self) -> None:
        self.states = []
        self.game_ids = []

    def advise(self, state, choices=None, frame_ref=None, rerolls=None, game_id=None):
        self.states.append(state)
        self.game_ids.append(game_id)
        return {"choices": [c.api_names[0] for c in choices or []], "rerolls": rerolls}


def session(**kwargs) -> tuple[LiveSession, FakeButtonReader, FakeCardReader, FakeHudReader]:
    reroll, cards, hud = FakeButtonReader(), FakeCardReader(), FakeHudReader()
    s = LiveSession(
        card_reader=cards, hud_reader=hud, reroll_reader=reroll,
        advisor=FakeAdvisor(), regions=regions(), **kwargs,
    )
    return s, reroll, cards, hud


def feed(s: LiveSession, t0: float, n: int, cards=(60, 60, 60), step: float = 0.2):
    """Đẩy n khung giống nhau, trả về sự kiện cuối cùng khác Idle (nếu có)."""
    out = None
    for i in range(n):
        ev = s.step(frame(t0 + i * step, cards))
        if not isinstance(ev, Idle):
            out = ev
    return out


# --- ngoài màn chọn lõi -----------------------------------------------------


def test_no_card_read_outside_augment_screen():
    s, reroll, cards, hud = session()
    reroll.present = False
    for i in range(10):
        assert isinstance(s.step(frame(i * 0.2)), Idle)
    assert cards.calls == []


def test_hud_primed_outside_screen_and_used_inside():
    """Màn chọn lõi che vàng/cấp — giá trị phải đến từ lúc TRƯỚC khi mở màn."""
    s, reroll, cards, hud = session(hud_every_s=1.0)
    reroll.present = False
    for i in range(10):
        s.step(frame(i * 1.0))
    reroll.present = True
    ev = feed(s, 20.0, 4)
    assert isinstance(ev, AdviceReady)
    assert (ev.state.gold, ev.state.level, ev.state.xp_needed) == (32, 6, 10)


def test_hud_read_is_rate_limited():
    s, reroll, cards, hud = session(hud_every_s=3.0)
    reroll.present = False
    for i in range(31):
        s.step(frame(i * 0.2))       # 0 → 6.0 giây
    assert hud.calls == 3            # t=0, 3, 6 — không phải 31 lần


# --- trong màn chọn lõi -----------------------------------------------------


def test_reads_once_when_cards_settle():
    s, reroll, cards, hud = session()
    ev = feed(s, 0.0, 6)
    assert isinstance(ev, AdviceReady)
    assert sorted(c[0] for c in cards.calls) == [0, 1, 2]     # mỗi ô đúng một lần
    assert ev.rerolls.available == (True, True, True)


def test_unsettled_cards_are_not_read():
    """Thẻ đang lật (khung nào cũng khác) thì chưa đọc."""
    s, reroll, cards, hud = session()
    for i in range(6):
        s.step(frame(i * 0.2, (60 + i * 30, 60, 60)))
    assert all(slot != 0 for slot, _ in cards.calls)


def test_reroll_triggers_reread_of_that_slot_only():
    s, reroll, cards, hud = session()
    feed(s, 0.0, 5)
    cards.calls.clear()

    reroll.states = ("active", "pressed", "active")           # bấm đổi ô 2
    s.step(frame(1.0, (60, 60, 60)))
    reroll.states = ("active", "disabled", "active")
    ev = feed(s, 1.2, 4, cards=(60, 150, 60))                 # ô 2 đổi nội dung

    assert isinstance(ev, AdviceReady)
    assert {slot for slot, _ in cards.calls} == {1}           # chỉ đọc lại ô vừa đổi
    assert [tuple(c.api_names)[0] for c in ev.cards] == ["DA_60", "DA_150", "DA_60"]
    assert ev.rerolls.available == (True, False, True)


def test_traits_are_read_once_per_screen_not_per_reroll():
    s, reroll, cards, hud = session()
    first = feed(s, 0.0, 5)
    reroll.states = ("active", "pressed", "active")
    s.step(frame(1.0, (60, 60, 60)))
    reroll.states = ("active", "disabled", "active")
    ev = feed(s, 1.2, 4, cards=(60, 150, 60))

    assert cards.trait_calls == 1
    assert "traits" in first.latency_ms and "traits" not in ev.latency_ms
    assert s.advisor.states[-1].active_traits == {"Vanguard": 2}


def test_force_refresh_rereads_traits():
    s, reroll, cards, hud = session()
    feed(s, 0.0, 5)
    s.force_refresh()
    feed(s, 2.0, 4)
    assert cards.trait_calls == 2


def test_empty_trait_read_is_retried_on_the_next_read():
    class LateTraits(FakeCardReader):
        def read_traits(self, image) -> dict[str, int]:
            self.trait_calls += 1
            return {} if self.trait_calls == 1 else {"Vanguard": 2}

    cards = LateTraits()
    s = LiveSession(card_reader=cards, hud_reader=FakeHudReader(), reroll_reader=FakeButtonReader(),
                    advisor=FakeAdvisor(), regions=regions())
    feed(s, 0.0, 5)
    feed(s, 1.0, 5, cards=(60, 60, 210))
    feed(s, 2.0, 5, cards=(60, 60, 30))
    assert cards.trait_calls == 2


def test_latency_names_each_slot_read():
    s, reroll, cards, hud = session()
    first = feed(s, 0.0, 5)
    ev = feed(s, 1.0, 5, cards=(60, 60, 210))
    assert {"card_0", "card_1", "card_2"} <= set(first.latency_ms)
    assert {k for k in ev.latency_ms if k.startswith("card_")} == {"card_2"}


def test_reroll_read_gets_the_other_confirmed_cards_and_stage():
    """Ba the mot luot chao cung bac: the vua doi duoc biet bac qua hai the con lai."""
    class Recording(FakeCardReader):
        seen: list = []

        def read_slot(self, image, slot, stage="", peers=()):
            self.seen.append((slot, stage, tuple(peers)))
            return super().read_slot(image, slot, stage, peers)

    cards = Recording()
    s = LiveSession(card_reader=cards, hud_reader=FakeHudReader(), reroll_reader=FakeButtonReader(),
                    advisor=FakeAdvisor(), regions=regions())
    feed(s, 0.0, 5)
    cards.seen.clear()
    feed(s, 1.0, 5, cards=(60, 60, 210))
    assert cards.seen == [(2, s._screen_stage, ("DA_60", "DA_60"))]


def test_two_quick_rerolls_are_both_caught():
    """Roll hai ô liền tay, mỗi lần chỉ kịp yên 2 khung (record 2026-09-16, game 2)."""
    s, reroll, cards, hud = session()
    feed(s, 0.0, 5)

    reroll.states = ("active", "pressed", "active")
    s.step(frame(1.0))
    reroll.states = ("active", "disabled", "active")
    first = feed(s, 1.2, 2, cards=(60, 150, 60))

    reroll.states = ("pressed", "disabled", "active")
    s.step(frame(1.8, (60, 150, 60)))
    reroll.states = ("disabled", "disabled", "active")
    second = feed(s, 2.0, 2, cards=(200, 150, 60))

    assert isinstance(first, AdviceReady) and isinstance(second, AdviceReady)
    assert [tuple(c.api_names)[0] for c in second.cards] == ["DA_200", "DA_150", "DA_60"]


def test_card_change_without_button_event_still_rereads():
    """Mất nhịp khung hình nên không thấy lúc bấm — nội dung đổi vẫn phải đọc lại."""
    s, reroll, cards, hud = session()
    feed(s, 0.0, 5)
    cards.calls.clear()
    ev = feed(s, 1.0, 5, cards=(60, 60, 210))
    assert isinstance(ev, AdviceReady)
    assert {slot for slot, _ in cards.calls} == {2}


def test_same_screen_emits_once():
    s, reroll, cards, hud = session()
    feed(s, 0.0, 5)
    assert all(isinstance(s.step(frame(2.0 + i * 0.2)), Idle) for i in range(5))


def test_force_refresh_rereads_everything():
    s, reroll, cards, hud = session()
    feed(s, 0.0, 5)
    cards.calls.clear()
    s.force_refresh()
    ev = feed(s, 2.0, 4)
    assert isinstance(ev, AdviceReady)
    assert sorted(slot for slot, _ in cards.calls) == [0, 1, 2]


def test_unread_slot_is_reported_not_hidden():
    class BlindReader(FakeCardReader):
        def read_slot(self, image, slot, stage="", peers=()):
            if slot == 1:
                return CardRead(1, "", "", (), 0.0, "OCR không đọc được")
            return super().read_slot(image, slot)

    s, reroll, cards, hud = session()
    s.card_reader = BlindReader()
    ev = feed(s, 0.0, 5)
    assert isinstance(ev, AdviceReady)
    assert ev.unread_slots == (1,)


def test_no_readable_card_gives_status_not_silence():
    class DeadReader(FakeCardReader):
        def read_slot(self, image, slot, stage="", peers=()):
            return CardRead(slot, "", "", (), 0.0, "OCR trắng")

    s, reroll, cards, hud = session()
    s.card_reader = DeadReader()
    ev = feed(s, 0.0, 5)
    assert isinstance(ev, Status) and len(ev.degraded) == 3


# --- rời màn / ẩn màn -------------------------------------------------------


def test_hiding_the_panel_is_not_leaving_the_screen():
    """Người chơi ẩn màn ~10 s để xem bàn cờ rồi mở lại: không mất lượt reroll."""
    s, reroll, cards, hud = session(grace_s=30.0)
    feed(s, 0.0, 5)
    reroll.states = ("active", "disabled", "active")
    s.step(frame(1.2))

    reroll.present = False
    for i in range(50):                                   # 10 giây không thấy màn
        assert not isinstance(s.step(frame(2.0 + i * 0.2)), Cleared)

    reroll.present = True
    cards.calls.clear()
    ev = feed(s, 13.0, 4, cards=(60, 150, 60))
    assert isinstance(ev, AdviceReady)
    assert ev.rerolls.available == (True, False, True)     # vẫn nhớ ô 2 đã dùng


def test_leaving_the_screen_clears_after_grace():
    s, reroll, cards, hud = session(grace_s=2.0)
    feed(s, 0.0, 5)
    reroll.present = False
    events = [s.step(frame(2.0 + i * 0.5)) for i in range(12)]
    assert sum(isinstance(e, Cleared) for e in events) == 1


def test_seek_backwards_starts_a_new_game():
    s, reroll, cards, hud = session()
    feed(s, 100.0, 5)
    hud.values["gold"] = 99
    s.seek(10.0)
    reroll.present = False
    s.step(frame(10.0))
    reroll.present = True
    ev = feed(s, 11.0, 4)
    assert isinstance(ev, AdviceReady) and ev.state.gold == 99


def test_seek_backwards_lets_the_hud_be_read_again():
    """Tua lui khong duoc de moc doc HUD cu (o tuong lai) chan viec doc HUD cua doan vua tua toi."""
    s, reroll, cards, hud = session(hud_every_s=3.0)
    reroll.present = False
    feed(s, 100.0, 2)
    s.seek(10.0)
    hud.values["gold"] = 77
    s.step(frame(10.0))
    assert s.game_tracker.state().gold == 77


# --- game_id: khoá khối cấp ván (SPEC 12.2) ---------------------------------


def test_game_id_carries_source_and_game_number():
    s, *_ = session(source_id="duc_01")
    ev = feed(s, 0.0, 4)
    assert isinstance(ev, AdviceReady)
    assert s.advisor.game_ids[-1] == "duc_01#1"


def test_no_source_id_means_no_game_id_not_a_guessed_one():
    """Thà không có khoá khối hơn là có một khoá bịa.

    Một khoá bịa ra thì `correlation` sẽ TIN nó và gộp các ván khác nhau vào
    cùng một khối — p-value dễ dãi hơn thật mà không lỗi nào nổ ra.
    """
    s, *_ = session()                      # source_id rỗng
    feed(s, 0.0, 4)
    assert s.advisor.game_ids[-1] is None


def test_detected_new_game_advances_the_block_key():
    s, reroll, cards, hud = session(source_id="duc_01")
    # Mồi HUD ở stage 3-2 trước: phát hiện ván mới cần biết ván CŨ đã tới đâu.
    reroll.present = False
    s.step(frame(0.0))
    reroll.present = True
    feed(s, 4.0, 4)
    assert s.advisor.game_ids[-1] == "duc_01#1"

    # Ra ngoài màn chọn lõi rồi stage tụt về 1-x = ván mới.
    reroll.present = False
    hud.values["stage"] = "1-2"
    s.step(frame(100.0))
    s.step(frame(104.0))                   # van moi can 2 lan doc lien tiep (audit A1)
    reroll.present = True
    feed(s, 108.0, 4, cards=(70, 70, 70))
    assert s.advisor.game_ids[-1] == "duc_01#2"


def test_single_misread_low_stage_does_not_wipe_state():
    """4-2 roi mot lan doc nham 1-2: khong reset, state giu nguyen (audit A1)."""
    s, reroll, cards, hud = session(source_id="duc_01")
    reroll.present = False
    hud.values["stage"] = "4-2"
    s.step(frame(0.0))
    hud.values["stage"] = "1-2"
    s.step(frame(4.0))
    assert s.game_tracker.state().stage == "4-2" and s.game_tracker.state().gold == 32
    assert s._game_index == 1
    hud.values["stage"] = "4-3"
    s.step(frame(8.0))
    assert s.game_tracker.state().stage == "4-3" and s._game_index == 1


def test_two_consecutive_low_stage_reads_start_a_new_game():
    s, reroll, cards, hud = session(source_id="duc_01")
    reroll.present = False
    hud.values["stage"] = "4-2"
    s.step(frame(0.0))
    hud.values["stage"] = "1-1"
    s.step(frame(4.0))
    s.step(frame(8.0))
    assert s.game_tracker.state().stage == "1-1" and s._game_index == 2


def test_hud_failure_on_the_frame_the_screen_closes_still_clears():
    """Doc HUD loi dung khung man dong van phai Cleared, khong de loi khuyen cu (audit A5)."""
    s, reroll, cards, hud = session(grace_s=2.0)
    feed(s, 0.0, 5)
    reroll.present = False

    def boom(image):
        raise RuntimeError("hud hong")

    s.hud_reader.read = boom
    events = [s.step(frame(10.0 + i * 4.0)) for i in range(2)]
    assert any(isinstance(e, Cleared) for e in events)


def test_seek_backwards_does_not_advance_the_block_key():
    """Tua lui gọi `new_game()` để reset state, nhưng KHÔNG phải ván mới.

    Tăng bộ đếm ở đây thì cùng một ván mang khoá khối khác nhau mỗi lần tua, và
    `correlation` sẽ đếm một ván thành nhiều khối độc lập.
    """
    s, reroll, cards, hud = session(source_id="duc_01")
    feed(s, 100.0, 4)
    s.seek(10.0)
    reroll.present = False
    s.step(frame(10.0))
    reroll.present = True
    feed(s, 11.0, 4, cards=(70, 70, 70))
    assert s.advisor.game_ids[-1] == "duc_01#1"


def test_set_source_resets_the_game_counter():
    """Video thứ hai phải bắt đầu lại từ ván 1, không tiếp số của video trước."""
    s, *_ = session(source_id="duc_01")
    s._game_index = 3                      # đã sang ván thứ ba của video này
    s.set_source("nam_01")
    feed(s, 0.0, 4)
    assert s.advisor.game_ids[-1] == "nam_01#1"


def test_reader_failure_becomes_status_not_crash(caplog):
    class Boom:
        def read(self, image):
            raise RuntimeError("template hỏng")

    s, reroll, cards, hud = session()
    s.reroll_reader = Boom()
    with caplog.at_level("WARNING"):
        ev = s.step(frame(0.0))
    # UI chi hien cau ngan tieng Viet; loi Python vao log.
    assert isinstance(ev, Status) and "nút đổi thẻ" in ev.message
    assert "template hỏng" not in ev.message
    assert "template hỏng" in caplog.text


def test_live_core_never_imports_qt():
    """Lõi phải chạy headless: một import Qt ở đây là hai vỏ bắt đầu lệch nhau."""
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent / "src" / "live"
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            assert not any(n.lower().startswith(("pyqt", "pyside")) for n in names), path.name


def test_choices_keep_their_screen_slot_when_an_earlier_slot_is_unread():
    class BlindFirst(FakeCardReader):
        def read_slot(self, image, slot, stage="", peers=()):
            if slot == 0:
                return CardRead(0, "U.R.F", "", (), 0.0, "không khớp tên")
            return super().read_slot(image, slot)

    seen = []

    class SlotAdvisor(FakeAdvisor):
        def advise(self, state, choices=None, **kw):
            seen.append([c.slot for c in choices or []])
            return super().advise(state, choices, **kw)

    s, reroll, cards, hud = session()
    s.card_reader = BlindFirst()
    s.advisor = SlotAdvisor()
    feed(s, 0.0, 5)
    assert seen and seen[-1] == [1, 2]


def test_entering_the_screen_reads_the_stage_shown_on_it():
    """Tua thang vao man chon loi: khong co khung ngoai nao, stage van phai dung."""
    s, reroll, cards, hud = session()
    hud.values["stage"] = "3-2"
    ev = feed(s, 0.0, 5)
    assert isinstance(ev, AdviceReady)
    assert ev.stage == "3-2"


def test_a_long_forward_seek_forgets_the_old_hud():
    s, reroll, cards, hud = session()
    reroll.present = False
    feed(s, 0.0, 2)
    assert s.game_tracker.state().gold == 32
    s.seek(600.0)
    assert "gold" in s.game_tracker.never_seen


def test_a_short_forward_seek_keeps_the_hud():
    s, reroll, cards, hud = session()
    reroll.present = False
    feed(s, 0.0, 2)
    s.seek(5.0)
    assert s.game_tracker.state().gold == 32


# --- lõi đã chọn (directional, việc A) ---------------------------------------


class FakeHeldTracker:
    """Ghi lại vòng đời: chào ở trong màn, quan sát ở ngoài màn."""

    def __init__(self) -> None:
        self.offers: list[tuple[list[str], str]] = []
        self.observed: list[float] = []
        self.resets = 0
        self.known = ["DA_Held"]
        self.closed = False

    def offer_seen(self, candidates, stage, t, card_icons=None) -> None:
        self.offers.append((list(candidates), stage))
        self.card_icons = card_icons

    def observe(self, image, t, stage=None) -> None:
        self.observed.append(t)

    def reset(self) -> None:
        self.resets += 1


def test_held_augments_flow_into_state_and_reset_per_game():
    held = FakeHeldTracker()
    s, reroll, _, _ = session(held_tracker=held)
    reroll.present = False
    s.step(frame(0.0))
    assert held.observed == [0.0]
    reroll.present = True
    feed(s, 1.0, 5)
    assert held.offers and held.offers[-1][0] == ["DA_60", "DA_60", "DA_60"]
    assert set(held.card_icons) == {"DA_60"}
    assert s.advisor.states[-1].augments == ["DA_Held"]
    s.new_game()
    assert held.resets == 1


def test_no_held_tracker_keeps_augments_empty():
    s, _, _, _ = session()
    feed(s, 0.0, 5)
    assert s.advisor.states[-1].augments == []


def test_idle_says_whether_the_augment_screen_is_on_screen():
    """Vo (UI) thoi ve len ban co ngay khi man dong, du phien van giu man them `grace_s` giay."""
    s, reroll, _, _ = session()
    feed(s, 0.0, 5)                                   # trong man, da khuyen
    idle_inside = s.step(frame(1.2))
    assert isinstance(idle_inside, Idle) and idle_inside.screen_visible
    reroll.present = False
    idle_outside = s.step(frame(2.0))
    assert isinstance(idle_outside, Idle) and not idle_outside.screen_visible


def test_hiding_the_screen_for_long_does_not_end_it_while_no_pick_is_seen():
    """Nguoi choi an man di xem 7 nha: bao lau cung la CUNG mot man."""
    held = FakeHeldTracker()
    s, reroll, _, _ = session(held_tracker=held)
    feed(s, 0.0, 5)
    reroll.present = False
    events = [s.step(frame(t)) for t in (10.0, 60.0, 120.0)]
    assert not any(isinstance(e, Cleared) for e in events)
    held.closed = True                                 # dai 10 gio co icon moi -> da chon
    assert isinstance(s.step(frame(121.0)), Cleared)


def test_idle_outside_screen_carries_hud_state_for_the_status_bar():
    """Thanh trạng thái phải chạy liên tục ngoài màn chọn lõi (diễn tập 2026-11-21)."""
    held = FakeHeldTracker()
    s, reroll, _, _ = session(held_tracker=held, hud_every_s=3.0)
    reroll.present = False
    first = s.step(frame(0.0))                         # vừa đọc HUD
    assert isinstance(first, Idle) and first.state is not None
    assert (first.state.gold, first.state.level, first.state.stage) == (32, 6, "3-2")
    assert first.state.augments == ["DA_Held"]
    assert first.never_seen == ("streak",) and first.stale_fields == ()   # fake HUD khong co streak
    between = s.step(frame(1.0))                       # chưa tới lượt đọc HUD
    assert isinstance(between, Idle) and between.state is None


def test_idle_inside_screen_never_carries_state():
    s, _, _, _ = session()
    feed(s, 0.0, 5)
    idle = s.step(frame(1.2))
    assert isinstance(idle, Idle) and idle.state is None


# --- chot the som theo ten doc tu tieu de ------------------------------------


@dataclass
class PeekCardReader(FakeCardReader):
    """Tên theo độ sáng LÀM TRÒN 50: lệch nhỏ (con trỏ chuột) không đổi tên, như thẻ thật."""

    peeks: int = 0

    @staticmethod
    def _value(image, slot: int) -> int:
        return round(int(image[600, (410, 820, 1230)[slot] + 10, 0]) / 50) * 50

    def read_slot(self, image, slot: int, stage: str = "", peers=()) -> CardRead:
        value = self._value(image, slot)
        self.calls.append((slot, value))
        return CardRead(slot, f"card{value}", "", (f"DA_{value}",), 1.0, "ok")

    def peek_title(self, image, slot: int) -> tuple[str, ...]:
        self.peeks += 1
        return (f"DA_{self._value(image, slot)}",)


def peek_session() -> tuple[LiveSession, FakeButtonReader, PeekCardReader]:
    reroll, cards = FakeButtonReader(), PeekCardReader()
    s = LiveSession(card_reader=cards, hud_reader=FakeHudReader(), reroll_reader=reroll,
                    advisor=FakeAdvisor(), regions=regions())
    return s, reroll, cards


def test_cursor_flicker_does_not_hold_back_a_card_whose_title_is_stable():
    """Con trỏ lướt qua ô 1 làm ảnh lệch ~8 mỗi khung: ảnh không bao giờ 'yên', tên thì yên."""
    s, reroll, cards = peek_session()
    events = [s.step(frame(i * 0.2, (60 + 8 * (i % 2), 100, 100))) for i in range(4)]
    shown = [e for e in events if isinstance(e, AdviceReady)]
    assert shown and [c.api_names for c in shown[-1].cards] == [("DA_50",), ("DA_100",), ("DA_100",)]


def test_a_flipping_card_is_never_peeked():
    s, reroll, cards = peek_session()
    for i in range(4):
        s.step(frame(i * 0.2, (60 if i % 2 else 160, 100, 100)))
    assert not any(slot == 0 for slot, _ in cards.calls)


def test_old_title_right_after_a_reroll_press_is_not_shown_again():
    s, reroll, cards = peek_session()
    feed(s, 0.0, 5, cards=(100, 100, 100))
    cards.calls.clear()
    reroll.states = ("pressed", "active", "active")
    s.step(frame(1.0, (100, 100, 100)))
    reroll.states = ("disabled", "active", "active")
    for i in range(2):                                        # thẻ cũ còn trên màn
        s.step(frame(1.2 + i * 0.2, (100, 100, 100)))
    assert cards.calls == []
    ev = feed(s, 1.6, 3, cards=(200, 100, 100))
    assert isinstance(ev, AdviceReady) and ev.cards[0].api_names == ("DA_200",)


def test_early_card_is_read_once_more_when_the_image_settles():
    """Icon thẻ cho dải lõi đã chọn phải cắt từ khung yên, không phải khung còn trượt."""
    s, reroll, cards = peek_session()
    for i in range(2):
        s.step(frame(i * 0.2, (60 + 8 * (i % 2), 100, 100)))
    feed(s, 0.4, 4, cards=(60, 100, 100))
    assert [slot for slot, _ in cards.calls].count(0) == 2
    assert not s.screen_tracker.slots[0].pending


# --- bang toc/he chia trang: nhan chi lay trang 1 ----------------------------


class PagedTraits(FakeCardReader):
    """Bang toc/he co nut phan trang; `page` la trang dang hien tren khung."""

    page: int | None = 1
    page1 = {"DA_18_Blackthorn": 4, "DA_18_Brawler": 2}

    def trait_page(self, image) -> int | None:
        return self.page

    def read_traits(self, image) -> dict[str, int]:
        self.trait_calls += 1
        return dict(self.page1) if self.page == 1 else {"DA_18_Elderwood": 1}


def paged_session(cards: PagedTraits) -> tuple[LiveSession, FakeButtonReader]:
    reroll = FakeButtonReader()
    s = LiveSession(card_reader=cards, hud_reader=FakeHudReader(), reroll_reader=reroll,
                    advisor=FakeAdvisor(), regions=regions())
    return s, reroll


def test_screen_on_page_two_uses_page_one_seen_while_waiting():
    """minh_12 4-2: trang 1 hiện tới 1070 s, người chơi bấm sang trang 2 trước khi mở màn."""
    cards = PagedTraits()
    s, reroll = paged_session(cards)
    reroll.present = False
    feed(s, 0.0, 3, step=4.0)                  # ngoài màn, trang 1: đọc và nhớ
    cards.page = 2
    reroll.present = True
    feed(s, 20.0, 5)
    assert s._traits == cards.page1


def test_screen_on_page_two_without_memory_reads_nothing_from_page_two():
    cards = PagedTraits()
    cards.page = 2
    s, _ = paged_session(cards)
    feed(s, 0.0, 5)
    assert s._traits == {} and cards.trait_calls == 0


def test_unpaged_panel_is_not_read_while_waiting():
    cards = PagedTraits()
    cards.page = None
    s, reroll = paged_session(cards)
    reroll.present = False
    feed(s, 0.0, 3, step=4.0)
    assert cards.trait_calls == 0


def test_emit_key_changes_with_traits_items_augments():
    """A11: chi doi trait/do/loi (cung gold/level/the) van ra goi y moi."""
    from types import SimpleNamespace

    from src.live.session import LiveSession

    def key(**kw):
        base = dict(gold=10, level=5, hp=100, xp=0, stage="3-2", active_traits={},
                    completed_items=[], item_components=[], augments=[])
        base.update(kw)
        return LiveSession._emit_key([], SimpleNamespace(**base))

    base = key()
    assert key(active_traits={"Vanguard": 2}) != base
    assert key(completed_items=["DA_InfinityEdge"]) != base
    assert key(item_components=["DA_Component_RecurveBow"]) != base
    assert key(augments=["DA_X"]) != base
    assert key() == base
