"""Dau huong tren the + thanh chon huong (docs/directional-augment/plan-selector.md). Thuan, khong Qt."""

from __future__ import annotations

from dataclasses import replace

from types import SimpleNamespace as NS

from src.replay.viewmodel import ALL_PLANS, MARK, apply_plan, build_view, plan_marks

APIS = ("A", "B", "C")
TOKENS = {"fast9": "F9", "fast8": "F8", "reroll": "R"}


def ranking(totals: dict[str, float]):
    entries = [NS(api_name=a, name=a, total=t, components={}, reasons=[], choice_index=APIS.index(a))
               for a, t in sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))]
    return NS(entries=entries, top=entries[0] if entries else None)


def event(base: dict[str, float], per_plan: dict[str, dict[str, float]], reroll=None, by_plan=None):
    rankings = {k: ranking(v) for k, v in per_plan.items()}
    lines: dict[str, NS] = {}
    for key, r in rankings.items():
        top = r.top.api_name
        line = lines.setdefault(top, NS(label=key, plans=[], entry=r.top, plan_fit=NS(detail={}), warnings=[]))
        line.plans.append(NS(key=key, token=TOKENS[key]))
    bundle = NS(ranking=ranking(base), plans=NS(rankings=rankings, lines=list(lines.values())), reroll=reroll,
                 reroll_by_plan=by_plan or {})
    cards = tuple(NS(slot=i, title=a, api_names=(a,), confidence=1.0, reason="") for i, a in enumerate(APIS))
    return NS(bundle=bundle, cards=cards, state=None, rerolls=None, never_seen=(), stale_fields=(), state_note="")


AGREE = event({"A": 0.6, "B": 0.4, "C": 0.3},
              {"fast9": {"A": 0.7, "B": 0.4, "C": 0.3}, "fast8": {"A": 0.6, "B": 0.5, "C": 0.3},
               "reroll": {"A": 0.5, "B": 0.4, "C": 0.3}})
SPLIT = event({"A": 0.6, "B": 0.55, "C": 0.3},
              {"fast9": {"A": 0.7, "B": 0.4, "C": 0.3}, "fast8": {"A": 0.6, "B": 0.59, "C": 0.3},
               "reroll": {"A": 0.4, "B": 0.70, "C": 0.3}})


def test_all_plans_on_one_card_collapse_to_one_mark():
    marks = plan_marks(AGREE)
    assert len(marks) == 1 and marks[0].slot == 0 and marks[0].agree
    assert marks[0].text == MARK + ALL_PLANS


def test_split_plans_mark_the_card_each_plan_picks():
    marks = {m.slot: m for m in plan_marks(SPLIT)}
    assert set(marks) == {0, 1} and not any(m.agree for m in marks.values())
    assert marks[0].plans == ("fast9", "fast8") and marks[0].text == f"{MARK}F9 F8"
    assert marks[1].plans == ("reroll",) and marks[1].text == f"{MARK}R"


def test_all_plans_leaves_view_untouched():
    _, verdict, slots = build_view(SPLIT)
    got_slots, got_verdict = apply_plan(slots, verdict, SPLIT, None)
    assert got_slots == slots and got_verdict == verdict


def test_selecting_reroll_moves_the_pick_to_its_top_card():
    _, verdict, slots = build_view(SPLIT)
    assert verdict.action == "CHỌN" and verdict.slot == 0
    got_slots, got = apply_plan(slots, verdict, SPLIT, "reroll")
    assert got.slot == 1 and got.name == "B"
    assert [s.recommended for s in got_slots] == [False, True, False]
    assert [s.score for s in got_slots] == [0.4, 0.70, 0.3]    # diem cua huong dang chon
    assert got.band is None and abs(got.delta - 0.30) < 1e-9


def test_selected_plan_band_uses_its_own_gap():
    _, verdict, slots = build_view(SPLIT)
    _, got = apply_plan(slots, verdict, SPLIT, "fast8")
    assert got.slot == 0 and got.band is not None and got.close_slots == (0, 1)   # 0,60 - 0,59 < nguong sat nut 0,02


def test_without_plan_advice_the_shared_reroll_action_is_kept():
    ev = event({"A": 0.3, "B": 0.2, "C": 0.1}, {"reroll": {"A": 0.1, "B": 0.2, "C": 0.6}},
               reroll=NS(action="REROLL", target_slot=2, expected_gain=0.05, reason="đổi ô yếu"))
    _, verdict, slots = build_view(ev)
    _, got = apply_plan(slots, verdict, ev, "reroll")
    assert replace(got, edge=verdict.edge) == verdict and got.action == "ĐỔI"      # giu hanh dong DOI
    assert got.edge != verdict.edge and got.edge.startswith(next(s.name for s in slots if s.api_name == "C"))


def test_unknown_plan_falls_back_to_shared_ranking():
    _, verdict, slots = build_view(SPLIT)
    assert apply_plan(slots, verdict, SPLIT, "nope") == (list(slots), verdict)


def _advice(action: str, slot: int, gain: float = 0.05, reason: str = "theo huong"):
    return NS(action=action, target_slot=slot, expected_gain=gain, reason=reason)


def test_selected_plan_reroll_verdict_follows_plan_advice():
    # Chung: CHON A. Huong reroll: doi o 2 (C) - hanh dong, o, ky vong deu lay tu khuyen nghi cua huong.
    ev = event({"A": 0.6, "B": 0.4, "C": 0.3}, {"reroll": {"A": 0.5, "B": 0.4, "C": 0.1}},
               by_plan={"reroll": _advice("REROLL", 2, 0.12, "pool huong tot hon")})
    _, verdict, slots = build_view(ev)
    assert verdict.action == "CHỌN"
    got_slots, got = apply_plan(slots, verdict, ev, "reroll")
    assert (got.action, got.slot, got.name) == ("ĐỔI", 2, "C")
    assert abs(got.delta - 0.12) < 1e-9 and got.note == "pool huong tot hon"
    assert [s.recommended for s in got_slots] == [False, False, True]
    assert apply_plan(slots, verdict, ev, None) == (slots, verdict)       # Moi huong: nguyen xep hang chung


def test_selected_plan_pick_overrides_shared_reroll():
    # Chung: DOI o 2. Huong fast9 thay the dang co the tot (PICK) -> CHON the dung dau huong.
    ev = event({"A": 0.3, "B": 0.2, "C": 0.1}, {"fast9": {"A": 0.2, "B": 0.7, "C": 0.1}},
               reroll=_advice("REROLL", 2), by_plan={"fast9": _advice("PICK", 1, 0.0, "chot")})
    _, verdict, slots = build_view(ev)
    assert verdict.action == "ĐỔI"
    _, got = apply_plan(slots, verdict, ev, "fast9")
    assert (got.action, got.slot, got.name, got.note) == ("CHỌN", 1, "B", "chot")
    assert verdict.action == "ĐỔI"
