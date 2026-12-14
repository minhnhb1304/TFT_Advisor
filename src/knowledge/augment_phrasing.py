"""Truong CHI DE CHON CAU ly do (audit-reason-text, dot 1): payoff, luc tra, gia tri chinh, cau tang do.

Scorer KHONG duoc dung module nay de tinh diem - diem van theo `tempo` / `econ_type` / `item_grants`
cua data/augment_features.json. Module nay chi tra chu, giong vi_names.

Nguon:
  - data/augment_phrasing.json: `payoff` (stack / per_round / later / utility) + `when` cho loi
    `tempo=scaling`, `main` (gia tri chinh cua loi tien ich), `grant` (cau "Tặng ..." cu the),
    `gives` (thu loi tra deu khi econ_type khong noi duoc).
  - data/augment_gold_now.json (`why`): vang dung ngay duoc quy tu dau (vang / tuong / Kinh nghiem /
    luot lam moi) - de cau khong in "N vang" khi loi cho tuong.
Thieu file -> rong, khong bao loi: day la phan trinh bay.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[2] / "data"
PAYOFFS = ("stack", "per_round", "later", "utility")

# `why` cua gold_now -> nguon (chu client VN). "12 vàng tướng ngẫu nhiên" = tuong tri gia 12 vang, khong phai vang.
_GOLD = re.compile(r"\d+\s*vàng(?!\s*tướng)")
_UNITS = re.compile(r"-cost|★|tướng")
_XP = re.compile(r"\bXP\b")
_ROLL = re.compile(r"\broll\b")


@dataclass(frozen=True)
class Phrasing:
    payoff: str = ""       # "" = khong ghi (loi immediate, hoac chua duyet)
    when: str = ""
    main: str = ""
    grant: str = ""
    gives: str = ""        # thu loi tra deu (khi econ_type khong noi duoc, vd tuong)


def _load(name: str) -> dict[str, Any]:
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=1)
def _table() -> dict[str, Phrasing]:
    out = {}
    for api, row in (_load("augment_phrasing.json").get("augments") or {}).items():
        payoff = str(row.get("payoff") or "")
        if payoff and payoff not in PAYOFFS:
            raise ValueError(f"augment_phrasing: {api}: payoff lạ {payoff!r}")
        out[api] = Phrasing(payoff, str(row.get("when") or ""), str(row.get("main") or ""), str(row.get("grant") or ""),
                            str(row.get("gives") or ""))
    return out


def of(api: str) -> Phrasing:
    return _table().get(api, Phrasing())


@lru_cache(maxsize=1)
def _gold_why() -> dict[str, str]:
    return {api: str(row.get("why") or "") for api, row in (_load("augment_gold_now.json").get("augments") or {}).items()}


def gold_sources(api: str) -> list[str]:
    """Vang dung ngay cua loi quy tu dau, theo thu tu: vàng / tướng / Kinh nghiệm / lượt làm mới. Rong = khong ro."""
    why = _gold_why().get(api, "")
    found = [("vàng", _GOLD), ("tướng", _UNITS), ("Kinh nghiệm", _XP), ("lượt làm mới", _ROLL)]
    return [word for word, pat in found if pat.search(why)]


def join_words(words: list[str]) -> str:
    """["vàng", "tướng", "Kinh nghiệm"] -> "vàng, tướng và Kinh nghiệm"."""
    if len(words) <= 1:
        return "".join(words)
    return ", ".join(words[:-1]) + " và " + words[-1]
