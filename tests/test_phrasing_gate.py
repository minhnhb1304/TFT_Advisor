"""Cong kiem G1-G8 cua src/phrasing: mot ca hong cho moi luat + ca hop le (da gop y) + dau vao dung tu man dev (P1)."""

from __future__ import annotations

import ast
import copy
import json
import re
import sys
from dataclasses import replace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import reason_golden  # noqa: E402
from src.decision import ideas  # noqa: E402
from src.knowledge import vi_names  # noqa: E402
from src.phrasing import catalogue, gate, inputs  # noqa: E402
from src.phrasing.inputs import Block, Edge, GateInput, Idea  # noqa: E402
from src.replay.viewmodel import apply_plan, build_view  # noqa: E402

BF = vi_names.item("BFSword")
GOLDEN = json.loads(reason_golden.FIXTURE.read_text(encoding="utf-8"))["screens"]


def make_input() -> GateInput:
    card = Block("c0", (
        Idea("c0i0", "fit_yes_power", "Hợp Fast 8: hướng này cần sức mạnh giao tranh ngay", {"plan": "Fast 8"}),
        Idea("c0i1", "econ_gold_poor", "lại đang chỉ có 1 vàng", {"gold": 1}),
        Idea("c0i2", "item_grant", f"Tặng {BF}", {"item": BF}),
        Idea("c0i3", "tempo_hp", "Còn 88 Máu", {"hp": 88}),
        Idea("c0i4", "combo_triad", "Đủ bộ dễ chơi: 1 lõi kinh tế", {"note": "Đủ bộ dễ chơi: 1 lõi kinh tế"}),
    ))
    weak = Block("c1", (Idea("c1i0", "base_tier_b", "Chỉ bậc B theo chuyên gia, yếu hơn lõi bậc S và A"),
                        Idea("c1i1", "base_measured", "Hạng trung bình 3,45 qua 120 ván", {})))
    edge = Edge("far", "Chờ Đợi Xứng Đáng hơn hẳn Bài Học Sơ Khai", (
        Idea("edi0", "edge_why_base_tier", "bậc cao hơn (A so với B)"),
        Idea("edi1", "edge_trade_econ_fit", "kinh tế")))
    return GateInput({"c0": card, "c1": weak}, edge)


def good() -> dict:
    return {
        "cards": [
            {"slot": 0, "lines": [
                {"text": "Hợp Fast 8 vì cần sức mạnh giao tranh ngay, dù mới có 1 vàng", "ids": ["c0i0", "c0i1"]},
                {"text": f"Tặng {BF}, đội còn 88 Máu", "ids": ["c0i2", "c0i3"]}]},
            {"slot": 1, "lines": [
                {"text": "Chỉ bậc B theo chuyên gia, yếu hơn lõi bậc S và A", "ids": ["c1i0"]},
                {"text": "Hạng trung bình 3.45 qua 120 ván", "ids": ["c1i1"]}]}],
        "edge": {"tail": "vì bậc cao hơn (A so với B), dù kém hơn về kinh tế", "ids": ["edi0", "edi1"]},
    }


def rules(output: dict, inp: GateInput | None = None) -> set[str]:
    return {v.rule for v in gate.check(output, inp or make_input())}


def mutated(fn) -> dict:
    out = copy.deepcopy(good())
    fn(out)
    return out


def test_valid_merged_output_passes_incl_decimal_comma_vs_dot():
    assert gate.check(good(), make_input()) == []


