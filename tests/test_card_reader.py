"""HybridCardReader: OCR truoc, Gemini chi cho o OCR khong chac, Gemini loi thi giu OCR."""

from __future__ import annotations

from typing import Any

import numpy as np

from src.live.card_reader import GeminiCardReader, HybridCardReader
from src.vision.augment_reader import AugmentReading, CardRead

FRAME = np.zeros((4, 4, 3), dtype=np.uint8)


class StubReader:
    def __init__(self, cards: dict[int, CardRead], traits: dict[str, int] | None = None,
                 error: Exception | None = None) -> None:
        self.cards = cards
        self.traits = traits or {}
        self.error = error
        self.calls: list[int] = []

    def read_slot(self, frame: np.ndarray, slot: int, stage: str = "", peers=()) -> CardRead:
        self.calls.append(slot)
        if self.error is not None:
            raise self.error
        return self.cards[slot]

    def read_traits(self, frame: np.ndarray) -> dict[str, int]:
        return dict(self.traits)

    def cached_traits(self, frame: np.ndarray) -> dict[str, int] | None:
        return dict(self.traits) if self.calls else None


def _card(slot: int, *names: str, reason: str = "") -> CardRead:
    return CardRead(slot, names[0] if names else "", "", tuple(names), 1.0 if names else 0.0, reason)


def _hybrid(ocr: Any, gemini: Any) -> HybridCardReader:
    return HybridCardReader(ocr, gemini)


def test_unambiguous_ocr_never_calls_gemini() -> None:
    ocr = StubReader({0: _card(0, "A")}, traits={"T": 2})
    gemini = StubReader({0: _card(0, "B")}, traits={"G": 3})
    reader = _hybrid(ocr, gemini)

    assert reader.read_slot(FRAME, 0).api_names == ("A",)
    assert gemini.calls == []
    assert reader.read_traits(FRAME) == {"T": 2}


def test_empty_ocr_falls_back_to_gemini_and_its_traits() -> None:
    ocr = StubReader({1: _card(1, reason="không khớp")}, traits={"T": 2})
    gemini = StubReader({1: _card(1, "B")}, traits={"G": 3})
    reader = _hybrid(ocr, gemini)

    assert reader.read_slot(FRAME, 1).api_names == ("B",)
    assert reader.read_traits(FRAME) == {"G": 3}


def test_ambiguous_ocr_asks_gemini() -> None:
    ocr = StubReader({0: _card(0, "A1", "A2")})
    gemini = StubReader({0: _card(0, "A2")})

    assert _hybrid(ocr, gemini).read_slot(FRAME, 0).api_names == ("A2",)


def test_gemini_error_keeps_ocr_result() -> None:
    ocr = StubReader({0: _card(0, "A1", "A2", reason="cặp trùng tên")}, traits={"T": 2})
    gemini = StubReader({}, error=RuntimeError("503 UNAVAILABLE"))
    reader = _hybrid(ocr, gemini)

    card = reader.read_slot(FRAME, 0)
    assert card.api_names == ("A1", "A2")
    assert "503" in card.reason
    assert reader.read_traits(FRAME) == {"T": 2}


def test_gemini_refusal_keeps_ocr_reason() -> None:
    ocr = StubReader({2: _card(2, reason="OCR không đọc được chữ nào trên thẻ")})
    gemini = StubReader({2: _card(2, reason="Lỗi gọi Gemini: 429")})

    card = _hybrid(ocr, gemini).read_slot(FRAME, 2)
    assert card.api_names == ()
    assert "OCR không đọc được" in card.reason and "429" in card.reason


def test_gemini_calls_count_network_reads_only() -> None:
    class Reader:
        def __init__(self, sources: list[str]) -> None:
            self.sources = sources

        def read(self, frame: np.ndarray) -> AugmentReading:
            return AugmentReading((_card(0, "A"),), {}, self.sources.pop(0), 0.0)

    gemini = GeminiCardReader(Reader(["gemini:flash", "cache"]))  # type: ignore[arg-type]
    gemini.read_slot(FRAME, 0)
    gemini.read_slot(FRAME, 0)              # cung khung: khong goi lai reader
    gemini.read_slot(FRAME + 1, 0)          # khung moi nhung trung cache aHash
    assert gemini.calls == 1


# --- OcrCardReader: duong nhanh dai tieu de --------------------------------

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from src.capture.regions import Region, ScreenRegions  # noqa: E402
from src.knowledge.name_index import NameIndex  # noqa: E402
from src.live.card_reader import OcrCardReader, tiered_augments  # noqa: E402

INDEX = Path("data/name_index.json")
needs_index = pytest.mark.skipif(not INDEX.exists(), reason="chua chay scripts/build_name_index.py")
BIG = np.zeros((1080, 1920, 3), dtype=np.uint8)


def _regions() -> ScreenRegions:
    return ScreenRegions(
        screens={"augment_select": {"card_text_0": Region.from_pixels(410, 515, 690, 700, 1920, 1080)}},
        blockers={}, meta={},
    )


