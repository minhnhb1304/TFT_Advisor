"""So luong va thoi diem do moi loi tang (data/augment_item_grants.json, duyet tren hub /review/item-grants/).

Mot dong tang: kind comp|done|emblem|artifact|radiant, qty, delay (so tran nguoi choi sau khi chon loi; null = ngay),
how chosen|fixed|random, `level` (tuy chon, nhom "cap": nhan khi len cap do, delay suy tu bang len cap).

    luong = amount[kind] * qty * q[how][kind] * he so tre
    v     = min(1, tong luong / muc chuan theo bac loi)

He so tre (nguoi choi 2026-12-17, cach (c)): tran con lai luc nhan / luc chon (van dau toi het giai doan
`end_stage`) x manh dien hinh luc chon / luc nhan. Loi nhom "cap" o huong Reroll: he so co dinh theo cap
(`reroll_level`, quyet dinh 2026-12-16) nhung khong vuot he so Fast cung cap (2026-12-17).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

# Hang so mac dinh = meta.rules cua file da duyet; file la nguon that, day chi la ban khoi tao (--seed).
RULES: dict[str, Any] = {
    # nguoi choi 2026-12-16: Tao Tac ~ 3 manh, do Anh Sang ~ 4 manh
    "amount": {"comp": 1.0, "done": 2.0, "emblem": 2.0, "artifact": 3.0, "radiant": 4.0},
    # q theo how roi kind: chosen / fixed = 1; random thieu kem hon do duoc chon
    "q": {"chosen": {"comp": 1.0, "done": 1.0, "emblem": 1.0, "artifact": 1.0, "radiant": 1.0},
          "fixed": {"comp": 1.0, "done": 1.0, "emblem": 1.0, "artifact": 1.0, "radiant": 1.0},
          # Tao Tac / Anh Sang ngau nhien: nguoi choi 2026-12-16 = 0.85
          "random": {"comp": 0.9, "done": 0.8, "emblem": 0.8, "artifact": 0.85, "radiant": 0.85}},
    # Moi giai doan 5 tran nguoi choi (x-4 bang chuyen, x-7 quai). `owned` = tuning.item_fit.typical_owned (config/scoring_weights.yaml) (trung vi 9
    # video dev), giai doan sau 4 lay moc gan nhat.
    "delay": {"combat_rounds": [1, 2, 3, 5, 6], "first_stage": 2, "end_stage": 6, "owned": {"2": 3, "3": 6, "4": 12}},
    # Nhom "cap" o huong Reroll: he so theo cap nhan (uoc luong chuyen gia, 2026-12-16).
    "reroll_level": {"5": 0.8, "6": 0.6, "7": 0.5, "8": 0.4},
    "cap": {"1": 2.0, "2": 3.0, "3": 4.0},
    "group": {"dk": "điều kiện giao tranh", "cap": "theo cấp", "?": "chưa chắc"},
}


def schedule(rules: dict = RULES) -> list[tuple[int, int]]:
    """Cac tran nguoi choi (giai doan, vong) tu giai doan dau toi het `end_stage`."""
    d = rules["delay"]
    return [(s, r) for s in range(d["first_stage"], d["end_stage"] + 1) for r in d["combat_rounds"]]


def owned_at(stage: int, rules: dict = RULES) -> float:
    owned = {int(k): float(v) for k, v in rules["delay"]["owned"].items()}
    return owned[min(owned, key=lambda s: abs(s - stage))]


def pick_index(pick: str | tuple[int, int], rules: dict = RULES) -> int:
    """Vi tri tran cua vong chon loi; vong khong phai tran nguoi choi (x-4, x-7) lay tran ke tiep."""
    at = tuple(int(x) for x in pick.split("-")) if isinstance(pick, str) else tuple(pick)
    rounds = schedule(rules)
    return next((i for i, r in enumerate(rounds) if r >= at), len(rounds) - 1)


def discount(delay, pick: str | tuple[int, int], rules: dict = RULES) -> float:
    """He so tre `delay` tran khi chon loi o vong `pick`; null (ngay) = 1.0, nhan sau khi het van = 0."""
    if delay is None:
        return 1.0
    rounds = schedule(rules)
    i = pick_index(pick, rules)
    j = i + delay
    if j >= len(rounds):
        return 0.0
    left = (len(rounds) - j) / (len(rounds) - i)
    return left * owned_at(rounds[i][0], rules) / owned_at(rounds[j][0], rules)


def amount(g: dict, rules: dict = RULES) -> float:
    return rules["amount"][g["kind"]] * g["qty"] * rules["q"][g["how"]][g["kind"]]


def total(grants: list[dict], pick: str | tuple[int, int], rules: dict = RULES,
          level_delay: Callable[[int], int | None] | None = None, reroll: bool = False) -> float:
    """Tong luong do (quy ra manh) sau he so tre. Dong co `level`: Reroll dung he so theo cap; con lai suy delay
    tu `level_delay(level)` (None = khong toi cap do trong van -> 0), Reroll lay min(he so theo cap, he so Fast);
    khong co ham thi dung `delay` ghi trong file."""
    out = 0.0
    for g in grants:
        level = g.get("level")
        if level is not None and level_delay is not None:
            d = level_delay(int(level))
            factor = 0.0 if d is None else discount(d, pick, rules)
            if reroll:
                # Reroll len cap khong som hon Fast: he so co dinh theo cap, khong vuot he so Fast (2026-12-17).
                factor = min(factor, float(rules.get("reroll_level", {}).get(str(level), 0.0)))
        elif level is not None and reroll:
            factor = float(rules.get("reroll_level", {}).get(str(level), 0.0))
        else:
            factor = discount(g["delay"], pick, rules)
        out += amount(g, rules) * factor
    return out


def v_new(grants: list[dict], tier: int, pick: str | tuple[int, int], rules: dict = RULES, **kw: Any) -> float:
    return min(1.0, total(grants, pick, rules, **kw) / rules["cap"][str(tier)])


@dataclass
class ItemGrantTable:
    """Bang da duyet: api -> cac dong tang; `rules` lay tu meta cua file."""

    augments: dict[str, list[dict]] = field(default_factory=dict)
    rules: dict = field(default_factory=lambda: RULES)

    @classmethod
    def load(cls, path: Path) -> "ItemGrantTable":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        rules = (data.get("meta") or {}).get("rules") or RULES
        # Nhom "?" (chua chac / chua dem) khong ap: loi do giu cach cham cu (audit B7, nguoi choi 2026-12-17).
        return cls({api: list(row.get("grants") or []) for api, row in (data.get("augments") or {}).items()
                    if row.get("group") != "?"}, rules)

    def get(self, api: str) -> list[dict] | None:
        return self.augments.get(api)

    def has_level(self, api: str) -> bool:
        return any(g.get("level") is not None for g in self.augments.get(api) or ())
