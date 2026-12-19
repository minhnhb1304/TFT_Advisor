"""Chi so cham goi y augment theo man (src/eval/advice_metrics.py)."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

from src.eval.advice_metrics import (
    band_of_gap,
    bottom_screens,
    breakdown,
    group_of,
    last_credit,
    mean_rank,
    paired,
    random_metrics,
    screen_metrics,
    sign_test,
    summarize,
    top1_credit,
    wilson,
)

ROOT = Path(__file__).resolve().parents[1]


def test_top1_strict_and_ties():
    assert top1_credit([0.9, 0.5, 0.1], 0) == 1.0
    assert top1_credit([0.9, 0.5, 0.1], 1) == 0.0
    assert top1_credit([0.9, 0.9, 0.1], 1) == pytest.approx(0.5)
    assert top1_credit([0.4, 0.4, 0.4], 2) == pytest.approx(1 / 3)


def test_last_strict_and_ties():
    assert last_credit([0.9, 0.5, 0.1], 2) == 1.0
    assert last_credit([0.9, 0.5, 0.1], 1) == 0.0
    assert last_credit([0.9, 0.1, 0.1], 2) == pytest.approx(0.5)


def test_mean_rank_averages_ties():
    assert mean_rank([0.9, 0.5, 0.1], 0) == 1
    assert mean_rank([0.9, 0.5, 0.1], 2) == 3
    assert mean_rank([0.9, 0.9, 0.1], 0) == 1.5
    assert mean_rank([0.4, 0.4, 0.4], 1) == 2
    assert mean_rank([0.9, 0.1, 0.1], 1) == 2.5


def test_random_matches_all_tied_screen():
    # Mot bo xep hang cho diem bang nhau het = ngau nhien.
    tied = screen_metrics([0.3, 0.3, 0.3], 1)
    rnd = random_metrics(3)
    for key in ("top1", "last", "rank"):
        assert tied[key] == pytest.approx(rnd[key])


def test_within_delta_group_and_band():
    m = screen_metrics([0.50, 0.49, 0.30], 1, close=0.02, far=0.10)
    assert m["top1"] == 0.0 and m["within"] == 1.0
    assert m["group"] == 2 and m["within_random"] == pytest.approx(2 / 3)
    assert m["band"] == "sat_nut" and m["gap"] == pytest.approx(0.01)
    far = screen_metrics([0.50, 0.30, 0.20], 1, close=0.02, far=0.10)
    assert far["within"] == 0.0 and far["group"] == 1 and far["band"] == "xa"


def test_tier_has_no_within():
    assert "within" not in screen_metrics([2.0, 1.0, 1.0], 0)


def test_band_edges():
    assert band_of_gap(0.0199, 0.02, 0.10) == "sat_nut"
    assert band_of_gap(0.02, 0.02, 0.10) == "lech"
    assert band_of_gap(0.10, 0.02, 0.10) == "xa"


def test_picked_out_of_range():
    with pytest.raises(ValueError):
        screen_metrics([0.1, 0.2], 2)


def test_wilson_known_values():
    lo, hi = wilson(7, 15)
    assert lo == pytest.approx(0.2481, abs=1e-3) and hi == pytest.approx(0.6988, abs=1e-3)
    lo, hi = wilson(0, 10)
    assert lo == 0.0 and 0 < hi < 0.35
    lo, hi = wilson(10, 10)
    assert hi == pytest.approx(1.0) and lo > 0.65
    lo, hi = wilson(4.5, 10)  # diem phan so van cho khoang hop le
    assert 0 < lo < 0.45 < hi < 1
    assert all(math.isnan(x) for x in wilson(0, 0))


def test_group_of():
    assert group_of("development", "minh") == "dev"
    assert group_of("development", "dat") == "dev"
    assert group_of("heldout", "minh") == "A"
    assert group_of("heldout", "dat") == "B"
    assert group_of("heldout", "chien") == "B"
    assert group_of("heldout", "maris") == "C"
    assert group_of("heldout", "ai_do") is None


def _row(video, stage, on, off, picked):
    return {"video": video, "stage": stage, "metrics": {
        "random": random_metrics(len(on)),
        "tier": screen_metrics([1.0] * len(on), picked),
        "off": screen_metrics(off, picked, close=0.02, far=0.10),
        "on": screen_metrics(on, picked, close=0.02, far=0.10),
    }}


def test_summarize_and_breakdown():
    rows = [
        _row("v1", "2-1", [0.9, 0.5, 0.1], [0.5, 0.9, 0.1], 0),   # bat trung, tat truot
        _row("v1", "3-2", [0.5, 0.5, 0.1], [0.1, 0.5, 0.9], 0),   # bat hoa 1/2, tat bet
        _row("v2", "2-1", [0.2, 0.9, 0.1], [0.9, 0.5, 0.1], 0),   # bat truot, tat trung
    ]
    s = summarize(rows)
    assert s["n_screens"] == 3 and s["n_games"] == 2
    assert s["on"]["top1"]["sum"] == pytest.approx(1.5)
    assert s["off"]["top1"]["sum"] == pytest.approx(1.0)
    assert s["off"]["last"]["sum"] == pytest.approx(1.0)
    assert s["tier"]["top1"]["rate"] == pytest.approx(1 / 3)
    assert "within" not in s["tier"] and "within" in s["on"]
    assert s["random"]["rank"]["mean"] == pytest.approx(2.0)
    # bat: gap 0.4 (xa), 0.0 (sat nut), 0.7 (xa)
    assert s["on"]["bands"]["xa"]["n"] == 2 and s["on"]["bands"]["xa"]["sum"] == pytest.approx(1.0)
    assert s["on"]["bands"]["sat_nut"]["sum"] == pytest.approx(0.5)
    assert s["on"]["bands"]["lech"]["n"] == 0
    b = breakdown(rows)
    assert set(b) == {"all", "2-1", "3-2"}
    assert b["2-1"]["n_screens"] == 2 and b["3-2"]["n_games"] == 1


def test_heldout_refused_without_freeze_ok():
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_plan_advice as E  # noqa: PLC0415

    with pytest.raises(SystemExit) as exc:
        E.main(["--heldout", "--no-items", "--group", "C"])
    assert "TỪ CHỐI" in str(exc.value.code)


def test_items_before_takes_frame_with_most_items():
    """Khung sau giao tranh bi che (it do hon) khong thay khung day du truoc do."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_plan_advice as E  # noqa: PLC0415
    from src.vision.unit_items import Bar, ItemCell, UnitItems  # noqa: PLC0415

    def unit(*names):
        return UnitItems(Bar(0, 0, 60, 4), tuple(ItemCell(0, 0, 23, n) for n in names))

    reads = {98.0: [unit("DA_InfinityEdge", "DA_KrakensFury")], 99.0: [unit("DA_InfinityEdge")]}

    class Cap:
        t = 0.0

        def set(self, _prop, ms):
            self.t = ms / 1000

        def read(self):
            return True, self.t

    class Reader:
        def read(self, frame):
            return reads.get(frame, [])

    import src.vision.bench_items as bench  # noqa: PLC0415
    import src.vision.unit_items as ui  # noqa: PLC0415
    orig = bench.bench_items, ui.find_health_bars
    bench.bench_items = lambda frame, reader: []
    ui.find_health_bars = lambda frame, own=True: [1] if frame == 97.0 else []  # 97 s: dang giao tranh
    reads[97.0] = [unit("DA_ThiefsGloves")] * 3                                  # do tuong dich, phai bo
    try:
        t, completed, parts = E.items_before(Cap(), Reader(), 100.0, lookback=5.0, step=1.0)
    finally:
        bench.bench_items, ui.find_health_bars = orig
    assert (t, completed, parts) == (98.0, ["DA_InfinityEdge", "DA_KrakensFury"], [])


