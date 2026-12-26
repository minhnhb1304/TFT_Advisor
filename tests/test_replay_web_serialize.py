"""Replay web: event -> JSON (docs/replay-web/service.md "JSON mot moc"). Khong Qt, khong OCR."""

from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest

from src.live.events import AdviceReady
from src.replay.bands import MATCH
from src.replay.detail import build_detail
from src.replay.review import build_choice
from src.replay.viewmodel import PLAN_CHOICES, apply_plan, build_view, with_plan_totals
from src.replay_web import serialize
from tests.test_plan_fit import FAST8, FAST9, REROLL, advisor, state

NAMES = ("ECO", "XP", "COMBAT")
MOC_KEYS = {"t", "stage", "hud", "verdict", "summary", "slots", "plans", "chips", "by_plan", "choice", "detail",
            "held", "unread", "state_note", "latency_ms"}
TOKENS = {"fast9": "F9", "fast8": "F8", "reroll": "R"}


def scored_event(t: float = 12.0, stage: str = "3-2", unread_slot: int | None = None, held=(), **state_kw):
    """AdviceReady that (diem tu advisor that), the doc tu `NAMES`; `unread_slot` = o khong doc duoc."""
    adv = advisor(FAST9, FAST8, REROLL)
    st = state(**state_kw)
    st.augments = list(held)
    names = [n for i, n in enumerate(NAMES) if i != unread_slot]
    plans = adv.rank_by_plan(names, st)
    for line in plans.lines:                       # config thu khong co token: gan tay nhu config that
        for plan in line.plans:
            object.__setattr__(plan, "token", TOKENS[plan.key])
    cards = tuple(NS(slot=i, title=n.title(), api_names=() if i == unread_slot else (n,), confidence=1.0,
                     reason="Bùa Lợi Ích ??" if i == unread_slot else "") for i, n in enumerate(NAMES))
    bundle = NS(ranking=adv.rank(names, st), plans=plans, reroll=None, economy=[], stale_data=[])
    return AdviceReady(t=t, stage=stage, bundle=bundle, state=st, cards=cards, rerolls=None,
                       never_seen=("streak",), latency_ms={"cards": 12.345})


def test_moc_has_exactly_the_spec_keys_and_is_json():
    event = scored_event()
    out = serialize.event_json(event, build_choice(event, "XP", "fast9"))
    assert set(out) == MOC_KEYS
    assert json.loads(json.dumps(out, ensure_ascii=False)) == out
    assert out["t"] == 12.0 and out["stage"] == "3-2" and out["latency_ms"] == {"cards": 12.3}


def test_slots_follow_slot_order_with_the_choice_ranking_and_score_text():
    event = scored_event()
    choice = build_choice(event, "XP", "fast9")
    out = serialize.event_json(event, choice)
    _, _, base = build_view(event)
    expect = with_plan_totals(base, event, "fast9")
    assert [s["slot"] for s in out["slots"]] == [0, 1, 2]
    for got, vm in zip(out["slots"], expect):
        assert got["score"] == pytest.approx(vm.score) and got["score_text"] == vm.score_text
        assert got["api_name"] == vm.api_name and got["name"] == vm.name
        assert got["recommended"] == (vm.slot == choice.suggested_slot)


def test_verdict_has_properties_and_band_as_dict():
    event = scored_event()
    out = serialize.event_json(event, None)["verdict"]
    _, verdict, _ = build_view(event)
    assert out["headline"] == verdict.headline and out["delta_text"] == verdict.delta_text
    assert out["action"] == "CHỌN" and isinstance(out["slot"], int)
    assert out["band"] is None or set(out["band"]) == {"key", "label", "mark"}


def test_by_plan_matches_apply_plan_for_every_plan_choice():
    event = scored_event()
    out = serialize.event_json(event, None)["by_plan"]
    assert set(out) == {"all", "fast9", "fast8", "reroll"}
    for key, _label, _tip in PLAN_CHOICES:
        _, verdict, slots = build_view(event)
        slots, verdict = apply_plan(slots, verdict, event, key)
        got = out[serialize.plan_key_json(key)]
        assert got["verdict"]["slot"] == verdict.slot and got["verdict"]["headline"] == verdict.headline
        assert [s["score"] for s in got["slots"]] == pytest.approx([s.score for s in slots])
        assert len(got["chips"]) <= 3
    # Moi huong: chip mang dau huong (▸...), huong cu the thi khong
    assert any(c["mark"] for c in out["all"]["chips"])
    assert not any(c["mark"] for c in out["fast9"]["chips"])
    assert all(isinstance(c["text"], str) for c in out["all"]["chips"])


