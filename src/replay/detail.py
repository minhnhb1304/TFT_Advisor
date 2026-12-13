"""Tab "Chi tiet diem" cua replay (P3): goc + delta huong = tong - thuan Python, khong Qt.

Moi hang tach `ScoredAugment.total` cua Ranking DA DUNG de so sanh (cung Ranking voi
`ChoiceVM`) thanh cac phan lay thang tu `components` va trong so cua Ranking:

    goc   = sum w_c * score_c      (5 thanh phan co ban)
    huong = w_plan * (plan_fit - 0.5) + combo_delta + shortage_delta (thieu tien)
    loi   = w_core * bonus         (hoac phan giam do "chap loi", suy tu tong)
    lech  = phan giam do phat lech huong cua loi (off_plan_penalty), nhan ca tong
    khac  = phan du; ky vong ~0, neu lon la dau hieu cong thuc engine da doi

Rank chung (khong co huong) thi chi con `goc`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..decision import margin
from ..decision.scoring.core_fit import NAME as CORE_FIT
from ..decision.scoring.plan_label import OFF_PLAN
from .bands import thresholds
from .review import _plan_tag, _ranking
from .viewmodel import build_plans

PLAN_FIT = "plan_fit"
RESIDUAL_SHOWN = 0.005          # duoi nguong nay phan du khong dang hien


@dataclass(frozen=True)
class DetailRow:
    slot: int
    api_name: str
    name: str
    base: float
    plan: float                  # delta huong (plan_fit + combo + thieu tien)
    core: float                  # delta loi (core_fit)
    other: float                 # phan du
    total: float
    off_damage: bool = False     # loi bi chap: diem huong con ~15%
    off_plan: float = 0.0        # phan giam do phat lech huong cua loi (off_plan_penalty), <= 0

    @property
    def parts_sum(self) -> float:
        return self.base + self.plan + self.core + self.other + self.off_plan


@dataclass(frozen=True)
class DetailVM:
    plan_key: str | None
    plan_tag: str                # "(Fast 8)" hoac "(chung)"
    rows: tuple[DetailRow, ...]
    sentence: str = ""           # margin.explain cua Ranking nay
    borrowed: str = ""           # dong du phong huong khac, vd "R → ô 2"


def _row(slot: int, entry: Any, weights: dict[str, float], name: str, with_plan: bool) -> DetailRow:
    comps = entry.components
    base = sum(weights.get(k, 0.0) * c.score for k, c in comps.items() if k not in (PLAN_FIT, CORE_FIT, OFF_PLAN))
    plan = core = off_plan = 0.0
    off_damage = False
    pre_total = entry.total                          # tong truoc phat lech huong
    op = comps.get(OFF_PLAN) if with_plan else None
    if op is not None and op.score:
        pre_total = entry.total / op.score
        off_plan = entry.total - pre_total
    fit = comps.get(PLAN_FIT) if with_plan else None
    if fit is not None:
        plan = (weights.get(PLAN_FIT, 0.0) * (fit.score - 0.5) + float(fit.detail.get("combo_delta") or 0.0)
                + float(fit.detail.get("shortage_delta") or 0.0))
    cf = comps.get(CORE_FIT) if with_plan else None
    if cf is not None:
        off_damage = bool(cf.detail.get("off_damage"))
        if off_damage:
            core = pre_total - (base + plan)         # tong bi nhan he so chap loi
        else:
            core = weights.get(CORE_FIT, 0.0) * float(cf.detail.get("bonus") or 0.0)
    other = pre_total - (base + plan + core)
    return DetailRow(slot, entry.api_name, name, base, plan, core, other, entry.total, off_damage, off_plan)


def _fmt(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def _part_keys(ranking: Any, with_plan: bool) -> dict[str, float]:
    """Chenh lech #1 - #2 theo KHOA (thanh phan / plan / core / off_damage / off_plan / other)."""
    entries = list(getattr(ranking, "entries", None) or [])
    if len(entries) < 2:
        return {}
    weights = dict(getattr(ranking, "weights", None) or {})
    first, second = entries[0], entries[1]
    r1 = _row(0, first, weights, "", with_plan)
    r2 = _row(0, second, weights, "", with_plan)
    parts: dict[str, float] = {}
    for key in {*first.components, *second.components} - {PLAN_FIT, CORE_FIT, OFF_PLAN}:
        c1, c2 = first.components.get(key), second.components.get(key)
        parts[key] = weights.get(key, 0.0) * ((c1.score if c1 else 0.0) - (c2.score if c2 else 0.0))
    parts["plan"] = r1.plan - r2.plan
    parts["off_damage" if r1.off_damage or r2.off_damage else "core"] = r1.core - r2.core
    if r1.off_plan or r2.off_plan:
        parts["off_plan"] = r1.off_plan - r2.off_plan
    parts["other"] = r1.other - r2.other
    return parts


