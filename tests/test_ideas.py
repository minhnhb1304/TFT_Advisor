"""Y (kind + slot) cua cau ly do: chu hien thi khong doi mot byte, dong nao cung tra ve duoc y (P0)."""

from __future__ import annotations

import copy
import json
import pickle
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import reason_golden  # noqa: E402
import reason_kinds_inventory as inventory  # noqa: E402
from src.decision import ideas, margin  # noqa: E402
from src.decision.scoring.types import ComponentScore  # noqa: E402

GOLDEN = json.loads(reason_golden.FIXTURE.read_text(encoding="utf-8"))["screens"]


def entry_of(*reasons: str) -> NS:
    comps = {f"c{i}": ComponentScore(f"c{i}", 0.8, r) for i, r in enumerate(reasons)}
    return NS(components=comps)


# -- chu hien thi giong het ban chup truoc khi gan nhan ------------------------------------


def test_displayed_text_identical_to_golden_on_all_dev_screens():
    inputs = [{k: v for k, v in row.items() if k != "out"} for row in GOLDEN]
    assert len(inputs) == 27
    got = reason_golden.collect(inputs)
    for want, have in zip(GOLDEN, got):
        assert have["out"] == want["out"], f"{want['video']} {want['stage']}"
    assert got == GOLDEN


# -- tra nguoc dong hien thi ve y ----------------------------------------------------------


@pytest.fixture(scope="module")
def resolved():
    cache: dict = {}
    rows = []
    for spec in GOLDEN:
        event = reason_golden.event_of(reason_golden.make_advisor(spec["video"], cache), spec)
        rows.extend(inventory.resolve_all(event))
    return rows


def test_every_displayed_line_resolves_to_a_kind(resolved):
    scored = [r for r in resolved if r[0] in inventory.SURFACES]
    assert {r[0] for r in scored} == set(inventory.SURFACES)
    raw = [(s, t) for s, _, t, found in scored if ideas.RAW in found.kinds]
    assert not raw, raw[:5]


def test_resolved_idea_text_matches_displayed_line(resolved):
    for surface, _, text, found in resolved:
        if surface == "card":
            assert str(found) == text
        elif surface == "shared":                        # tien to "Ô 1, Ô 2: " do viewmodel them vao
            assert text.endswith(str(found))


def test_resolution_covers_split_shared_and_plan_merged_lines(resolved):
    shared = [t for s, _, t, _ in resolved if s == "shared"]
    assert any(ideas.OWNER_PREFIX.match(t) for t in shared)
    assert any(t.startswith("Vì ") for t in shared)       # cau trang thai
    plan_cards = [(t, f) for s, p, t, f in resolved if s == "card" and p != "none"]
    kinds = {k for _, f in plan_cards for k in f.kinds}
    assert {"off_plan"} & kinds or {k for k in kinds if k.startswith("fit_")}
    assert any(len(f.parts) > 1 for _, f in plan_cards)    # y gom nhieu manh (", ")


def test_edge_and_note_keep_their_parts(resolved):
    edge = [f for s, _, _, f in resolved if s == "edge"]
    note = [f for s, _, _, f in resolved if s == "note"]
    assert any(k.startswith("edge_lead") for f in edge for k in f.kinds)
    assert any("edge_subject" in f.kinds for f in edge)
    assert any(k.startswith("verdict_") for f in note for k in f.kinds)
    assert any(k.startswith("evidence_") for f in note for k in f.kinds)


# -- don vi ---------------------------------------------------------------------------------


def test_part_and_line_behave_like_str():
    p = ideas.part("econ_gold_poor", "lại đang chỉ có 3 vàng", gold=3)
    assert p == "lại đang chỉ có 3 vàng" and p.kind == "econ_gold_poor" and p.slots == {"gold": 3}
    joined = ideas.line(p, "chuỗi thường", sep=", ")
    assert joined == "lại đang chỉ có 3 vàng, chuỗi thường"
    assert joined.kinds == ["econ_gold_poor", ideas.RAW]
    assert ideas.line("", "") == ""           # y rong bi bo


def test_copy_and_pickle_keep_kind_and_text():
    nested = ideas.line(ideas.line(ideas.part("a", "x"), ideas.part("b", "y"), sep=", "), ideas.part("c", "z"))
    for clone in (copy.deepcopy(nested), pickle.loads(pickle.dumps(nested))):
        assert str(clone) == "x, y · z" and clone.kinds == ["a", "b", "c"]
    part = pickle.loads(pickle.dumps(ideas.part("k", "t", n=1)))
    assert (part.kind, str(part), part.slots) == ("k", "t", {"n": 1})


