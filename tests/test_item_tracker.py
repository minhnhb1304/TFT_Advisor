"""ItemTracker: doc do luc chuan bi, giu lan doc gan nhat cho man chon loi."""

from __future__ import annotations

from src.live.item_tracker import ItemTracker, held_items
from src.vision.unit_items import Bar, ItemCell, UnitItems


class FakeReader:
    def __init__(self, *reads):
        self.reads = list(reads)
        self.calls = 0

    def read(self, image):
        self.calls += 1
        return self.reads.pop(0)


def unit(*names):
    return UnitItems(Bar(0, 0, 60, 4), tuple(ItemCell(0, 0, 23, n) for n in names))


def test_splits_components_and_completed_and_skips_uncertain():
    tracker = ItemTracker(FakeReader([unit("DA_GuinsoosRageblade", None), unit("DA_Component_BFSword")]))
    assert tracker.observe(None, 0.0)
    assert tracker.completed == ["DA_GuinsoosRageblade"]
    assert tracker.components == ["DA_Component_BFSword"]
    assert tracker.uncertain == 1


def test_reads_at_most_every_period_and_keeps_last():
    reader = FakeReader([unit("DA_InfinityEdge")], [unit("DA_KrakensFury")])
    tracker = ItemTracker(reader, every_s=5.0)
    tracker.observe(None, 0.0)
    assert not tracker.observe(None, 3.0)
    assert tracker.observe(None, 6.0) and tracker.completed == ["DA_KrakensFury"]
    assert reader.calls == 2


def test_combat_frames_do_not_overwrite():
    reader = FakeReader([unit("DA_InfinityEdge")])
    tracker = ItemTracker(reader, every_s=0.0, in_combat=lambda image: image == "combat")
    tracker.observe("planning", 0.0)
    assert not tracker.observe("combat", 1.0)
    assert tracker.completed == ["DA_InfinityEdge"] and reader.calls == 1


def test_apply_and_reset():
    class State:
        completed_items: list = []
        item_components: list = []

    tracker = ItemTracker(FakeReader([unit("DA_InfinityEdge", "DA_Component_TearOfTheGoddess")]))
    tracker.observe(None, 0.0)
    state = tracker.apply(State())
    assert state.completed_items == ["DA_InfinityEdge"]
    assert state.item_components == ["DA_Component_TearOfTheGoddess"]
    tracker.reset()
    assert tracker.completed == [] and tracker.observe is not None


def test_thiefs_gloves_random_items_are_not_held():
    """Gang Dao Tac chiem 3 o: 2 mon ngau nhien bi bo, IE that tren tuong khac van tinh."""
    units = [unit("DA_ThiefsGloves", "DA_InfinityEdge", "DA_KrakensFury"), unit("DA_InfinityEdge")]
    assert held_items(units) == (["DA_ThiefsGloves", "DA_InfinityEdge"], [])
    tracker = ItemTracker(FakeReader(units))
    tracker.observe(None, 0.0)
    assert tracker.completed == ["DA_ThiefsGloves", "DA_InfinityEdge"]


def test_bench_items_are_held_too():
    tracker = ItemTracker(FakeReader([unit("DA_InfinityEdge")]),
                          bench=lambda image: ["DA_Component_RecurveBow", "DA_Crownguard"])
    tracker.observe(None, 0.0)
    assert tracker.completed == ["DA_InfinityEdge", "DA_Crownguard"]
    assert tracker.components == ["DA_Component_RecurveBow"]


def test_frame_without_own_units_keeps_last_read():
    tracker = ItemTracker(FakeReader([unit("DA_InfinityEdge")], []), every_s=0.0,
                          bench=lambda image: ["DA_Component_RecurveBow"])
    tracker.observe(None, 0.0)
    assert not tracker.observe(None, 1.0)
    assert tracker.completed == ["DA_InfinityEdge"]


def test_never_read_marks_items_unread():
    """Chua doc lan nao trong van thi ItemFit phai trung tinh, khong coi la trang tay."""
    from src.game_state.models import GameState

    tracker = ItemTracker(FakeReader([unit("DA_InfinityEdge")]))
    assert "items" in tracker.apply(GameState(unread=("gold",))).unread
    tracker.observe(None, 0.0)
    assert "items" not in tracker.apply(GameState()).unread
    tracker.reset()
    assert "items" in tracker.apply(GameState()).unread


def test_occluded_later_read_does_not_drop_items():
    """minh_07 4-1: doc sau giao tranh bi che mat 2 mon; giu lan doc nhieu do hon trong cua so."""
    full = [unit("DA_InfinityEdge", "DA_KrakensFury"), unit("DA_Component_BFSword")]
    hidden = [unit("DA_InfinityEdge")]
    tracker = ItemTracker(FakeReader(full, hidden), every_s=0.0, window_s=60.0)
    tracker.observe(None, 0.0)
    tracker.observe(None, 10.0)
    assert tracker.completed == ["DA_InfinityEdge", "DA_KrakensFury"]
    assert tracker.components == ["DA_Component_BFSword"]


def test_reads_older_than_window_are_dropped():
    tracker = ItemTracker(FakeReader([unit("DA_InfinityEdge", "DA_KrakensFury")], [unit("DA_InfinityEdge")]),
                          every_s=0.0, window_s=60.0)
    tracker.observe(None, 0.0)
    tracker.observe(None, 100.0)
    assert tracker.completed == ["DA_InfinityEdge"]


def test_crafting_keeps_latest_equal_weight_read():
    """Ghep 2 manh thanh 1 mon: so manh quy doi khong doi, lay lan doc moi nhat."""
    tracker = ItemTracker(FakeReader([unit("DA_Component_BFSword", "DA_Component_BFSword")],
                                     [unit("DA_Deathblade")]), every_s=0.0)
    tracker.observe(None, 0.0)
    tracker.observe(None, 5.0)
    assert tracker.completed == ["DA_Deathblade"] and tracker.components == []


def test_partial_read_is_marked_so_reasons_skip_item_counts():
    """Con o khong nhan ra -> `items_partial`: diem van dung so da doc, cau khong ke so mon."""
    from src.game_state.models import GameState

    partial = ItemTracker(FakeReader([unit("DA_GuinsoosRageblade", None)]))
    partial.observe(None, 0.0)
    assert "items_partial" in partial.apply(GameState()).unread
    full = ItemTracker(FakeReader([unit("DA_GuinsoosRageblade")]))
    full.observe(None, 0.0)
    assert "items_partial" not in full.apply(GameState()).unread


def test_bench_unknown_slots_count_as_uncertain():
    """A9: o do tren thanh do co do nhung khong nhan ra -> uncertain (items_partial)."""
    tracker = ItemTracker(FakeReader([unit("DA_InfinityEdge")]), bench=lambda image: [],
                          bench_unknown=lambda: 2)
    tracker.observe(None, 0.0)
    assert tracker.uncertain == 2


def test_bench_read_counts_unknown_slots():
    import numpy as np

    from src.vision.bench_items import bench_read

    class NoMatch:
        def classify(self, cell):
            return None, 0.0, 0.0, ()

    frame = np.random.default_rng(0).integers(0, 255, (1080, 1920, 3), dtype=np.uint8)
    names, unknown = bench_read(frame, NoMatch())
    assert names == [] and unknown > 0