@pytest.mark.parametrize("case, rule", [
    ("wrong_number", "G2"), ("missing_gold", "G2"), ("mangled_name", "G3"), ("invented_champion", "G3"),
    ("econ_word_on_item_line", "G4"), ("polarity_flip_pos", "G5"), ("polarity_flip_neg", "G5"),
    ("close_word_in_far_tail", "G6"), ("jargon", "G7"), ("camelcase", "G7"), ("overclaim", "G7"),
    ("too_long", "G8"), ("missing_id", "G1"), ("duplicated_id", "G1"), ("unknown_id", "G1"),
    ("locked_id", "G1"), ("too_many_lines", "G1"), ("not_json_object", "G1"),
])
def test_one_failing_case_per_rule(case, rule):
    def c0(out):
        return out["cards"][0]["lines"]

    def change(out):
        match case:
            case "wrong_number": c0(out)[0]["text"] = c0(out)[0]["text"].replace("1 vàng", "2 vàng")
            case "missing_gold": c0(out)[0]["text"] = "Hợp Fast 8 vì cần sức mạnh giao tranh ngay, dù đang ít vàng"
            case "mangled_name": c0(out)[1]["text"] = "Tặng Kiếm BF, đội còn 88 Máu"
            case "invented_champion": c0(out)[1]["text"] += ", hợp Draven"
            case "econ_word_on_item_line": c0(out)[1]["text"] = f"Tặng {BF} giúp kinh tế, còn 88 Máu"
            case "polarity_flip_pos": c0(out)[0]["text"] = ("Không hợp Fast 8 vì cần sức mạnh giao tranh ngay, "
                                                          "dù mới có 1 vàng")
            case "polarity_flip_neg": out["cards"][1]["lines"][0]["text"] = "Bậc B theo chuyên gia, lõi mạnh bậc S và A"
            case "close_word_in_far_tail": out["edge"]["tail"] += ", gần ngang nhau"
            case "jargon": c0(out)[1]["text"] = f"Tặng {BF}, HP còn 88 Máu"
            case "camelcase": c0(out)[1]["text"] = f"Tặng {BF} (AnyComponent), còn 88 Máu"
            case "overclaim": c0(out)[1]["text"] = f"Tặng {BF}, chắc chắn còn 88 Máu"
            case "too_long": c0(out)[1]["text"] += " " + "rất " * 40
            case "missing_id": c0(out)[1]["ids"] = ["c0i2"]
            case "duplicated_id": c0(out)[1]["ids"] = ["c0i2", "c0i3", "c0i1"]
            case "unknown_id": c0(out)[1]["ids"] = ["c0i2", "c0i3", "zzz"]
            case "locked_id": c0(out)[1]["ids"] = ["c0i2", "c0i3", "c0i4"]
            case "too_many_lines": c0(out).extend({"text": "x", "ids": ["c0i3"]} for _ in range(2))
    out = mutated(change) if case != "not_json_object" else ["x"]
    assert rule in rules(out), gate.check(out, make_input())


def test_a_line_may_merge_at_most_two_ideas():
    out = good()
    out["cards"][0]["lines"] = [
        {"text": "Hợp Fast 8 vì cần sức mạnh giao tranh ngay, dù mới có 1 vàng, tặng " + BF, "ids": ["c0i0", "c0i1", "c0i2"]},
        {"text": "Còn 88 Máu", "ids": ["c0i3"]}]
    found = [v for v in gate.check(out, make_input()) if v.where == "c0"]
    assert any(v.rule == "G1" and "gop 3 y" in v.detail for v in found)


def test_length_limit_follows_the_longest_cited_idea_not_the_sum():
    out = good()
    line = out["cards"][0]["lines"][0]
    line["text"] += " rất" * 10                       # ~100 ky tu: ngan hon tong 2 y x 1,15 nhung dai hon 90 va y dai nhat x 1,15
    found = [v for v in gate.check(out, make_input()) if v.where == "c0"]
    assert [v.rule for v in found if v.rule == "G8"], found


def _long_pair_input() -> GateInput:
    a = "Chỉ bậc B theo chuyên gia, yếu hơn lõi bậc S và A, nên cần nhiều điều kiện khác đi kèm mới đáng chọn"   # ~100
    b = "Hạng trung bình 3,45 qua 120 ván, thấp hơn mặt bằng chung của các lõi cùng bậc"                       # ~80
    return GateInput({"c1": Block("c1", (Idea("c1i0", "base_tier_b", a), Idea("c1i1", "base_measured", b)))})


def test_merged_line_limit_adds_half_of_the_shorter_idea():
    inp = _long_pair_input()
    a, b = (i.text for i in inp.blocks["c1"].ideas)
    limit = int(len(a) * 1.15 + 0.5 * len(b))
    assert limit > int(len(a) * 1.15) and limit > 90
    text = (a + ", " + b)[:limit].replace("3,45", "3.45")
    out = {"cards": [{"slot": 1, "lines": [{"text": text, "ids": ["c1i0", "c1i1"]}]}]}
    assert "G8" not in {v.rule for v in gate.check(out, inp)}
    out["cards"][0]["lines"][0]["text"] = text + "x" * (limit - len(text) + 1)
    assert "G8" in {v.rule for v in gate.check(out, inp)}


def test_single_idea_line_keeps_plain_limit():
    inp = _long_pair_input()
    a = inp.blocks["c1"].ideas[0].text
    out = {"cards": [{"slot": 1, "lines": [{"text": a + "x" * 40, "ids": ["c1i0"]},
                                           {"text": "Hạng trung bình 3.45 qua 120 ván", "ids": ["c1i1"]}]}]}
    assert any(v.rule == "G8" for v in gate.check(out, inp))


