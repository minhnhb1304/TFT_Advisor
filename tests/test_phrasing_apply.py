"""Lop hien thi cau (P3), offline: tat -> y het; thieu cache / khoi truot -> cau mau tung khoi; hang / diem khong doi."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import reason_golden  # noqa: E402
from src.phrasing import cache  # noqa: E402
from src.phrasing.apply import GEMINI, TEMPLATE, phrase_view  # noqa: E402
from src.phrasing.client import PROMPT_VERSION  # noqa: E402
from src.phrasing.inputs import build_input  # noqa: E402
from src.replay.review import build_choice  # noqa: E402
from src.replay.viewmodel import apply_plan, build_view  # noqa: E402
from src.replay_web import serialize  # noqa: E402
from src.replay_web.alt import Phraser  # noqa: E402

MODEL = "test-model"
GOLDEN = json.loads(reason_golden.FIXTURE.read_text(encoding="utf-8"))["screens"]
TOP = {"sh": "shared", "ec": "econ", "nt": "note"}
CFG = {"replay_rewrite": True, "show_toggle": True, "model": MODEL, "max_line_chars": 90}


@pytest.fixture(scope="module")
def event():
    spec = next(s for s in GOLDEN if s["video"] == "minh_01" and s["stage"] == "4-2")
    inp = {k: v for k, v in spec.items() if k != "out"}
    return reason_golden.event_of(reason_golden.make_advisor(inp["video"], {}), inp)


def view_of(event, key):
    strip, verdict, slots = build_view(event)
    slots, verdict = apply_plan(slots, verdict, event, key)
    return strip, verdict, slots


def identity_output(gi) -> dict:
    """Dau ra "viet lai" hop le: moi khoi gop moi y vao <= max_lines dong, giu nguyen chu."""
    def rows(block):
        ideas = list(block.sendable)
        groups = [ideas[i:i + 2] for i in range(0, len(ideas), 2)]       # toi da 2 y / dong
        if len(groups) > block.max_lines:
            groups = [ideas]                                              # khong gop du: khoi nay se truot cong
        return [{"text": ", ".join(i.text for i in g), "ids": [i.id for i in g]} for g in groups]

    out: dict = {"cards": []}
    for key, block in gi.blocks.items():
        if not block.sendable:
            continue
        if key.startswith("c"):
            out["cards"].append({"slot": int(key[1:]), "lines": rows(block)})
        else:
            out[TOP[key]] = {"lines": rows(block)}
    if gi.edge and gi.edge.sendable:
        tail = "".join((" vì " if i.kind.startswith("edge_why") else ", dù kém hơn về ") + i.text
                       for i in gi.edge.ideas).strip()
        out["edge"] = {"tail": tail, "ids": [i.id for i in gi.edge.ideas]}
    return out


def entries_for(event, plan_keys=(None, "fast9", "fast8", "reroll"), corrupt=None) -> dict:
    entries = {}
    for key in plan_keys:
        strip, verdict, slots = view_of(event, key)
        gi = build_input(event, strip, verdict, slots, key)
        out = identity_output(gi)
        if corrupt:
            corrupt(out)
        entries[cache.cache_key(gi.payload(), PROMPT_VERSION, MODEL)] = {"output": out}
    return entries


def all_lines(ph) -> list:
    return [x for v in ph.cards.values() for x in v] + ph.shared + ph.econ + ph.note + ([ph.edge] if ph.edge else [])


def texts(ph) -> dict:
    return {"cards": {k: [x.text for x in v] for k, v in ph.cards.items()}, "shared": [x.text for x in ph.shared],
            "econ": [x.text for x in ph.econ], "note": [x.text for x in ph.note],
            "edge": ph.edge.text if ph.edge else None}


def test_template_modes_are_identical_to_the_view_model(event):
    strip, verdict, slots = view_of(event, "fast9")
    for mode in ("template", "phrasebook"):
        ph = phrase_view(event, strip, verdict, slots, "fast9", mode, entries_for(event), model=MODEL)
        assert {x.src for x in all_lines(ph)} == {TEMPLATE} and not ph.cached
        assert texts(ph)["cards"] == {s.slot: list(s.reasons) for s in slots}
        assert texts(ph)["shared"] == list(strip.shared) and texts(ph)["edge"] == (verdict.edge or None)


def test_gemini_with_empty_cache_falls_back_to_templates(event):
    strip, verdict, slots = view_of(event, None)
    base = phrase_view(event, strip, verdict, slots, None, "template", {}, model=MODEL)
    miss = phrase_view(event, strip, verdict, slots, None, "gemini", {}, model=MODEL)
    assert texts(miss) == texts(base) and {x.src for x in all_lines(miss)} == {TEMPLATE} and not miss.cached


def test_gemini_with_cache_tags_lines_and_inserts_locked_ideas_verbatim(event):
    strip, verdict, slots = view_of(event, "fast9")
    gi = build_input(event, strip, verdict, slots, "fast9")
    ph = phrase_view(event, strip, verdict, slots, "fast9", "gemini", entries_for(event), model=MODEL)
    assert ph.cached and GEMINI in {x.src for x in all_lines(ph)}
    locked_seen = 0
    for key, block in gi.blocks.items():
        shown = ph.cards.get(int(key[1:]), []) if key.startswith("c") else getattr(ph, TOP[key])
        for idea in block.ideas:
            if idea.locked:
                locked_seen += 1
                assert any(x.text.endswith(idea.text) and x.src == TEMPLATE for x in shown)
            else:
                assert any(idea.text in x.text for x in shown)      # (khoi khong gop du <= max_lines -> mau)
    assert locked_seen > 0


def test_failed_card_uses_template_while_other_cards_use_gemini(event):
    def break_card(out):
        out["cards"][0]["lines"][0]["text"] += " và còn 987 vàng"      # so khong co trong y -> G2

    strip, verdict, slots = view_of(event, "fast9")
    gi = build_input(event, strip, verdict, slots, "fast9")
    sendable = [int(k[1:]) for k, b in gi.blocks.items() if k.startswith("c") and b.sendable]
    assert len(sendable) >= 2
    ph = phrase_view(event, strip, verdict, slots, "fast9", "gemini", entries_for(event, corrupt=break_card),
                     model=MODEL)
    by_slot = {s.slot: list(s.reasons) for s in slots}
    broken, other = sendable[0], sendable[1]
    assert [x.text for x in ph.cards[broken]] == by_slot[broken] and {x.src for x in ph.cards[broken]} == {TEMPLATE}
    assert GEMINI in {x.src for x in ph.cards[other]}


def test_garbled_cache_entry_keeps_templates(event):
    strip, verdict, slots = view_of(event, "fast9")
    gi = build_input(event, strip, verdict, slots, "fast9")
    key = cache.cache_key(gi.payload(), PROMPT_VERSION, MODEL)
    for output in ({"cards": "x"}, {"edge": 3}, {}):
        ph = phrase_view(event, strip, verdict, slots, "fast9", "gemini", {key: {"output": output}}, model=MODEL)
        assert {x.src for x in all_lines(ph)} == {TEMPLATE}


@pytest.mark.parametrize("key", [None, "fast9", "fast8", "reroll"])
def test_ranking_scores_and_recommended_never_change_in_any_mode(event, key):
    strip, verdict, slots = view_of(event, key)
    before = copy.deepcopy((strip, verdict, slots))
    for mode in ("template", "phrasebook", "gemini"):
        phrase_view(event, strip, verdict, slots, key, mode, entries_for(event), model=MODEL)
        assert (strip, verdict, slots) == before
        assert [(s.slot, s.score, s.rank, s.recommended) for s in slots] == \
            [(s.slot, s.score, s.rank, s.recommended) for s in before[2]]


def test_serialize_alt_fields_only_when_phraser_is_on(event, tmp_path):
    off = serialize.plan_views(event)
    assert not any("reasons_alt" in s for v in off.values() for s in v["slots"])
    assert not any("strip_alt" in v or "edge_alt" in v["verdict"] for v in off.values())
    cache.save("vid", entries_for(event), tmp_path)
    on = serialize.plan_views(event, None, Phraser("vid", CFG, tmp_path))
    for k in on:                                   # hang / diem / chu mau khong doi, chi them khoa *_alt
        assert [(s["slot"], s["score"], s["recommended"], s["reasons"]) for s in on[k]["slots"]] == \
            [(s["slot"], s["score"], s["recommended"], s["reasons"]) for s in off[k]["slots"]]
    alt = [s["reasons_alt"][GEMINI] for s in on["fast9"]["slots"]]
    assert any(x["src"] == GEMINI for lines in alt for x in lines)
    assert "strip_alt" in on["fast9"] and json.loads(json.dumps(on)) == on
    assert serialize.plan_views(event, None, Phraser("nothing", CFG, tmp_path)) == off    # khong cache: khong them gi
    assert Phraser.load("vid", type("S", (), {"phrasing": {**CFG, "replay_rewrite": False}})()) is None


def test_event_json_has_phrasing_flags_only_with_a_phraser(event, tmp_path):
    choice = build_choice(event, None, None, "none")
    plain = serialize.event_json(event, choice)
    assert "phrasing" not in plain and "econ_alt" not in plain["hud"]
    cache.save("vid", entries_for(event), tmp_path)
    got = serialize.event_json(event, choice, phraser=Phraser("vid", CFG, tmp_path))
    assert got["phrasing"] == {"toggle": True, "phrasebook": False}
    assert set(got) - {"phrasing"} == set(plain)


def test_phrasing_flags_default_off_and_toggle_on():
    from src.utils.settings import DEFAULTS, Settings  # noqa: PLC0415

    cfg = Settings.load().phrasing
    assert not (cfg["phrasebook"] or cfg["replay_rewrite"] or cfg["live_rewrite"]) and cfg["show_toggle"]
    assert not (DEFAULTS["phrasing"]["replay_rewrite"] or DEFAULTS["phrasing"]["live_rewrite"])
    assert cfg["live_settle_ms"] == 600 and cfg["max_line_chars"] == 90


def test_tidy_normalises_gold_and_decimals_when_composing():
    from src.phrasing.apply import tidy  # noqa: PLC0415

    assert tidy("Hạng trung bình 3.45 qua 120 ván") == "Hạng trung bình 3,45 qua 120 ván"
    assert tidy("Đang chỉ có 13 Vàng, cần thêm Vàng") == "Đang chỉ có 13 vàng, cần thêm vàng"
    assert tidy("Vàng còn ít, mới có 2 Vàng") == "Vàng còn ít, mới có 2 vàng"          # chu hoa chi giu o dau dong
    assert tidy("18.6 vòng 2-5") == "18,6 vòng 2-5"


def test_compose_applies_tidy_to_gemini_lines_but_not_to_template_or_locked(event):
    def shout(out):
        out["cards"][0]["lines"][0]["text"] = out["cards"][0]["lines"][0]["text"].replace("vàng", "Vàng")

    strip, verdict, slots = view_of(event, "fast9")
    ph = phrase_view(event, strip, verdict, slots, "fast9", "gemini", entries_for(event, corrupt=shout), model=MODEL)
    assert all(" Vàng" not in x.text for x in all_lines(ph) if x.src == GEMINI)