def test_detail_per_plan_rows_sum_to_total():
    event = scored_event()
    out = serialize.event_json(event, None)["detail"]
    assert set(out) == {"all", "fast9", "fast8", "reroll"}
    for key, _label, _tip in PLAN_CHOICES:
        detail = build_detail(event, key)
        got = out[serialize.plan_key_json(key)]
        assert got["plan_tag"] == detail.plan_tag and len(got["rows"]) == 3
        for row in got["rows"]:
            assert row["parts_sum"] == pytest.approx(row["total"], abs=0.005)


def test_unread_slot_keeps_raw_ocr_text_and_hud_unknown_is_null():
    out = serialize.event_json(scored_event(unread_slot=1), None)
    assert out["unread"] == [{"slot": 1, "raw": "Bùa Lợi Ích ??"}]
    assert out["slots"][1]["unread"] and out["slots"][1]["raw_text"] == "Bùa Lợi Ích ??"
    assert out["hud"]["streak"] is None and out["hud"]["gold"] == "30"
    assert "streak" in out["hud"]["unknown"] and out["hud"]["hud_warnings"]
    assert out["hud"]["line"].startswith("3-2")


def test_held_comes_from_the_event_state():
    out = serialize.event_json(scored_event(held=("DA_BirthdayReunion",)), None)
    assert out["held"] == ["DA_BirthdayReunion"]


def test_choice_json_roundtrip_keeps_the_shared_band_object():
    event = scored_event()
    best = max(event.bundle.ranking.entries, key=lambda e: e.total).api_name
    choice = build_choice(event, best, None)
    data = serialize.choice_json(choice)
    assert data["band"] == {"key": "match", "label": MATCH.label, "mark": MATCH.mark}
    back = serialize.choice_from_json(json.loads(json.dumps(data)))
    assert back == choice and back.band is MATCH
    assert serialize.choice_from_json(None) is None


def test_summary_counts_judged_and_matched_screens():
    event = scored_event()
    best = max(event.bundle.ranking.entries, key=lambda e: e.total).api_name
    worst = min(event.bundle.ranking.entries, key=lambda e: e.total).api_name
    match = build_choice(event, best, None)
    other = build_choice(scored_event(stage="4-2"), worst, None)
    unknown = build_choice(scored_event(stage="5-2"), None, None)
    out = serialize.summary_json([(match, 10.0), (other, 40.0), (unknown, 70.0), (None, 90.0)])
    assert out["judged"] == 2 and out["matched"] == 1 and out["screens"] == 3
    assert out["text"] == "Khớp 1/2 · 1 màn chưa so được"
    assert [m["stage"] for m in out["mismatches"]] == ["4-2"]


def test_by_plan_carries_the_selected_plan_shortage_only():
    from src.decision.scoring.plan_fit import PlanShortage  # noqa: PLC0415

    event = scored_event()
    event.bundle.plans.shortages["fast9"] = PlanShortage("fast9", "4-2", 24, 60, 40, 8, 44)
    out = serialize.event_json(event, None)["by_plan"]
    assert out["fast9"]["shortage"]["text"] == "thiếu 24 vàng ở vòng 4-2 để lên cấp 8 và còn 40 vàng"
    assert out["fast9"]["shortage"]["missing"] == 24
    assert out["all"]["shortage"] is None and out["fast8"]["shortage"] is None
    json.dumps(out)


def test_guess_scored_on_first_fully_read_event():
    """Doan truoc cham tren moc doc du 3 the; moc 0 con o chua doc (audit UI 2026-12-26 #3)."""
    ev = lambda *names: NS(cards=[NS(api_names=[n] if n else []) for n in names])  # noqa: E731
    assert serialize.first_read([ev("A", None, "C"), ev("A", "B", "C"), ev("A", "B", "D")]) == 1
    assert serialize.first_read([ev("A", "B", "C")]) == 0
    assert serialize.first_read([ev(None, "B", "C"), ev("A", None, "C")]) == 0  # khong moc nao du -> moc 0