# -- tieu chi held-out (docs/playtest-fixes/heldout-criteria.md) ---------------------------


def test_sign_test_exact_two_sided():
    """Dev 2026-12-18: bat vs chi bac 12/3 -> p = 2 * (1+15+105+455) / 2^15 = 0,035."""
    assert sign_test(12, 3) == pytest.approx(1152 / 32768)
    assert sign_test(3, 12) == sign_test(12, 3)
    assert sign_test(0, 0) == 1.0
    assert sign_test(5, 5) == 1.0


def test_paired_counts_sign_of_fractional_credit():
    rows = [
        _row("v1", "2-1", [0.9, 0.5, 0.1], [0.5, 0.9, 0.1], 0),   # bat 1, tat 0 -> thang
        _row("v1", "3-2", [0.5, 0.5, 0.1], [0.1, 0.5, 0.9], 0),   # bat 1/2, tat 0 -> thang (chi xet dau)
        _row("v2", "2-1", [0.2, 0.9, 0.1], [0.9, 0.5, 0.1], 0),   # bat 0, tat 1 -> thua
        _row("v2", "3-2", [0.9, 0.5, 0.1], [0.9, 0.5, 0.1], 0),   # nhu nhau
    ]
    pr = paired(rows, "on", "off")
    assert (pr["wins"], pr["losses"], pr["same"], pr["n"]) == (2, 1, 1, 4)
    assert pr["p_two_sided"] == pytest.approx(sign_test(2, 1))


def test_bottom_screens_lists_each_last_place_with_tie_share():
    rows = [
        {**_row("v1", "2-1", [0.1, 0.5, 0.9], [0.5, 0.5, 0.5], 0), "picked": "A", "top_on": "C"},
        {**_row("v1", "3-2", [0.1, 0.1, 0.9], [0.5, 0.5, 0.5], 0), "picked": "A", "top_on": "C"},
        {**_row("v2", "2-1", [0.9, 0.5, 0.1], [0.5, 0.5, 0.5], 0), "picked": "A", "top_on": "A"},
    ]
    out = bottom_screens(rows, "on")
    assert [(b["video"], b["stage"], b["top"]) for b in out] == [("v1", "2-1", "C"), ("v1", "3-2", "C")]
    assert [b["credit"] for b in out] == pytest.approx([1.0, 0.5])