def _ocr_reader(title: list[str], full: list[str]) -> tuple[OcrCardReader, list[int]]:
    full_calls: list[int] = []

    def full_ocr(img: np.ndarray) -> list[str]:
        full_calls.append(img.shape[0])
        return full

    reader = OcrCardReader(_regions(), NameIndex.load(INDEX), ocr=full_ocr, title_ocr=lambda img: title)
    return reader, full_calls


@needs_index
def test_single_tier_title_skips_the_full_read() -> None:
    reader, full_calls = _ocr_reader(["Ăn Trộm"], ["sai"])
    card = reader.read_slot(BIG, 0)
    assert card.api_names == ("DA_Pilfer",)
    assert full_calls == []


@needs_index
def test_tiered_title_is_read_again_in_full() -> None:
    """Nhan dang khong det hay doc 'III' thanh 'II' - ten nhieu bac khong tin duong nhanh."""
    reader, full_calls = _ocr_reader(["Phước Lành Vũ Trụ II"], ["Phước Lành Vũ Trụ III", "mô tả"])
    card = reader.read_slot(BIG, 0)
    assert card.api_names == ("DA_CelestialBlessingIII",)
    assert len(full_calls) == 1


@needs_index
def test_unreadable_title_falls_back_to_full_read() -> None:
    reader, full_calls = _ocr_reader([], ["Ăn Trộm"])
    assert reader.read_slot(BIG, 0).api_names == ("DA_Pilfer",)
    assert len(full_calls) == 1


@needs_index
def test_tier_families_cover_numerals_and_plus() -> None:
    tiered = tiered_augments(NameIndex.load(INDEX))
    assert {"DA_CelestialBlessingII", "DA_CelestialBlessingIII", "DA_SalvageBinPlus"} <= tiered
    assert "DA_Pilfer" not in tiered


FAMILY_ROUNDS = {
    "DA_BoosterPack": ["2-1"], "DA_BoosterPackPlus": ["3-2"], "DA_BoosterPackPlusPlus": ["4-2"],
    "DA_CelestialBlessingI": ["3-2", "4-2"], "DA_CelestialBlessingII": ["3-2", "4-2"],
    "DA_CelestialBlessingIII": ["3-2", "4-2"],
}
FAMILY_RARITY = {
    "DA_BoosterPack": 2, "DA_BoosterPackPlus": 2, "DA_BoosterPackPlusPlus": 2,
    "DA_CelestialBlessingI": 1, "DA_CelestialBlessingII": 2, "DA_CelestialBlessingIII": 3,
    "DA_Pilfer": 3,
}


def _family_reader(title: list[str]) -> tuple[OcrCardReader, list[int]]:
    reader, full_calls = _ocr_reader(title, ["Phước Lành Vũ Trụ III", "mô tả"])
    reader.offer_rounds, reader.rarity = FAMILY_ROUNDS, FAMILY_RARITY
    return reader, full_calls


def _screen(bgr: tuple[int, int, int]) -> np.ndarray:
    """Khung 1080p co ca ba icon the to cung mot mau sang."""
    image = BIG.copy()
    for slot in range(3):
        _paint_icon(image, slot, bgr)
    return image


def _paint_icon(image: np.ndarray, slot: int, bgr: tuple[int, int, int]) -> None:
    from src.vision import held_augments as ha
    from src.capture.regions import anchor_x

    h, w = image.shape[:2]
    cx = int(anchor_x(ha.CARD_ICON_X[slot], w, h, "center"))
    y0, y1 = int(ha.CARD_ICON_Y[0] * h), int(ha.CARD_ICON_Y[1] * h)
    q = (y1 - y0) // 4
    image[y0 + q:y1 - q, cx - q:cx + q] = bgr


PRISMATIC = (230, 120, 230)   # BGR tim-hong
GOLD = (40, 180, 230)


@needs_index
def test_offer_round_picks_the_plus_member_without_a_full_read() -> None:
    reader, full_calls = _family_reader(["Gói Tăng Cường"])
    card = reader.read_slot(BIG, 0, stage="4-2")
    assert card.api_names == ("DA_BoosterPackPlusPlus",)
    assert full_calls == []


@needs_index
def test_not_live_member_leaves_the_family() -> None:
    """Thuc Vat Hap Thu+ live=false (khong co trong 18.6): ban goc chao 2-1, ban + thieu luot chao -> chi con ban goc."""
    reader, full_calls = _ocr_reader(["Thực Vật Hấp Thụ"], ["mô tả"])
    reader.offer_rounds = {"DA_18_FloraFatalisAugment": ["2-1", "3-2"]}
    reader.not_live = frozenset({"DA_18_FloraFatalisAugmentPlus"})
    card = reader.read_slot(BIG, 0, stage="2-1")
    assert card.api_names == ("DA_18_FloraFatalisAugment",)
    assert full_calls == []


@needs_index
def test_icon_colour_picks_the_numeral_member() -> None:
    """Rec doc 'III' thanh 'II'; ca ba cung chao 3-2, bac kim cuong chot III."""
    reader, full_calls = _family_reader(["Phước Lành Vũ Trụ II"])
    card = reader.read_slot(_screen(PRISMATIC), 0, stage="3-2")
    assert card.api_names == ("DA_CelestialBlessingIII",)
    assert full_calls == []


