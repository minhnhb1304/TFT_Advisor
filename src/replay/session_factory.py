"""Dung `LiveSession` cho vo replay (PyQt va web) - thuan Python, khong Qt.

Tach khoi window.py de replay web (src/replay_web) dung cung mot cach dung
session ma khong phai nap PyQt. window.py import lai `build_session` tu day.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..capture.regions import ScreenRegions
from ..decision.advisor import Advisor
from ..knowledge.augment_features import FeatureTable
from ..knowledge.name_index import NameIndex
from ..live.card_reader import GeminiCardReader, HybridCardReader, OcrCardReader
from ..live.item_tracker import default_item_tracker
from ..live.session import LiveSession
from ..utils.settings import Settings
from ..vision.held_augments import HeldAugmentTracker, IconBank
from ..vision.hud_reader import HudReader
from ..vision.reroll_buttons import RerollButtonReader


def build_session(
    regions: ScreenRegions,
    settings: Settings,
    name_index: NameIndex,
    card_reader: str = "ocr",
    source_id: str = "",
) -> LiveSession:
    """Dung LiveSession y het cach vo live se dung - do la diem cua M1."""
    if card_reader in ("gemini", "hybrid"):
        from ..vision.augment_reader import AugmentReader

        # Truyen timeout/model/co tu settings.yaml de ap dung that (audit A3).
        reader: Any = GeminiCardReader(AugmentReader.load(
            regions,
            model=settings.gemini_model,
            timeout_s=settings.gemini_timeout_s,
            enable_gemini_vision=settings.enable_gemini_vision,
        ))
        if card_reader == "hybrid":
            reader = HybridCardReader(_ocr_reader(regions, settings, name_index), reader)
    else:
        reader = _ocr_reader(regions, settings, name_index)
    return LiveSession(
        card_reader=reader,
        hud_reader=HudReader.load(regions),
        reroll_reader=RerollButtonReader.load(regions),
        advisor=Advisor(settings=settings),
        regions=regions,
        source_id=source_id,
        held_tracker=_held_tracker(settings),
        item_tracker=default_item_tracker(settings.root),
    )


def _ocr_reader(regions: ScreenRegions, settings: Any, name_index: NameIndex) -> OcrCardReader:
    """Bo doc OCR, kem luot chao + bac de chot loi ho nhieu bac tu tieu de."""
    path = settings.path("augment_features")
    features = FeatureTable.load(path) if path.exists() else FeatureTable.empty()
    return OcrCardReader(
        regions, name_index,
        offer_rounds={a: f.offer_rounds for a, f in features.features.items()},
        rarity={a: f.tier for a, f in features.features.items()},
        not_live=features.not_live(),
    )


def _held_tracker(settings: Any) -> HeldAugmentTracker:
    """Bo doc loi da chon. Mau chinh cat tu the loi; icon CDragon chi la du phong,
    nen thieu `data/augment_icons` (chua chay fetch_augment_icons) van chay."""
    icons = Path(settings.root) / "data" / "augment_icons"
    path = settings.path("augment_features")
    features = FeatureTable.load(path) if path.exists() else FeatureTable.empty()
    return HeldAugmentTracker(
        IconBank(icons),
        {a: f.offer_rounds for a, f in features.features.items()},
        {a: f.tier for a, f in features.features.items()},
        not_live=features.not_live(),
    )
