"""Nhip len cap chuan - MOT nguon duy nhat (config/scoring_weights.yaml, tuning.tempo_fit.level_milestones).

Truoc day co 3 ban chep lech nhau (tempo_fit.level_pace, state_effect.NEUTRAL_LEVEL_PACE,
rules_engine.LEVEL_TARGETS). Gio ca diem (tempo_fit.pace_urgency), chu "dang cham N cap",
trang thai doi chieu (state_effect) va loi khuyen len cap (rules_engine) deu doc o day.

Moc la bo ba [giai doan, vong, cap]: tu vong do tro di cap chuan la `cap` (lay moc da qua lon nhat).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Sequence

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "scoring_weights.yaml"


@lru_cache(maxsize=1)
def shipped_milestones() -> tuple[tuple[int, int, int], ...]:
    """Moc trong config/scoring_weights.yaml (khong co -> loi ro rang, khong co ban du phong thu hai)."""
    data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    return parse(data["tuning"]["tempo_fit"]["level_milestones"])


def parse(raw: Sequence[Sequence[int]]) -> tuple[tuple[int, int, int], ...]:
    return tuple(sorted((int(s), int(r), int(lv)) for s, r, lv in raw))


def level_milestone(stage_number: int, round_number: int,
                    milestones: Sequence[tuple[int, int, int]] | None = None) -> int:
    """Cap chuan o vong nay: moc da qua lon nhat; truoc moc dau tien -> cap cua moc dau."""
    table = milestones if milestones is not None else shipped_milestones()
    level = table[0][2]
    for stage, rnd, target in table:
        if (stage_number, round_number) >= (stage, rnd):
            level = target
    return level


# Vong 2-1: cap 3 la co y giu vang / Reroll, khong phai cham (nguoi choi 2026-12-15). Moc 2-1 cap 4 van giu
# cho loi khuyen len cap (rules_engine); chi bo chuyen "cham cap" (diem + chu) o dung vong nay.
HOLD_ROUND = (2, 1)


def pace_gap(stage_number: int, round_number: int, level: int,
             milestones: Sequence[tuple[int, int, int]] | None = None) -> int:
    """So cap dang cham so voi cap chuan (0 neu khong cham, hoac dang o vong giu vang 2-1)."""
    if (stage_number, round_number) == HOLD_ROUND:
        return 0
    return max(0, level_milestone(stage_number, round_number, milestones) - level)