@needs_index
def test_confirmed_peer_gives_the_rarity_when_icons_are_unreadable() -> None:
    reader, full_calls = _family_reader(["Phước Lành Vũ Trụ II"])
    card = reader.read_slot(BIG, 0, stage="3-2", peers=("DA_Pilfer",))
    assert card.api_names == ("DA_CelestialBlessingIII",)
    assert full_calls == []


@needs_index
def test_peer_and_icon_disagreeing_means_a_full_read() -> None:
    reader, full_calls = _family_reader(["Phước Lành Vũ Trụ II"])
    reader.read_slot(_screen(GOLD), 0, stage="3-2", peers=("DA_Pilfer",))
    assert len(full_calls) == 1


@needs_index
def test_stage_outside_the_family_rounds_means_a_full_read() -> None:
    """Stage doc sai (2-1) mau thuan voi luot chao cua ca ho -> khong doan."""
    reader, full_calls = _family_reader(["Phước Lành Vũ Trụ II"])
    card = reader.read_slot(_screen(PRISMATIC), 0, stage="2-1")
    assert card.api_names == ("DA_CelestialBlessingIII",)
    assert len(full_calls) == 1


@needs_index
def test_unknown_rarity_leaves_numeral_families_to_the_full_read() -> None:
    reader, full_calls = _family_reader(["Phước Lành Vũ Trụ II"])
    reader.read_slot(BIG, 0, stage="3-2")
    assert len(full_calls) == 1


def test_mixed_icon_colours_give_no_screen_rarity() -> None:
    from src.vision.card_rarity import screen_rarity

    image = BIG.copy()
    _paint_icon(image, 0, PRISMATIC)
    _paint_icon(image, 1, PRISMATIC)
    _paint_icon(image, 2, GOLD)
    assert screen_rarity(image) is None
    assert screen_rarity(_screen(GOLD)) == 2
    assert screen_rarity(_screen((200, 200, 200))) == 1


# --- OcrCardReader: bang toc/he doc theo dong -------------------------------


def _trait_reader(names: list[str], counts: list[str]) -> tuple[OcrCardReader, list[int]]:
    batches: list[int] = []

    def lines(imgs: list[np.ndarray]) -> list[str]:
        batches.append(len(imgs))
        return list(names if len(batches) == 1 else counts)[: len(imgs)]

    regions = ScreenRegions(screens={"hud": {"traits": Region.from_pixels(0, 258, 238, 792, 1920, 1080)}},
                            blockers={}, meta={})
    return OcrCardReader(regions, NameIndex.load(INDEX), lines_ocr=lines), batches


@needs_index
def test_trait_count_comes_from_its_own_row_not_the_breakpoints() -> None:
    """OCR cả khối từng đọc 'Tiên Hắc Ám 6' từ mốc '2 > 4 > 6' (chien_01 2-1)."""
    reader, batches = _trait_reader(["Tàn Phá", "Tiên Hắc Ám", "Thợ Săn", "Quái Rừng"] + [""] * 6,
                                    ["2", "2", "1", "1"])
    traits = reader.read_traits(BIG)
    assert traits == {"DA_18_Slayer": 2, "DA_18_Coven": 2, "DA_18_Hunter": 1, "DA_Riftbeast18": 1}
    assert batches == [10, 4]                  # hai lần gọi model: mọi tên, rồi số của dòng khớp


@needs_index
def test_unreadable_row_is_skipped_not_the_rest_of_the_panel() -> None:
    """Tooltip trang bị che một dòng giữa bảng: các dòng sau vẫn phải đọc được."""
    reader, _ = _trait_reader(["Gai Đen", "☑+20", "Đấu Sĩ"] + [""] * 7, ["2", "2"])
    assert reader.read_traits(BIG) == {"DA_18_Blackthorn": 2, "DA_18_Brawler": 2}


@needs_index
def test_trait_name_missing_accents_still_matches() -> None:
    reader, _ = _trait_reader(["Mt Trài"] + [""] * 9, ["1"])
    assert reader.read_traits(BIG) == {"DA_18_Solar": 1}


@needs_index
@pytest.mark.parametrize(("text", "page"), [("1+", 1), ("3+", 1), ("+9", 2), ("+ 9", 2),
                                            ("i", None), ("1", None), ("", None), ("à", None)])
def test_trait_pager_tells_page_one_from_page_two(text: str, page: int | None) -> None:
    """minh_12: trang 1 hiện '1+' (còn 1 dòng ở trang 2), trang 2 hiện '+9'; ô trống ra 'i'/'1'."""
    regions = ScreenRegions(screens={"hud": {"traits": Region.from_pixels(0, 258, 238, 792, 1920, 1080)}},
                            blockers={}, meta={})
    reader = OcrCardReader(regions, NameIndex.load(INDEX), lines_ocr=lambda imgs: [text] * len(imgs))
    assert reader.trait_page(BIG) == page
