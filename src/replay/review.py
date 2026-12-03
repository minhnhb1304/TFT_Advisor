"""So sanh "Ban chon" voi goi y cua engine va tich luy ca van (P2/R2-R3) - thuan Python, khong Qt.

So sanh cung mot `Ranking`: gap = diem the goi y - diem the da chon. Ranking la
cua huong trong nhan (`plan.route`) neu co (Q6), khong thi la xep hang chung;
dong chu luon noi huong nao da dung.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any

from .bands import MATCH, Band, band_of


@dataclass(frozen=True)
class ChoiceVM:
    stage: str
    plan_key: str | None         # huong DA DUNG de so sanh, None = xep hang chung
    suggested_slot: int | None   # 0-based nhu `CardRead.slot`; hien ra la o + 1
    picked_slot: int | None
    gap: float | None            # diem goi y - diem da chon, cung Ranking; >= 0
    band: Band | None
    source: str                  # "label" | "icons" | "none"
    line: str


def _num(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def _ranking(bundle: Any, plan_key: str | None) -> tuple[Any, str | None]:
    plans = getattr(bundle, "plans", None)
    ranking = (getattr(plans, "rankings", None) or {}).get(plan_key) if plan_key else None
    if ranking is not None:
        return ranking, plan_key
    return getattr(bundle, "ranking", None), None


def _plan_tag(bundle: Any, plan_key: str | None) -> str:
    if plan_key is None:
        return "(chung)"
    for line in getattr(getattr(bundle, "plans", None), "lines", None) or []:
        for plan in line.plans:
            if plan.key == plan_key and plan.token:
                return f"({plan.token})"
    return f"({plan_key})"


def build_choice(event: Any, picked_api: str | None, plan_key: str | None = None,
                 source: str = "label") -> ChoiceVM:
    """`AdviceReady` (offer cuoi cua man) + loi da chon -> `ChoiceVM`."""
    bundle = getattr(event, "bundle", None)
    ranking, used = _ranking(bundle, plan_key)
    totals = {e.api_name: e.total for e in getattr(ranking, "entries", None) or []}
    tag = _plan_tag(bundle, used)
    stage = str(getattr(event, "stage", ""))

    scored = [(c.slot, totals[c.api_names[0]]) for c in event.cards
              if c.api_names and c.api_names[0] in totals]
    suggested_slot, best = max(scored, key=lambda x: (x[1], -x[0])) if scored else (None, None)
    hint = f"gợi ý ô {suggested_slot + 1} {tag}" if suggested_slot is not None else "chưa có gợi ý"

    def vm(**kw: Any) -> ChoiceVM:
        base = dict(stage=stage, plan_key=used, suggested_slot=suggested_slot, picked_slot=None,
                    gap=None, band=None, source=source)
        return ChoiceVM(**{**base, **kw})

    if not picked_api:
        return vm(source="none", line=hint[0].upper() + hint[1:] + " · chưa rõ bạn chọn ô nào")
    picked = next((c for c in event.cards if picked_api in c.api_names), None)
    if picked is None:
        return vm(line=f"Lõi bạn chọn không nằm trong 3 ô cuối (đã đổi lõi) · {hint}")
    if suggested_slot is None or picked_api not in totals:
        return vm(picked_slot=picked.slot, line=f"Bạn chọn ô {picked.slot + 1} · {hint} · chưa có điểm để so")

    same = picked.slot == suggested_slot
    gap = max(0.0, best - totals[picked_api])
    band = band_of(gap, same_card=same)
    if same:
        line = f"{MATCH.mark} {MATCH.label} gợi ý {tag}"
    else:
        shown = f"−{_num(gap)}" if round(gap, 2) > 0 else _num(0.0)
        line = f"Bạn chọn ô {picked.slot + 1} · gợi ý ô {suggested_slot + 1} · {shown} · {band.label} {tag}"
    return vm(picked_slot=picked.slot, gap=gap, band=band, line=line)


def build_guess(event: Any, guessed_slot: int, real: ChoiceVM | None) -> ChoiceVM:
    """P4 "doan truoc": o `guessed_slot` cua nguoi xem so voi goi y, CUNG Ranking voi bong bong
    (`real.plan_key`), kem lua chon that cua nguoi choi (`real.picked_slot`)."""
    plan_key = real.plan_key if real is not None else None
    card = next((c for c in event.cards if c.slot == guessed_slot and c.api_names), None)
    base = build_choice(event, card.api_names[0] if card else None, plan_key, "guess")
    head = f"Bạn đoán ô {guessed_slot + 1}"
    if card is None:
        line = f"{head} · ô này chưa đọc được"
        base = replace(base, picked_slot=None, band=None, gap=None)
    elif base.band is None:
        line = f"{head} · {base.line}"
    elif base.line.startswith("Bạn chọn"):
        line = f"{head} · {base.line.split(' · ', 1)[1]}"
    else:
        line = f"{head} · {base.line}"
    if real is not None and real.picked_slot is not None:
        line += f" · Người chơi chọn ô {real.picked_slot + 1}"
    else:
        line += " · chưa rõ người chơi chọn ô nào"
    return replace(base, source="guess", line=line)


@dataclass
class GameReviewVM:
    """Ket qua tung man khi phat qua; man vao lai thi thay ket qua cu."""

    choices: dict[str, ChoiceVM] = field(default_factory=dict)
    times: dict[str, float] = field(default_factory=dict)   # giay trong video de nhay toi man

    def record(self, choice: ChoiceVM, t: float) -> None:
        self.choices[choice.stage] = choice
        self.times[choice.stage] = t

    def reset(self) -> None:
        self.choices.clear()
        self.times.clear()

    @property
    def judged(self) -> list[ChoiceVM]:
        return [c for c in self.choices.values() if c.band is not None]

    @property
    def mismatches(self) -> list[tuple[str, float, ChoiceVM]]:
        """(man, giay de seek, ket qua) cua cac man lech, theo thoi gian."""
        out = [(c.stage, self.times[c.stage], c) for c in self.judged if c.band is not MATCH]
        return sorted(out, key=lambda x: x[1])

    @property
    def summary(self) -> str:
        judged = self.judged
        if not judged:
            return "Chưa có màn nào so được"
        text = f"Khớp {sum(1 for c in judged if c.band is MATCH)}/{len(judged)}"
        skipped = len(self.choices) - len(judged)
        return f"{text} · {skipped} màn chưa so được" if skipped else text
