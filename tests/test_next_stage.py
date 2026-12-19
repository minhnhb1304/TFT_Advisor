"""Vòng kế tiếp (src/game_state/models.next_stage): bộ sinh nháp dùng khi ô vòng trong màn bị che."""

from __future__ import annotations

import pytest

from src.game_state.models import next_stage


@pytest.mark.parametrize("stage,want", [("1-4", "2-1"), ("3-1", "3-2"), ("4-1", "4-2"), ("3-7", "4-1"), ("2-3", "2-4")])
def test_next_stage(stage: str, want: str):
    assert next_stage(stage) == want


@pytest.mark.parametrize("stage", [None, "", "x-x", "9-1", "4/2"])
def test_unreadable_stage_has_no_next(stage):
    assert next_stage(stage) is None


@pytest.mark.parametrize("inside,before,want", [
    ("3-2", "3-1", "3-2"),     # doc duoc trong man
    (None, "3-1", "3-2"),      # VOD: o vong bi che trong man
    ("3-7", "3-1", "3-2"),     # VOD: chu donate lam doc hong mot chu so
    (None, "1-4", "2-1"),      # man 1 doc o lech (STAGE_ONE_DX)
    ("4-2", None, "4-2"),      # khong doc duoc truoc man
    (None, None, ""),
])
def test_screen_stage(inside, before, want):
    from scripts.draft_playtest_labels import _screen_stage

    assert _screen_stage(inside, before) == want
