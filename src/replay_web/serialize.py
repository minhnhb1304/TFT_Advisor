"""Su kien replay -> JSON cho giao dien web (docs/replay-web/service.md "JSON mot moc").

Khong tinh lai gi: moi so den tu cac VM san co cua replay PyQt (`viewmodel`, `review`,
`detail`). Thuoc tinh (`headline`, `delta_text`, `line`, `score_text`...) duoc ghi
ro ra JSON vi `asdict` bo qua property.

Quy uoc: `slot` luon 0-based nhu `SlotVM.slot` / `CardRead.slot` (hien ra la o + 1).
Khoa huong: "all" = Moi huong (None trong `PLAN_CHOICES`), con lai la khoa engine.
"""

from __future__ import annotations

from dataclasses import asdict, replace
from typing import Any, Callable, Sequence

from ..replay.bands import BANDS, Band
from ..replay.detail import build_detail, plan_sentence, plan_summary
from ..replay.review import ChoiceVM, GameReviewVM, _plan_tag, _ranking, build_choice, build_guess
from ..replay.viewmodel import (PANEL_NAMES, PLAN_CHOICES, ChipVM, PlanLineVM, SlotVM, StripVM, VerdictVM, apply_plan,
                                build_card_labels, build_plans, build_view, compact_chips, compact_verdict,
                                plan_marks, plan_strip, with_plan_reasons, with_plan_totals, without_strip_scarce)

ALL = "all"
BAND_BY_KEY = {b.key: b for b in BANDS}
HUD_NUMBERS = ("stage", "level", "xp", "gold", "hp", "streak")

RarityOf = Callable[[str], "int | None"]


def plan_key_json(key: str | None) -> str:
    return ALL if key is None else key


def band_json(band: Band | None) -> dict | None:
    return asdict(band) if band is not None else None


def strip_json(strip: StripVM) -> dict:
    """HUD: so chua doc lan nao -> null (giao dien hien `?` mau canh bao); so cu giu so, nam trong `stale`."""
    out = asdict(strip)
    for key in HUD_NUMBERS:
        value = out[key]
        if value == "?" or value == "?/?":
            out[key] = None
    out["line"] = strip.line
    out["hud_warnings"] = strip.hud_warnings
    return out


def verdict_json(verdict: VerdictVM) -> dict:
    out = asdict(verdict)
    out["band"] = band_json(verdict.band)
    out["close_slots"] = list(verdict.close_slots) if verdict.close_slots else None
    out["headline"] = verdict.headline
    out["delta_text"] = verdict.delta_text
    out["compact"] = compact_verdict(verdict)
    return out


def slot_json(slot: SlotVM) -> dict:
    out = asdict(slot)
    out["score_text"] = slot.score_text
    return out


def plan_line_json(line: PlanLineVM) -> dict:
    out = asdict(line)
    out["cost"] = line.cost
    return out


def chip_json(chip: ChipVM) -> dict:
    out = asdict(chip)
    out["plans"], out["tokens"] = list(chip.plans), list(chip.tokens)
    if chip.mark is not None:
        out["mark"] = {"slot": chip.mark.slot, "plans": list(chip.mark.plans), "tokens": list(chip.mark.tokens),
                       "agree": chip.mark.agree, "text": chip.mark.text}
    out["text"] = chip.text
    return out


def choice_json(choice: ChoiceVM | None) -> dict | None:
    if choice is None:
        return None
    out = asdict(choice)
    out["band"] = band_json(choice.band)
    return out


def choice_from_json(data: dict | None) -> ChoiceVM | None:
    """Nguoc lai `choice_json` (doc cache): band ve dung doi tuong dung chung de `GameReviewVM` so `is MATCH`."""
    if not data:
        return None
    band = BAND_BY_KEY.get((data.get("band") or {}).get("key", "")) if data.get("band") else None
    keep = ("stage", "plan_key", "suggested_slot", "picked_slot", "gap", "source", "line")
    return ChoiceVM(band=band, **{k: data.get(k) for k in keep})


def detail_json(event: Any, plan_key: str | None) -> dict:
    detail = build_detail(event, plan_key)
    out = asdict(detail)
    out["plan_key"] = plan_key_json(detail.plan_key)
    out["rows"] = list(out["rows"])
    for row, data in zip(detail.rows, out["rows"]):
        data["parts_sum"] = row.parts_sum
    return out


def judge(event: Any, pick: Any) -> ChoiceVM:
    """Nhu `ReplayWindow._judge`: lua chon cua man (nhan / dai icon) so voi goi y cua `event`."""
    return build_choice(event, pick.api_name if pick else None,
                        pick.plan_key if pick else None, pick.source if pick else "none")


def _plan_edge(event: Any, choice: ChoiceVM, brief: bool) -> str:
    """Nhu `ReplayWindow._plan_edge`: cau "hon nhu the nao" cua Ranking dang dung."""
    bundle = getattr(event, "bundle", None)
    ranking, used = _ranking(bundle, choice.plan_key)
    tag = _plan_tag(bundle, used).strip("()") if used else ""
    if ranking is None:
        return ""
    if brief:
        return plan_summary(ranking, used is not None, tag)
    return plan_sentence(ranking, used is not None, tag, PANEL_NAMES.get(used, "") if used else "")


