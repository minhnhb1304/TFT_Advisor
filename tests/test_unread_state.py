"""Truong HUD chua doc duoc (`GameState.unread`) khong duoc bien thanh so that: khong tao 'thieu tien' / 'mau thap' gia."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.decision.scoring import PlanFitScorer, PlanSettings, ScoringConfig
from src.decision.state_effect import neutral_state
from src.game_state.models import GameState
from src.knowledge.augment_features import AugmentFeature

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import advise_from_frame as aff  # noqa: E402

SETTINGS = PlanSettings.from_config(ScoringConfig.load(ROOT / "config" / "scoring_weights.yaml"))
FAST9 = next(p for p in SETTINGS.plans if p.key == "fast9")
NOW = AugmentFeature(api_name="NOW", name="Now", category="econ", categories=["econ"],
                     econ_value=3, econ_type=["gold"], tempo="immediate")


def fit(state: GameState):
    return PlanFitScorer(SETTINGS)("NOW", NOW, state, FAST9, gold_now=32)


def test_neutral_state_marks_invented_gold_unread_so_no_fake_shortage():
    real = GameState(stage="3-2", gold=60, level=6, hp=60)
    neutral = neutral_state(real)
    assert neutral.gold == 30 and {"gold", "level", "xp"} <= set(neutral.unread)
    # gold=30 that thi fast9 3-2 (can 50) thieu 20; o trang thai trung tinh thi khong ket luan thieu.
    assert fit(GameState(stage="3-2", gold=30, level=6, hp=60)).detail["shortage_bonus"] > 0
    assert fit(neutral).detail["shortage"] == 0 and fit(neutral).detail["shortage_bonus"] == 0


def test_hp_unread_uses_neutral_low_and_no_push_warning():
    base = dict(stage="4-2", level=8, xp=0, xp_needed=68, gold=30)
    assert FAST9.push_hint and 100 > FAST9.push_hp
    read = fit(GameState(hp=100, **base)).detail
    unread = fit(GameState(hp=100, unread=("hp",), **base)).detail
    hurt = fit(GameState(hp=20, **base)).detail
    k = FAST9.shortage
    expected = k.k_now * 1.0 * ((1 - k.low_hp_boost) + k.low_hp_boost * 0.5) + k.k_acc * 0.0
    assert unread["shortage_bonus"] == pytest.approx(expected)
    assert read["shortage_bonus"] < unread["shortage_bonus"] < hurt["shortage_bonus"]
    # mau that thap -> canh bao day; mau CHUA DOC (mac dinh 100 hoac thap) -> khong canh bao.
    assert hurt["warning"]
    assert not fit(GameState(hp=20, unread=("hp",), **base)).detail["warning"]


def run_advise_from_frame(monkeypatch, tmp_path, reading_unread, argv):
    import cv2

    img = tmp_path / "f.png"
    cv2.imwrite(str(img), np.zeros((8, 8, 3), np.uint8))
    reading = SimpleNamespace(
        state=GameState(gold=0, level=1, hp=100, stage="3-2", unread=reading_unread),
        choices=["A", "B", "C"], rerolls=None, degraded=[], latency_ms={})
    reroll = SimpleNamespace(screen_present=True, settled=True, reads=[], to_reroll_state=lambda: None)
    reader = SimpleNamespace(read=lambda *a, **k: reading, reroll_reader=SimpleNamespace(read=lambda *a, **k: reroll))
    monkeypatch.setattr(aff.FrameReader, "load", classmethod(lambda cls, **kw: reader))
    seen = {}

    class Stop(Exception):
        pass

    class FakeAdvisor:
        def advise(self, state, *a, **k):
            seen["state"] = state
            raise Stop

    monkeypatch.setattr(aff, "Advisor", FakeAdvisor)
    with pytest.raises(Stop):
        aff.main(["--frame", str(img), *argv])
    return seen["state"]


def test_advise_from_frame_passes_never_seen_fields_as_unread(monkeypatch, tmp_path):
    state = run_advise_from_frame(monkeypatch, tmp_path, ("gold", "level", "hp"), [])
    assert set(state.unread) == {"gold", "level", "hp"}
    # khong co tien that -> khong thieu tien gia
    assert fit(state).detail["shortage"] == 0


def test_advise_from_frame_flags_make_a_field_read(monkeypatch, tmp_path):
    state = run_advise_from_frame(monkeypatch, tmp_path, ("gold", "level", "hp"), ["--gold", "20", "--hp", "40"])
    assert set(state.unread) == {"level"} and (state.gold, state.hp) == (20, 40)
