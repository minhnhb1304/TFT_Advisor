"""Trang thai tran co that su doi duoc loi khuyen khong? (moc M3)

Cau hoi nay phai TRA LOI DUOC BANG SO, khong phai bang niem tin. Buoi test
2026-09-16 cho thay mot he thong doc HUD rat cham chi ma `gold`, `level`,
`streak` khong he vao diem: doc dung hay sai thi xep hang van y nguyen.

Cach do: cham lai chinh ba the do voi mot trang thai TRUNG TINH - cung stage,
cung toc/he, nhung tien/cap/mau/chuoi dat ve muc "trung binh". Lech giua hai
lan cham chinh la phan dong gop cua trang thai.

Dung cho ca hai muc dich:
    - chi so `state_effect` trong bao cao (bao nhieu % man doi thu hang);
    - mot cau giai thich tren giao dien: "Vi 55 vang + thua 1: X +0,06".
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Sequence

from ..game_state.models import GameState
from .ideas import line, part
from .rules_engine import level_milestone

# Trang thai doi chieu. KHONG phai "trang thai dung" - chi la mot moc co dinh
# de do lech. Doi cac so nay thi moi so do cu deu phai do lai.
NEUTRAL_GOLD = 30
NEUTRAL_HP = 70
NEUTRAL_STREAK = 0
NEUTRAL_LEVEL_PACE = [3, 5, 6, 7, 8, 9]


def neutral_state(state: GameState) -> GameState:
    """Ban sao cua `state` voi tien/cap/mau/chuoi dat ve muc trung binh."""
    index = min(max(state.stage_number - 1, 0), len(NEUTRAL_LEVEL_PACE) - 1)
    return GameState(
        gold=NEUTRAL_GOLD,
        level=NEUTRAL_LEVEL_PACE[index],
        hp=NEUTRAL_HP,
        xp=0,
        xp_needed=None,
        stage=state.stage,
        streak=NEUTRAL_STREAK,
        board=list(state.board),
        bench=list(state.bench),
        item_components=list(state.item_components),
        completed_items=list(state.completed_items),
        active_traits=dict(state.active_traits),
        # Vang/cap/XP o day chi la moc doi chieu, khong phai so doc tu HUD: danh dau chua doc de plan_fit
        # khong tinh "thieu tien" tren tien gia (30 vang < moc fast9 = thieu gia, lech state_effect).
        unread=("gold", "level", "xp"),
    )


FIELDS = ("gold", "streak", "hp", "level")


def neutral_field(state: GameState, name: str) -> GameState:
    """Ban sao cua `state` chi dat MOT truong ve muc trung tinh (de tach phan dong gop cua tung truong)."""
    if name == "gold":
        return replace(state, gold=NEUTRAL_GOLD, unread=tuple(dict.fromkeys((*state.unread, "gold"))))
    if name == "streak":
        return replace(state, streak=NEUTRAL_STREAK)
    if name == "hp":
        return replace(state, hp=NEUTRAL_HP)
    index = min(max(state.stage_number - 1, 0), len(NEUTRAL_LEVEL_PACE) - 1)
    return replace(state, level=NEUTRAL_LEVEL_PACE[index], xp=0, xp_needed=None,
                   unread=tuple(dict.fromkeys((*state.unread, "level", "xp"))))


@dataclass
class StateEffect:
    """Phan dong gop cua trang thai tran vao mot xep hang."""

    deltas: dict[str, float] = field(default_factory=dict)      # apiName -> lech diem
    order_changed: bool = False
    top_changed: bool = False
    real_order: list[str] = field(default_factory=list)
    neutral_order: list[str] = field(default_factory=list)
    # truong -> apiName -> phan dong gop (diem that - diem khi CHI truong do ve trung tinh)
    by_field: dict[str, dict[str, float]] = field(default_factory=dict)

    @property
    def biggest(self) -> tuple[str, float] | None:
        if not self.deltas:
            return None
        api = max(self.deltas, key=lambda k: abs(self.deltas[k]))
        return api, self.deltas[api]


def measure(advisor: Any, choices: Sequence[Any], state: GameState) -> StateEffect:
    """Cham hai lan - trang thai that va trang thai trung tinh - roi so."""
    real = advisor.rank(choices, state)
    neutral = advisor.rank(choices, neutral_state(state))
    neutral_totals = {e.api_name: e.total for e in neutral.entries}

    deltas = {
        e.api_name: round(e.total - neutral_totals.get(e.api_name, e.total), 4)
        for e in real.entries
    }
    # Cau giai thich chi neu truong dong gop nhieu nhat (audit-reason-text #10), khong ke moi truong lech moc.
    by_field = {}
    for name in FIELDS:
        alone = {e.api_name: e.total for e in advisor.rank(choices, neutral_field(state, name)).entries}
        by_field[name] = {e.api_name: round(e.total - alone.get(e.api_name, e.total), 4) for e in real.entries}
    return StateEffect(
        by_field=by_field,
        deltas=deltas,
        order_changed=real.order != neutral.order,
        top_changed=bool(real.order) and bool(neutral.order) and real.order[0] != neutral.order[0],
        real_order=list(real.order),
        neutral_order=list(neutral.order),
    )


def explain(effect: StateEffect, state: GameState, ranking: Any, min_delta: float = 0.02) -> str:
    """Mot cau cho nguoi choi, hoac chuoi rong neu trang thai khong doi gi dang ke.

    Chi noi khi CO chuyen: lech nho hon `min_delta` va thu hang khong doi thi
    im lang - mot cau "trang thai khong anh huong" chi lam loang man hinh.
    """
    biggest = effect.biggest
    if biggest is None:
        return ""
    api, delta = biggest
    if abs(delta) < min_delta and not effect.order_changed:
        return ""

    from ..knowledge import vi_names      # import tre: chi can khi viet cau
    names = {e.api_name: e.name for e in getattr(ranking, "entries", [])}
    name = vi_names.augment(api, names.get(api, api))
    ctx = _context(state, effect, api, delta)
    context = line(*ctx, sep=", ")
    slots = {"context": str(context), **{k: v for p in context.parts for k, v in p.slots.items()}}
    # Khong in so diem (+0,06): noi bang thu hang neu doi, khong thi bang chu.
    if api in effect.real_order and api in effect.neutral_order:
        before = effect.neutral_order.index(api) + 1
        after = effect.real_order.index(api) + 1
        if before != after:
            way = "lên" if after < before else "xuống"
            return part(f"state_note_{'up' if after < before else 'down'}",
                        f"Vì {context}, {name} {way} từ hạng {before} {way} hạng {after}",
                        name=name, before=before, after=after, **slots)
    return part(f"state_note_{'higher' if delta >= 0 else 'lower'}",
                f"Vì {context}, {name} được đánh giá {'cao' if delta >= 0 else 'thấp'} hơn so với khi không xét "
                f"trạng thái trận", name=name, **slots)


def _notable(state: GameState) -> dict[str, str]:
    """Nhung truong that su lech khoi moc trung tinh -> chu cua truong do."""
    out: dict[str, str] = {}
    if state.gold >= NEUTRAL_GOLD + 15 or state.gold <= NEUTRAL_GOLD - 15:
        out["gold"] = part("state_gold", f"{state.gold} vàng", gold=state.gold)
    if state.streak <= -2:
        out["streak"] = part("state_lose_streak", f"thua {abs(state.streak)} trận", streak=abs(state.streak))
    elif state.streak >= 2:
        out["streak"] = part("state_win_streak", f"thắng {state.streak} trận", streak=state.streak)
    if state.hp <= NEUTRAL_HP - 20:
        out["hp"] = part("state_low_hp", f"còn {state.hp} Máu", hp=state.hp)
    index = min(max(state.stage_number - 1, 0), len(NEUTRAL_LEVEL_PACE) - 1)
    if NEUTRAL_LEVEL_PACE[index] - state.level > 0:
        # Chu so voi moc theo vong (rules_engine): 2-1 cap 3 khong phai "cham" (#1); diem van theo bang cu.
        said = level_milestone(state.stage_number, state.round_number) - state.level
        out["level"] = (part("state_slow_level", f"chậm {said} cấp", level_gap=said) if said > 0 else
                        part("state_level_now", f"đang cấp {state.level} ở vòng {state.stage}",
                             level=state.level, stage=state.stage))
    return out


def _context(state: GameState, effect: StateEffect | None = None, api: str = "", delta: float = 0.0) -> list[str]:
    """Truong dong gop nhieu nhat CUNG CHIEU voi `delta` cua `api` (trong cac truong lech moc).

    Khong co so lieu tung truong (StateEffect cu) -> ke moi truong lech moc nhu truoc.
    """
    notable = _notable(state)
    if effect is not None and effect.by_field and api:
        sign = 1.0 if delta >= 0 else -1.0
        scored = [(sign * effect.by_field.get(k, {}).get(api, 0.0), k) for k in notable]
        scored = [(v, k) for v, k in scored if v > 0]
        if scored:
            return [notable[max(scored)[1]]]
        return [part("state_current", "trạng thái hiện tại")]
    return list(notable.values()) or [part("state_current", "trạng thái hiện tại")]