def test_number_matching_ignores_fast_labels_and_names():
    assert gate.numbers("Hợp Fast 9 khi còn 88 Máu, 3,5 vàng") == {"88", "3.5"}
    assert gate.numbers("Số 7 May Mắn") == set()          # so nam trong ten trang bi


def test_edge_close_or_locked_tail_is_never_sent_and_a_tail_for_it_fails():
    inp = make_input()
    close = replace(inp, edge=replace(inp.edge, level="close"))
    assert not close.edge.sendable and "edge" not in close.payload()
    assert "G6" in rules(good(), close)
    locked = replace(inp, edge=replace(inp.edge, ideas=(Idea("edi0", "edge_why_econ_fit_idea", "lõi cho vàng"),)))
    assert not locked.edge.sendable


def test_locked_ideas_are_not_in_payload_and_locked_only_block_is_not_rewritable():
    payload = make_input().payload()
    ids = [i["id"] for b in payload["blocks"].values() for i in b["ideas"]]
    assert "c0i4" not in ids and "c0i0" in ids
    only = GateInput({"nt": Block("nt", (Idea("nti0", "evidence_ordinal", "[⚠ nguồn]"),))})
    assert only.payload()["blocks"] == {}
    assert "G1" in rules({"note": {"lines": [{"text": "x", "ids": ["nti0"]}]}}, only)
    assert gate.check({}, only) == []


def test_missing_block_and_unknown_key_are_schema_violations():
    out = good()
    del out["cards"][1]
    out["bonus"] = 1
    assert {v.where for v in gate.check(out, make_input())} >= {"c1", "-"}
    assert gate.failed_blocks(gate.check(out, make_input())) >= {"c1"}


# -- catalogue ------------------------------------------------------------------------------


def test_catalogue_covers_every_kind_in_source_and_on_dev_screens():
    kinds = set()
    for path in (ROOT / "src" / "decision").rglob("*.py"):
        kinds |= set(re.findall(r"""(?:part|idea)\(\s*"([a-z_]+)"[,)]""", path.read_text(encoding="utf-8")))
    kinds |= {f"base_tier_{t}" for t in "sabc"} | {f"econ_{w}" for w in ("early", "mid", "late")}
    kinds |= {f"fit_turn_{t}_{k}" for t in ("cap", "hp") for k in ("power", "no_eco")}
    kinds |= {f"item_have_{h}" for h in ("short", "enough", "surplus")}
    kinds |= {f"state_note_{w}" for w in ("up", "down", "higher", "lower")}
    kinds |= {f"edge_trade_{k}" for k in ("base", "board_fit", "econ_fit", "item_fit", "tempo_fit", "plan", "core",
                                          "off_damage", "off_plan")}
    kinds |= {f"edge_why_{k}" for k in ("board_fit", "econ_fit", "item_fit", "tempo_fit")}
    kinds |= {f"edge_why_{k}_idea" for k in ("board_fit", "econ_fit", "item_fit", "tempo_fit")}
    missing = sorted(k for k in kinds if k not in catalogue.CATALOGUE and k != "raw")
    assert not missing, missing
    assert len(catalogue.CATALOGUE) >= 66


def test_unknown_and_raw_kinds_are_locked_and_locked_slots_imply_locked_kind():
    assert catalogue.spec(ideas.RAW).locked and catalogue.spec("never_heard_of_it").locked
    assert all(catalogue.spec(k).locked for k in ("combo_pair", "edge_close", "evidence_ordinal"))
    for kind, sp in catalogue.CATALOGUE.items():
        assert sp.polarity in {"pos", "neg", "neu"}, kind
        assert sp.criteria <= set(catalogue.CRITERIA), kind
        if kind.endswith("_idea"):
            assert sp.locked, kind


# -- dau vao dung tu man dev ----------------------------------------------------------------


@pytest.fixture(scope="module")
def built():
    cache: dict = {}
    out = []
    for spec in GOLDEN:
        inp = {k: v for k, v in spec.items() if k != "out"}
        event = reason_golden.event_of(reason_golden.make_advisor(inp["video"], cache), inp)
        strip, verdict, slots = build_view(event)
        for key in (None, "fast9", "reroll"):
            got_slots, got = apply_plan(list(slots), replace(verdict), event, key)
            out.append((got_slots, inputs.build_input(event, strip, got, got_slots, key)))
    return out