def test_component_score_records_ideas_only_when_tagged():
    tagged = ComponentScore("x", 0.7, ideas.part("k", "câu", n=2), {"keep": 1})
    assert tagged.detail["keep"] == 1
    assert tagged.detail["ideas"] == [{"text": "câu", "sep": "", "parts": [{"kind": "k", "text": "câu",
                                                                           "slots": {"n": 2}}]}]
    assert "ideas" not in ComponentScore("x", 0.7, "câu thường").detail
    json.dumps(tagged.detail)                              # ghi log kich ban duoc


def test_lookup_round_trip_split_on_dot_separator():
    entry = entry_of(ideas.line(ideas.part("a", "Ý một"), ideas.part("b", "Ý hai")),
                     ideas.line(ideas.part("c", "Tặng X"), ideas.part("d", "bạn đang thiếu"), sep=", "))
    assert ideas.lookup(entry, "Ý một").kinds == ["a"]
    assert ideas.lookup(entry, "Ý hai").kinds == ["b"]
    assert ideas.lookup(entry, "Tặng X, bạn đang thiếu").kinds == ["c", "d"]
    assert ideas.lookup(entry, "Ô 1, Ô 3: Ý hai").kinds == ["b"]       # dong chung cua dai
    assert ideas.lookup_any([entry_of("lạ"), entry], "Ý một").kinds == ["a"]


def test_part_text_containing_separator_is_found_by_either_piece():
    entry = entry_of(ideas.part("combo_pair", "Hợp A: ý một · ý hai", note="ý một · ý hai"))
    assert ideas.lookup(entry, "Hợp A: ý một").kinds == ["combo_pair"]
    assert ideas.lookup(entry, "ý hai").kinds == ["combo_pair"]


def test_unknown_text_is_raw_and_locked():
    entry = entry_of(ideas.part("a", "Có"))
    found = ideas.lookup(entry, "Không có")
    assert found.kinds == [ideas.RAW] and found.parts[0].locked
    assert ideas.lookup(None, "x").kinds == [ideas.RAW]
    assert ideas.lookup_any([], "x").kinds == [ideas.RAW]
    assert ideas.lookup_note(NS(reason="chuỗi thường"), "chuỗi thường").kinds == [ideas.RAW]


def test_free_text_slots_are_locked():
    p = ideas.part("combo_pair", "Hợp A: B", partner="A", note="B")
    assert p.locked_slots == ("note",)


# -- cau so sanh -----------------------------------------------------------------------------


def _ranking():
    def comp(tier):
        return {"base": NS(detail={"tier": tier}, is_neutral=False, reason="x", score=0.5)}
    a = NS(api_name="A", name="A", components=comp("S"), total=0.7)
    b = NS(api_name="B", name="B", components=comp("B"), total=0.5)
    return NS(entries=[a, b])


def test_compare_sentence_is_join_of_compare_parts():
    ranking = _ranking()
    for gap, parts in ((0.01, {}), (0.05, {"base": 0.05}), (0.2, {"base": 0.15, "econ_fit": -0.03}),
                       (0.05, {"off_plan": 0.05})):
        got = margin.compare_parts(ranking, gap, parts, close=0.02, far=0.10)
        sentence = margin.compare_sentence(ranking, gap, parts, close=0.02, far=0.10)
        assert sentence == margin.join_compare(got) and sentence.parts == tuple(got)
        assert got[0].kind in ("edge_close", "edge_lead_near", "edge_lead_far")
    long = margin.compare_sentence(ranking, 0.2, {"base": 0.15, "econ_fit": -0.03}, close=0.02, far=0.10)
    assert long == "Hơn hẳn B vì bậc cao hơn (S so với B), dù kém hơn về kinh tế"
    assert margin.compare_parts(NS(entries=[]), 0.1, {}) == []


def test_with_subject_lowers_first_letter_and_keeps_parts():
    sentence = margin.compare_sentence(_ranking(), 0.05, {"base": 0.05}, close=0.02, far=0.10)
    shown = margin.with_subject("Tên", sentence)
    assert shown == f"Tên h{sentence[1:]}" and shown.kinds[0] == "edge_subject"
    assert margin.with_subject("Tên", "Hơn X") == "Tên hơn X"
