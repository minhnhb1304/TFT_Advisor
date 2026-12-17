"""Nhip len cap chuan - MOT nguon duy nhat (config/scoring_weights.yaml, tuning.tempo_fit.level_ups).

Truoc day co 3 ban chep lech nhau (tempo_fit.level_pace, state_effect.NEUTRAL_LEVEL_PACE,
rules_engine.LEVEL_TARGETS), roi mot bang "cap chuan" tron hai nghia (2-1 = cap SAU khi len,
3-2/4-2/5-1 = cap DAU vong). Gio chi con MOT bang theo huong: VONG NGUOI CHOI LEN CAP.
Cap dau vong (cai man chon loi thay) la suy ra tu bang do (round_start_level).

Moc la bo ba [giai doan, vong, cap]: nguoi choi len `cap` TRONG vong do.
Diem pace_urgency, chu "dang cham N cap", trang thai doi chieu (state_effect) va loi khuyen len cap
(rules_engine) deu doc o day. Chi huong "fast" duoc noi vao cham diem; reroll1/2/3 de tai lieu + do.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

import yaml

CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "scoring_weights.yaml"

START_LEVEL = 3          # moi nguoi choi vao 2-1 o cap 3 (9/9 video do duoc)
START_ROUND = (2, 1)
DEFAULT_PROFILE = "fast"

LevelUps = tuple[tuple[int, int, int], ...]


@dataclass(frozen=True)
class LevelUp:
    level: int            # cap nguoi choi len toi TRONG vong nay
    gold: str = ""        # vang nen giu sau khi len ("" = khong ghi)


@dataclass(frozen=True)
class Deadline:
    round: tuple[int, int]
    level: int
    gold: int


def _tempo_fit() -> dict[str, Any]:
    data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    return data["tuning"]["tempo_fit"]       # thieu -> loi ro rang, khong co ban du phong thu hai


def parse(raw: Sequence[Sequence[int]]) -> LevelUps:
    return tuple(sorted((int(s), int(r), int(lv)) for s, r, lv in raw))


@lru_cache(maxsize=1)
def shipped_level_ups() -> dict[str, LevelUps]:
    """Bang len cap tung huong trong config (fast / reroll1 / reroll2 / reroll3)."""
    return {name: parse(rows) for name, rows in _tempo_fit()["level_ups"].items()}


@lru_cache(maxsize=1)
def shipped_gold() -> dict[str, dict[str, str]]:
    return {p: {str(k): str(v) for k, v in rows.items()}
            for p, rows in (_tempo_fit().get("level_up_gold") or {}).items()}


@lru_cache(maxsize=1)
def shipped_deadline() -> dict[str, Deadline]:
    out = {}
    for profile, row in (_tempo_fit().get("level_up_deadline") or {}).items():
        out[profile] = Deadline((int(row["round"][0]), int(row["round"][1])), int(row["level"]), int(row["gold"]))
    return out


def _table(profile: str, table: Sequence[Sequence[int]] | None) -> LevelUps:
    return parse(table) if table is not None else shipped_level_ups()[profile]


def round_start_level(stage_number: int, round_number: int, profile: str = DEFAULT_PROFILE,
                      table: Sequence[Sequence[int]] | None = None) -> int:
    """Cap luc BAT DAU vong (man chon loi): cap cua lan len cap lon nhat da xay ra TRUOC vong nay.

    Tu 2-1 tro ve truoc: cap 3. Lan len cap TRONG vong chua tinh (nguoi choi chua kip len khi thay man).
    """
    now = (stage_number, round_number)
    if now <= START_ROUND:
        return START_LEVEL
    done = [lv for s, r, lv in _table(profile, table) if (s, r) < now]
    return max(done, default=START_LEVEL)


def pace_gap(stage_number: int, round_number: int, level: int, profile: str = DEFAULT_PROFILE,
             table: Sequence[Sequence[int]] | None = None) -> int:
    """So cap dang cham so voi cap dau vong chuan (0 neu khong cham)."""
    return max(0, round_start_level(stage_number, round_number, profile, table) - level)


def level_up_at(stage_number: int, round_number: int, profile: str = DEFAULT_PROFILE,
                table: Sequence[Sequence[int]] | None = None) -> LevelUp | None:
    """Cap nen len toi TRONG vong nay (None neu vong nay khong co moc), kem vang nen giu sau khi len."""
    for s, r, lv in _table(profile, table):
        if (s, r) == (stage_number, round_number):
            return LevelUp(lv, shipped_gold().get(profile, {}).get(f"{s}-{r}", ""))
    return None


def reach_round(level: int, profile: str = DEFAULT_PROFILE,
                table: Sequence[Sequence[int]] | None = None) -> tuple[int, int] | None:
    """Vong chuan ma nguoi choi len toi `level` (None neu bang khong co moc do)."""
    for s, r, lv in _table(profile, table):
        if lv == level:
            return (s, r)
    return None


def deadline(profile: str = DEFAULT_PROFILE) -> Deadline | None:
    """Han muon nhat (nguoi choi): den vong nay phai du cap va du vang. None neu huong khong co han."""
    return shipped_deadline().get(profile)


def deadline_pending(stage_number: int, round_number: int, level: int,
                     profile: str = DEFAULT_PROFILE) -> Deadline | None:
    """Han con hieu luc: da qua moc len cap that su toi cap han (3-5 -> cap 7) ma van thieu, chua qua vong han."""
    dl = deadline(profile)
    reached = reach_round(dl.level, profile) if dl else None
    now = (stage_number, round_number)
    if dl and reached and reached < now <= dl.round and level < dl.level:
        return dl
    return None
