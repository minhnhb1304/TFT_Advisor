"""Cach ly lua chon theme cua cua so replay: test khong doc / ghi `.cache/ui_prefs.ini` that cua nguoi dung."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def _isolated_theme_prefs(tmp_path, monkeypatch):
    from src.replay import theming

    monkeypatch.setattr(theming, "PREFS_PATH", tmp_path / "ui_prefs.ini")


@pytest.fixture(autouse=True)
def _heldout_unlocked(monkeypatch):
    """Mac dinh khong khoa held-out (test cu kiem lua chon that tren video held-out); test khoa tu bat lai."""
    from src.eval import heldout_lock

    monkeypatch.setattr(heldout_lock, "heldout_locked", lambda *a, **k: False)
