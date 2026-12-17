"""B11/B11b: thieu file cau hinh/bang du lieu khong duoc im lang."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from src.decision import advisor as advisor_mod
from src.decision.scoring import board_fit


def test_augment_advisor_cli_requires_weights(tmp_path):
    from src.decision import augment_advisor

    with pytest.raises(FileNotFoundError, match="thiếu"):
        augment_advisor.main(["--weights", str(tmp_path / "none.yaml")])


def test_missing_table_warns_once(tmp_path, caplog):
    advisor_mod._warned_tables.discard("t_key")
    with caplog.at_level(logging.WARNING):
        advisor_mod._warn_missing_table("t_key", tmp_path / "nope.json")
        advisor_mod._warn_missing_table("t_key", tmp_path / "nope.json")
        advisor_mod._warn_missing_table("ok_key", Path(__file__))
    assert len([r for r in caplog.records if "t_key" in r.message]) == 1


def test_trait_breakpoints_missing_file_warns(tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(board_fit, "TRAIT_BREAKPOINTS_FILE", tmp_path / "none.json")
    board_fit.trait_breakpoints.cache_clear()
    try:
        with caplog.at_level(logging.WARNING):
            assert board_fit.trait_breakpoints() == {}
        assert any("mặc định" in r.message for r in caplog.records)
    finally:
        board_fit.trait_breakpoints.cache_clear()
