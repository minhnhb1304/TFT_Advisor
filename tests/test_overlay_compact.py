"""Overlay che do gon (P1): chip, vien, mot dong ket luan, phim/co doi che do. Khong dung Qt."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from src.capture.regions import Region, ScreenRegions
from src.replay import overlay, theme
from src.replay.bands import CLOSE
from src.replay.overlay import OverlayMode, compact_labels
from src.replay.viewmodel import (CardLabelVM, ChipVM, PlanMarkVM, SlotVM, VerdictVM, build_view, compact_chips,
                                  compact_verdict)

ROOT = Path(__file__).resolve().parent.parent


def regions_16_10() -> ScreenRegions:
    """Profile 16:10 cua dat_01 (diem neo `center`) - cung so lieu voi test_replay_shell."""
    boxes = {f"card_text_{i}": Region(0.213542 + 0.213541 * i, 0.476852, 0.145833, 0.171296, "center")
             for i in range(3)}
    boxes |= {f"reroll_{i}": Region(0.260417 + 0.213541 * i, 0.772222, 0.052083, 0.048148, "center")
              for i in range(3)}
    return ScreenRegions({"augment_select": boxes}, {}, {})


def slots(scores=(0.50, 0.46, 0.40), tiers=("A", "B", "")):
    return [SlotVM(i, f"Lõi {i}", tier=t, score=s, rank=1 + i) for i, (s, t) in enumerate(zip(scores, tiers))]


def card(slot, group, text):
    return CardLabelVM(slot, group, text)


def intersects(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# -- L2: compact_chips ----------------------------------------------------

def test_chip_is_tier_plus_label_and_never_invents_a_tier():
    chips = compact_chips(slots(), [card(0, "fast89", "Fast 8/9"), card(2, "reroll", "Reroll")])
    by_slot = {c.slot: c for c in chips}
    assert by_slot[0].text == "A · Fast 8/9"
    assert by_slot[1].text == "B"                       # khong co nhan -> chi bac
    assert by_slot[2].text == "Reroll" and by_slot[2].tier == ""   # khong co bac -> chi nhan


def test_at_most_one_chip_per_card_and_none_for_empty_cards():
    labels = [card(0, "fast89", "Fast 8/9"), card(0, "fast89", "Fast 8/9"), card(0, "reroll", "Reroll")]
    chips = compact_chips(slots(tiers=("A", "", "")), labels)
    assert [c.slot for c in chips] == [0]               # o 1, 2 khong bac/nhan -> khong chip
    assert chips[0].tokens == ("Fast 8/9", "Reroll")     # gop, khong lap nhan
    assert chips[0].plans == ("fast89", "reroll")       # khoa mau theo nhom


# -- L1: nhan ve (chip) khong so; diem tung loi di rieng (yeu cau 2026-12-14) ---

NUMERIC = re.compile(r"\d+[.,]\d+|#\d|[+\-−]\d|\d+\s*%")


@pytest.mark.parametrize("action,delta", [("CHỌN", 0.30), ("ĐỔI", 0.04)])
def test_compact_labels_carry_no_scores_or_deltas(action, delta):
    verdict = VerdictVM(action, 0, "Lõi", delta, note="ngưỡng 0.540", edge="hơn 0.12")
    labels = compact_labels(slots(), verdict, [card(0, "fast89", "Fast 8/9")])
    assert labels and not [t for t in labels if NUMERIC.search(t)]
    assert not any(s.score_text in t for t in labels for s in slots())


def test_compact_chip_shows_score_and_rank_for_scored_cards_only():
    cards = [card(0, "fast89", "Fast 8/9")]
    vm = slots(scores=(0.58, 0.46, 0.40), tiers=("A", "", ""))
    vm[2] = SlotVM(2, "Lõi 2", unread=True)                   # chua doc: khong diem
    by_slot = {c.slot: (c, s) for c, s in overlay.scored_chips(vm, cards, [])}
    assert by_slot[0][1] == "0,58 · #1" and by_slot[1][1] == "0,46 · #2"
    assert 2 not in by_slot                                   # khong bac/nhan/diem -> khong chip
    head, _ = overlay.chip_parts(*by_slot[0])
    assert "".join(t for t, _ in head) == "0,58 · #1 · A · Fast 8/9"
    head, _ = overlay.chip_parts(*by_slot[1])
    assert "".join(t for t, _ in head) == "0,46 · #2"
    assert overlay.score_label(SlotVM(0, "x")) == ""


def test_full_mode_still_has_the_numbers():
    assert overlay.badge_text(SlotVM(0, "x", score=0.5, rank=1)) == "#1  0,50"
    assert VerdictVM("CHỌN", 0, "x", 0.3).delta_text


# -- L4: vien / ket luan theo do chenh ------------------------------------

def _view(top, second):
    from types import SimpleNamespace as NS

    cards = [NS(slot=i, title=f"T{i}", api_names=(f"A{i}",), confidence=1.0, reason="") for i in range(3)]
    entries = [NS(api_name=f"A{i}", name=f"n{i}", total=v, components={}, reasons=[])
               for i, v in enumerate((top, second, 0.1))]
    event = NS(cards=cards, bundle=NS(ranking=NS(entries=entries), reroll=None, economy=[],
                                      stale_data=[]), state=None, rerolls=None)
    return build_view(event)[1:]


def test_gap_below_close_has_no_border_and_names_both_slots():
    verdict, vm_slots = _view(0.50, 0.49)                # gap 0.01 < close 0.02
    assert verdict.band is CLOSE and verdict.close_slots == (0, 1)
    assert compact_verdict(verdict) == "Sát nút: ô 1 ≈ ô 2"
    assert any(s.recommended for s in vm_slots)
    assert overlay.border_slots(verdict, vm_slots) == []


def test_clear_lead_gets_the_border():
    verdict, vm_slots = _view(0.50, 0.40)
    assert verdict.band is None and compact_verdict(verdict).startswith("CHỌN Ô 1")
    assert overlay.border_slots(verdict, vm_slots) == [0]


def test_reroll_advice_draws_ring_label_but_no_card_border():
    verdict = VerdictVM("ĐỔI", 1, "Lõi 1", 0.04)
    assert overlay.border_slots(verdict, [SlotVM(1, "x", recommended=True)]) == []
    assert compact_labels(slots(), verdict)[-1] == "ĐỔI"


# -- L3: layout -----------------------------------------------------------

def default_regions() -> ScreenRegions:
    return ScreenRegions.load(ROOT / "config" / "screen_regions.yaml")


@pytest.mark.parametrize("make,size", [(default_regions, (1920, 1080)), (regions_16_10, (1728, 1080)),
                                       (default_regions, (1600, 900))])
def test_chip_never_touches_description_or_reroll_button(make, size):
    lay = overlay.layout(make(), *size)
    assert lay.chip_font * 1080 / size[1] >= 18 - 1      # >= 18 px quy ve 1080p
    for chip, card, reroll in zip(lay.chips, lay.cards, lay.rerolls):
        assert not intersects(chip, card) and not intersects(chip, reroll)
        assert chip[1] > card[3] and chip[3] < reroll[1]  # nam giua o chu va nut doi
        assert chip[2] - chip[0] >= 120                   # du rong cho "S · F9 F8 R"


# -- tuong phan va chu ----------------------------------------------------

def test_chip_and_verdict_colors_meet_4_5_contrast_on_solid_background():
    theme.apply("arena")
    colors = [*(overlay.tier_text_color(k) for k in (*theme.TIER_COLORS, "Z")), *theme.PLAN_COLORS.values(), overlay.COMPACT_DIM,
              theme.ACCENT, theme.WARN, overlay.COMPACT_TEXT]
    assert overlay.COMPACT_BG[3] == 255
    for color in colors:
        assert theme.contrast(color, overlay.COMPACT_BG) >= 4.5, color


# -- L5: che do -----------------------------------------------------------

def test_mode_cycles_compact_full_off_and_defaults_to_compact():
    assert OverlayMode.COMPACT.next() is OverlayMode.FULL
    assert OverlayMode.FULL.next() is OverlayMode.OFF
    assert OverlayMode.OFF.next() is OverlayMode.COMPACT


def test_off_mode_draws_nothing():
    class Boom:
        def __getattr__(self, name):
            raise AssertionError(f"OFF khong duoc cham painter: {name}")

    overlay.paint(Boom(), overlay.layout(regions_16_10(), 1728, 1080), slots(), VerdictVM("CHỌN", 0, "x"),
                  mode=OverlayMode.OFF)


def test_run_live_mode_flag():
    import run_live

    parser = run_live.build_parser()
    assert parser.parse_args([]).mode == "compact"
    assert parser.parse_args(["--mode", "full"]).mode == "full"
    assert parser.parse_args(["--mode", "off"]).mode == "off"
    with pytest.raises(SystemExit):
        parser.parse_args(["--mode", "tiny"])


# -- dau huong (plan-selector phase 3) -------------------------------------

WORST = ChipVM(0, "A", ("fast89",), ("Fast 8/9",), PlanMarkVM(0, ("fast9", "fast8"), ("F9", "F8")))
AGREE = ChipVM(0, "A", ("reroll",), ("Reroll",), PlanMarkVM(0, ("fast9", "fast8", "reroll"), ("F9", "F8", "R"), True))


def test_chip_text_packs_tier_label_and_mark():
    assert WORST.text == "A · Fast 8/9 · ▸F9 F8"
    assert AGREE.text == "A · Reroll · ▸Mọi hướng"
    head, mark = overlay.chip_parts(WORST)
    assert "".join(t for t, _ in head) == "A · Fast 8/9" and "".join(t for t, _ in mark) == "▸F9 F8"


def test_chip_wraps_to_two_rows_instead_of_cutting_text():
    width = len                                       # 1 ky tu = 1 don vi
    assert len(overlay.chip_rows(WORST, width, 100)) == 1
    rows = overlay.chip_rows(WORST, width, 10)
    assert len(rows) == 2 and "".join(t for r in rows for t, _ in r) == "A · Fast 8/9▸F9 F8"
    only_mark = ChipVM(0, "", (), (), WORST.mark)
    assert len(overlay.chip_rows(only_mark, width, 1)) == 1   # mot phan thi khong tach


@pytest.mark.parametrize("make,size", [(default_regions, (1920, 1080)), (regions_16_10, (1728, 1080)),
                                       (default_regions, (1600, 900))])
def test_second_chip_row_and_full_mark_row_stay_in_the_gap(make, size):
    lay = overlay.layout(make(), *size)
    ph = max(10, int(lay.badge_h * 0.8))
    for chip, card, reroll in zip(lay.chips, lay.cards, lay.rerolls):
        upper_top = chip[1] - (chip[3] - chip[1] + overlay.CHIP_ROW_GAP)
        assert upper_top > card[3]                    # dong tren khong de o mo ta
        assert ph <= chip[3] - chip[1]                # che do day du: hang nhan + dau huong nam gon trong khe chip