def test_build_input_has_ids_kinds_and_json_payload(built):
    seen_blocks, edges = set(), set()
    for slots, gi in built:
        json.dumps(gi.payload(), ensure_ascii=False)
        seen_blocks |= set(gi.blocks)
        edges.add(gi.edge.level if gi.edge else None)
        for key, block in gi.blocks.items():
            ids = [i.id for i in block.ideas]
            assert len(ids) == len(set(ids)) and all(re.fullmatch(rf"{key}i\d+", i) for i in ids)
            assert all(i.kind != ideas.RAW or i.locked for i in block.ideas)
        for s in slots:
            assert f"c{s.slot}" in gi.blocks or not s.reasons
    assert {"c0", "sh", "ec", "nt"} <= seen_blocks and edges >= {"near", "far", "close"}


def test_identity_rephrasing_of_dev_screens_passes_the_gate(built):
    """Mot dong hien thi = mot dong dau ra, y nguyen chu: cong khong duoc bat nham chu that cua engine."""
    names = {"sh": "shared", "ec": "econ", "nt": "note"}
    bad: list[str] = []
    checked = 0
    for _, gi in built:
        out: dict = {"cards": []}
        skipped: set[str] = set()
        for key, block in gi.blocks.items():
            by_line: dict[int, list[Idea]] = {}
            for i in block.ideas:
                by_line.setdefault(i.line, []).append(i)
            rows = [{"text": ", ".join(i.text for i in its), "ids": [i.id for i in its]}
                    for its in by_line.values() if not any(i.locked for i in its)]
            if len(rows) != len(by_line) or any(len(r["ids"]) > gate.MAX_MERGE for r in rows):
                skipped.add(key)
                continue                              # dong co y khoa / dong goc co > 2 y: khong thuoc ca nay
            if key.startswith("c"):
                out["cards"].append({"slot": int(key[1:]), "lines": rows})
            elif block.sendable:
                out[names[key]] = {"lines": rows}
        sub = replace(gi, blocks={k: b for k, b in gi.blocks.items()
                                  if k not in skipped and (k.startswith("c") or names[k] in out) and b.sendable and
                                  len({i.line for i in b.ideas}) == len({i.line for i in b.sendable})}, edge=None)
        checked += len(sub.blocks)
        bad += [str(v) for v in gate.check(out, sub) if v.where in sub.blocks]
    assert not bad, bad[:5]
    assert checked > 200, checked


# -- phrasing khong duoc import boi duong quyet dinh -------------------------------------------


def test_decision_and_eval_never_import_phrasing():
    files = list((ROOT / "src" / "decision").rglob("*.py")) + [ROOT / "scripts" / "eval_plan_advice.py",
                                                              ROOT / "scripts" / "run_evaluation.py"]
    offenders = []
    for path in files:
        if not path.exists():
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            mods = ([a.name for a in node.names] if isinstance(node, ast.Import)
                    else [node.module or ""] + [a.name for a in node.names] if isinstance(node, ast.ImportFrom) else [])
            if any("phrasing" in m.split(".") for m in mods):
                offenders.append(f"{path.name}:{node.lineno}")
    assert not offenders, offenders


def test_live_top_only_input_sends_just_the_recommended_card_and_gate_ignores_the_rest():
    cache: dict = {}
    checked = 0
    for spec in GOLDEN[:12]:
        inp = {k: v for k, v in spec.items() if k != "out"}
        event = reason_golden.event_of(reason_golden.make_advisor(inp["video"], cache), inp)
        strip, verdict, slots = build_view(event)
        full = inputs.build_input(event, strip, verdict, slots, None)
        top = inputs.build_input(event, strip, verdict, slots, None, cards="top")
        want = f"c{inputs.top_slot(slots)}"
        assert set(top.blocks) <= {want} and top.edge == full.edge
        assert set(top.payload()["blocks"]) <= {want}
        if want in full.blocks:
            assert top.blocks[want] == full.blocks[want]
            checked += 1
        assert not set(top.payload()["blocks"]) & {"sh", "ec", "nt"}
    assert checked
    # cong kiem khong doi id cua khoi khong gui: dau ra chi co the top + edge van qua
    gi = GateInput({"c0": make_input().blocks["c0"]}, make_input().edge)
    out = good()
    out["cards"] = out["cards"][:1]
    assert gate.check(out, gi) == []


def test_top_slot_prefers_recommended_then_rank_one_then_first():
    from types import SimpleNamespace as S
    assert inputs.top_slot([S(slot=0, recommended=False, rank=2), S(slot=1, recommended=True, rank=3)]) == 1
    assert inputs.top_slot([S(slot=0, recommended=False, rank=2), S(slot=2, recommended=False, rank=1)]) == 2
    assert inputs.top_slot([S(slot=1), S(slot=2)]) == 1 and inputs.top_slot([]) is None