def plan_parts(ranking: Any, with_plan: bool, plan_token: str = "") -> dict[str, float]:
    """Chenh lech #1 - #2 tach theo phan (cung cach tach voi `_row`), cong lai = chenh tong. Rong neu < 2 the."""
    names = {"plan": f"hợp hướng {plan_token}".strip(), "core": "lõi", "off_damage": "lõi lệch sát thương",
             "off_plan": "lệch hướng lõi", "other": "khác"}
    return {names.get(k, margin.LABELS.get(k, k)): v for k, v in _part_keys(ranking, with_plan).items()}


def plan_sentence(ranking: Any, with_plan: bool, plan_token: str = "", plan_label: str = "") -> str:
    """Cau "vi sao" cua Ranking dang dung (goc + huong + loi): bang chu theo dai, khong so diem.

    Sat nut (< close cua config/ui_bands.yaml) -> "Gan ngang <the kia> — chon theo doi hinh cua ban".
    """
    parts = _part_keys(ranking, with_plan)
    if not parts:
        return ""
    entries = ranking.entries
    t = thresholds()
    return margin.compare_sentence(ranking, entries[0].total - entries[1].total, parts,
                                   plan_label=plan_label or plan_token, close=t.close, far=t.far)


def plan_summary(ranking: Any, with_plan: bool, plan_token: str = "", limit: int = 4) -> str:
    """Tom tat gon cho hang goi y: "+0,01: nhờ trang bị +0,08 · kém nhịp độ 0,05" (chenh lech truoc, phan lon nhat truoc)."""
    parts = plan_parts(ranking, with_plan, plan_token)
    if not parts:
        return ""
    gap = sum(parts.values())
    gains = sorted(((k, v) for k, v in parts.items() if v >= margin.MIN_PART), key=lambda kv: -kv[1])
    losses = sorted(((k, v) for k, v in parts.items() if v <= -margin.MIN_PART), key=lambda kv: kv[1])
    shown = (gains + losses)[:limit]
    rest = gap - sum(v for _, v in shown)
    if abs(rest) >= margin.MIN_PART and len(shown) == limit:
        shown = shown[:limit - 1]                # nhuong cho "phan khac" de cac so cong ra dung chenh
        rest = gap - sum(v for _, v in shown)
    items = [f"nhờ {k} +{_fmt(v)}" if v > 0 else f"kém {k} {_fmt(abs(v))}" for k, v in shown]
    if abs(rest) >= margin.MIN_PART:
        items.append(f"phần khác {'+' if rest > 0 else '−'}{_fmt(abs(rest))}")
    head = f"{'+' if gap >= 0 else '−'}{_fmt(abs(gap))}"
    return f"{head}: " + " · ".join(items) if items else head


def borrowed_line(event: Any, plan_key: str | None) -> str:
    """Dong du phong Q4: huong khac (khong phai huong da dung) dang chi o nao. Rong = khong co."""
    parts: list[str] = []
    seen: set[tuple[str, int]] = set()
    for line in build_plans(event):
        if line.slot is None:
            continue
        for key, token in zip(line.plans, line.tokens):
            if key == plan_key or not token or (key, line.slot) in seen:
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
    tag = _plan_tag(bundle, used)
    sentence = plan_sentence(ranking, used is not None, tag.strip("()") if used else "") if ranking is not None else ""
    return DetailVM(used, tag, tuple(rows), sentence, borrowed_line(event, used))