def panel_view(event: Any, choice: ChoiceVM | None,
               rarity_of: RarityOf | None = None) -> tuple[StripVM, VerdictVM, list[SlotVM], str]:
    """Bang 3 cot + ket luan nhu panel PyQt (`ReplayWindow._present`): diem theo huong cua `choice`,
    o noi bat = o goi y cua `choice`. Tra them `summary` (tom tat gon cua hang goi y)."""
    strip, verdict, slots = build_view(event, rarity_of=rarity_of)
    strip = plan_strip(strip, choice.plan_key if choice else None)
    suggested = choice.suggested_slot if choice else None
    summary = ""
    if choice is not None:
        slots = with_plan_totals(slots, event, choice.plan_key)
        ranking, used = _ranking(getattr(event, "bundle", None), choice.plan_key)
        if used is not None:
            slots = without_strip_scarce(with_plan_reasons(slots, ranking), strip)
        if verdict.action == "CHỌN" and verdict.slot == suggested:
            top = sorted((s.score for s in slots if s.score is not None), reverse=True)
            if len(top) >= 2:
                verdict = replace(verdict, delta=top[0] - top[1], edge=_plan_edge(event, choice, False))
                summary = _plan_edge(event, choice, True)
    if suggested is not None:
        slots = [replace(s, recommended=s.slot == suggested) for s in slots]
    return strip, verdict, sorted(slots, key=lambda s: s.slot), summary


def plan_views(event: Any, rarity_of: RarityOf | None = None, phraser: Any = None) -> dict[str, dict]:
    """Overlay video theo tung nut chon huong (`ReplayWindow._overlay_data`): cot, ket luan, chip."""
    out: dict[str, dict] = {}
    cards = build_card_labels(event)
    shortages = getattr(getattr(getattr(event, "bundle", None), "plans", None), "shortages", None) or {}
    for key, _label, _tip in PLAN_CHOICES:
        strip, verdict, slots = build_view(event, rarity_of=rarity_of)
        slots, verdict = apply_plan(slots, verdict, event, key)
        strip = plan_strip(strip, key)
        marks = plan_marks(event) if key is None else []
        out[plan_key_json(key)] = {
            "slots": [slot_json(s) for s in sorted(slots, key=lambda s: s.slot)],
            "verdict": verdict_json(verdict),
            "chips": [chip_json(c) for c in compact_chips(slots, cards, marks)],
            # Canh bao thieu vang cua huong dang chon (plan-shortage.md); Moi huong khong xet.
            "shortage": shortages[key].to_dict() if key in shortages else None,
        }
        if phraser is not None:               # cau thay the Gemini (chi doc cache); tat -> JSON y het cu
            phraser.attach(out[plan_key_json(key)], event, strip, verdict, slots, key)
    return out


def event_json(event: Any, choice: ChoiceVM | None, rarity_of: RarityOf | None = None,
               read_t: dict[str, float] | None = None, phraser: Any = None) -> dict:
    """Mot moc (`AdviceReady`) -> JSON. `choice` = lua chon cua man so voi chinh moc nay.
    `read_t` = giay doc HUD thanh cong gan nhat cua tung truong (de web chi canh bao so that su cu)."""
    strip, verdict, slots, summary = panel_view(event, choice, rarity_of)
    hud = strip_json(strip)
    hud["read_t"] = {f: round(read_t[f], 2) for f in strip.stale if read_t and f in read_t}
    by_plan = plan_views(event, rarity_of, phraser)
    state = getattr(event, "state", None)
    out = {
        "t": round(float(event.t), 3),
        "stage": str(getattr(event, "stage", "")),
        "hud": hud,
        "verdict": verdict_json(verdict),
        "summary": summary,
        "slots": [slot_json(s) for s in slots],
        "plans": [plan_line_json(p) for p in build_plans(event)],
        "chips": by_plan[ALL]["chips"],
        "by_plan": by_plan,
        "choice": choice_json(choice),
        "detail": {plan_key_json(key): detail_json(event, key) for key, _l, _t in PLAN_CHOICES},
        "held": list(getattr(state, "augments", None) or []),
        "unread": [{"slot": c.slot, "raw": c.reason} for c in event.cards if not c.api_names],
        "state_note": str(getattr(event, "state_note", "") or ""),
        "latency_ms": {k: round(v, 1) for k, v in (getattr(event, "latency_ms", None) or {}).items()},
    }
    if phraser is not None:
        out["phrasing"] = phraser.flags
        ctx = (by_plan[ALL].get("strip_alt") or {}).get("gemini", {}).get("context")
        if ctx is not None:
            hud["ctx_alt"] = {"gemini": ctx}
    return out


def first_read(events: Sequence[Any]) -> int:
    """Moc dau tien doc du 3 the (moc 0 thuong con o "Chua doc duoc" vai tram ms); khong co thi moc 0."""
    return next((i for i, e in enumerate(events) if all(c.api_names for c in e.cards)), 0)


def guess_json(event: Any, real: ChoiceVM | None) -> list[dict | None]:
    """"Doan truoc" (W6): ket qua build_guess cho tung o 0..2 cua moc `event`, de web hien sau khi nguoi xem bam."""
    return [choice_json(build_guess(event, slot, real)) for slot in range(3)]


def summary_json(choices: Sequence[tuple[ChoiceVM | None, float]]) -> dict:
    """Tong ket van tu lua chon cuoi cua tung man (qua `GameReviewVM`, nhu tab Toan van)."""
    review = GameReviewVM()
    for choice, t in choices:
        if choice is not None:
            review.record(choice, t)
    judged = review.judged
    return {
        "text": review.summary,
        "judged": len(judged),
        "matched": sum(1 for c in judged if c.band is BAND_BY_KEY["match"]),
        "screens": len(review.choices),
        "mismatches": [{"stage": stage, "t": t, "band": band_json(c.band), "line": c.line}
                       for stage, t, c in review.mismatches],
    }
