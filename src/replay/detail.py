"""Tab "Chi tiet diem" cua replay (P3): goc + delta huong = tong - thuan Python, khong Qt.

Moi hang tach `ScoredAugment.total` cua Ranking DA DUNG de so sanh (cung Ranking voi
`ChoiceVM`) thanh cac phan lay thang tu `components` va trong so cua Ranking:

    goc   = sum w_c * score_c      (5 thanh phan co ban)
    huong = w_plan * (plan_fit - 0.5) + combo_delta
    loi   = w_core * bonus         (hoac phan giam do "chap loi", suy tu tong)
    khac  = phan du; ky vong ~0, neu lon la dau hieu cong thuc engine da doi

Rank chung (khong co huong) thi chi con `goc`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..decision import margin
from ..decision.scoring.core_fit import NAME as CORE_FIT
from .review import _plan_tag, _ranking
from .viewmodel import build_plans

PLAN_FIT = "plan_fit"
CASH_PLAN = "cash"
RESIDUAL_SHOWN = 0.005          # duoi nguong nay phan du khong dang hien


@dataclass(frozen=True)
class DetailRow:
    slot: int
    api_name: str
    name: str
    base: float
    plan: float                  # delta huong (plan_fit + combo)
    core: float                  # delta loi (core_fit)
    other: float                 # phan du
    total: float
    off_damage: bool = False     # loi bi chap: diem huong con ~15%

    @property
    def parts_sum(self) -> float:
        return self.base + self.plan + self.core + self.other


@dataclass(frozen=True)
class DetailVM:
    plan_key: str | None
    plan_tag: str                # "(F8)" hoac "(chung)"
    rows: tuple[DetailRow, ...]
    sentence: str = ""           # margin.explain cua Ranking nay
    borrowed: str = ""           # dong du phong huong khac, vd "R → ô 2"


def _row(slot: int, entry: Any, weights: dict[str, float], name: str, with_plan: bool) -> DetailRow:
    comps = entry.components
    base = sum(weights.get(k, 0.0) * c.score for k, c in comps.items() if k not in (PLAN_FIT, CORE_FIT))
    plan = core = 0.0
    off_damage = False
    fit = comps.get(PLAN_FIT) if with_plan else None
    if fit is not None:
        plan = weights.get(PLAN_FIT, 0.0) * (fit.score - 0.5) + float(fit.detail.get("combo_delta") or 0.0)
    cf = comps.get(CORE_FIT) if with_plan else None
    if cf is not None:
        off_damage = bool(cf.detail.get("off_damage"))
        if off_damage:
            core = entry.total - (base + plan)       # tong bi nhan he so chap loi
        else:
            core = weights.get(CORE_FIT, 0.0) * float(cf.detail.get("bonus") or 0.0)
    other = entry.total - (base + plan + core)
    return DetailRow(slot, entry.api_name, name, base, plan, core, other, entry.total, off_damage)


def borrowed_line(event: Any, plan_key: str | None) -> str:
    """Dong du phong Q4: huong khac (khong phai huong da dung) dang chi o nao. Rong = khong co."""
    parts: list[str] = []
    seen: set[tuple[str, int]] = set()
    for line in build_plans(event):
        if line.slot is None or line.secondary:
            continue
        for key, token in zip(line.plans, line.tokens):
            if key in (plan_key, CASH_PLAN) or not token or (key, line.slot) in seen:
                continue
            seen.add((key, line.slot))
            parts.append(f"{token} → ô {line.slot + 1}")
    if not parts:
        return ""
    return ("Hướng khác: " if plan_key else "Theo hướng: ") + " · ".join(parts)


def build_detail(event: Any, plan_key: str | None) -> DetailVM:
    """`AdviceReady` + huong dung de so sanh -> bang diem tung the."""
    bundle = getattr(event, "bundle", None)
    ranking, used = _ranking(bundle, plan_key)
    entries = {e.api_name: e for e in getattr(ranking, "entries", None) or []}
    weights = dict(getattr(ranking, "weights", None) or {})
    rows: list[DetailRow] = []
    for card in event.cards:
        entry = entries.get(card.api_names[0]) if card.api_names else None
        if entry is not None:
            rows.append(_row(card.slot, entry, weights, card.title or entry.name, used is not None))
    sentence = margin.explain(margin.compare(ranking), ranking) if ranking is not None else ""
    return DetailVM(used, _plan_tag(bundle, used), tuple(rows), sentence, borrowed_line(event, used))
