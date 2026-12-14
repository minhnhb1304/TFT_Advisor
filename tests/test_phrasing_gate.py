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
    context = Block("cx", (
        Idea("shi0", "tempo_hp", "Còn 88 Máu", {"hp": 88}),
        Idea("shi1", "base_tier_a", "Bậc A theo chuyên gia", {}, 1, "Ô 1, Ô 3"),
        Idea("eci0", "advice_level_target", "Nên lên cấp 6 quanh vòng 3-2", {}, 2)))
    edge = Edge("far", "Chờ Đợi Xứng Đáng hơn hẳn Bài Học Sơ Khai", (
        Idea("edi0", "edge_why_base_tier", "bậc cao hơn (A so với B)"),
        Idea("edi1", "edge_trade_econ_fit", "kinh tế")))
    return GateInput({"c0": card, "c1": weak, "cx": context}, edge)


def good() -> dict:
    return {
        "context": {"text": "Còn 88 Máu, chỉ ô 1 và ô 3 có bậc A theo chuyên gia, nên lên cấp 6 quanh vòng 3-2",
                    "ids": ["shi0", "shi1", "eci0"]},
        "cards": [
            {"slot": 0, "text": f"Hợp Fast 8 vì cần sức mạnh giao tranh ngay, dù mới có 1 vàng, tặng {BF}, còn 88 Máu",
             "ids": ["c0i0", "c0i1", "c0i2", "c0i3"]},
            {"slot": 1, "text": "Chỉ bậc B theo chuyên gia, yếu hơn lõi bậc S và A, hạng trung bình 3.45 qua 120 ván",
             "ids": ["c1i0", "c1i1"]}],
        "edge": {"tail": "vì bậc cao hơn (A so với B), dù kém kinh tế", "ids": ["edi0", "edi1"]},
    }


def rules(output: dict, inp: GateInput | None = None) -> set[str]:
    return {v.rule for v in gate.check(output, inp or make_input())}


def mutated(fn) -> dict:
    out = copy.deepcopy(good())
    fn(out)
    return out


def test_valid_one_sentence_per_block_passes_incl_decimal_comma_vs_dot():
    assert gate.check(good(), make_input()) == []


@pytest.mark.parametrize("case, rule", [
    ("wrong_number", "G2"), ("missing_gold", "G2"), ("mangled_name", "G3"), ("invented_champion", "G3"),
    ("econ_word_on_tier_card", "G4"), ("polarity_flip_pos", "G5"), ("polarity_flip_neg", "G5"),
    ("close_word_in_far_tail", "G6"), ("jargon", "G7"), ("camelcase", "G7"), ("overclaim", "G7"),
    ("card_too_long", "G8"), ("context_too_long", "G8"), ("tail_too_long", "G8"),
    ("missing_id", "G1"), ("duplicated_id", "G1"), ("unknown_id", "G1"), ("locked_id", "G1"),
    ("old_lines_schema", "G1"), ("context_missing_owner", "G1"), ("context_owner_number_lost", "G2"),
    ("not_json_object", "G1"),
])
def test_one_failing_case_per_rule(case, rule):
    def change(out):
        c0, c1, ctx = out["cards"][0], out["cards"][1], out["context"]
        match case:
            case "wrong_number": c0["text"] = c0["text"].replace("1 vàng", "2 vàng")
            case "missing_gold": c0["text"] = c0["text"].replace("dù mới có 1 vàng", "dù đang ít vàng")
            case "mangled_name": c0["text"] = c0["text"].replace(BF, "Kiếm BF")
            case "invented_champion": c0["text"] += ", hợp Draven"
            case "econ_word_on_tier_card": c1["text"] += " giúp kinh tế"
            case "polarity_flip_pos": c0["text"] = "Không hợp " + c0["text"]
            case "polarity_flip_neg": c1["text"] = "Bậc B theo chuyên gia, lõi mạnh bậc S và A, hạng trung bình 3.45 qua 120 ván"
            case "close_word_in_far_tail": out["edge"]["tail"] += ", gần ngang nhau"
            case "jargon": c0["text"] = c0["text"].replace("Máu", "Máu HP")
            case "camelcase": c0["text"] += " (AnyComponent)"
            case "overclaim": c0["text"] = "Chắc chắn " + c0["text"]
            case "card_too_long": c0["text"] += " rất" * 15
            case "context_too_long": ctx["text"] += " rất" * 15
            case "tail_too_long": out["edge"]["tail"] += " rất" * 10
            case "missing_id": c0["ids"] = ["c0i0", "c0i1", "c0i2"]
            case "duplicated_id": c0["ids"] = ["c0i0", "c0i1", "c0i2", "c0i3", "c0i1"]
            case "unknown_id": c0["ids"] = [*c0["ids"], "zzz"]
            case "locked_id": c0["ids"] = [*c0["ids"], "c0i4"]
            case "old_lines_schema":
                c0["lines"] = [{"text": c0.pop("text"), "ids": c0.pop("ids")}]
            case "context_missing_owner": ctx["text"] = ctx["text"].replace("chỉ ô 1 và ô 3 có", "có")
            case "context_owner_number_lost": ctx["text"] = ctx["text"].replace("ô 1 và ô 3", "ô 1 và ô")
    out = mutated(change) if case != "not_json_object" else ["x"]
    assert rule in rules(out), gate.check(out, make_input())


def test_word_limit_is_one_sanity_rule_for_every_block_template_plus_5_or_130_percent():
    import math
    assert [inputs.word_limit(n) for n in (3, 10, 20, 40, 60)] == [8, 15, 26, 52, 78]
    assert all(inputs.word_limit(n) == max(n + 5, math.ceil(1.3 * n)) for n in range(1, 80))
    inp = make_input()
    c0, c1, cx = (inp.blocks[k] for k in ("c0", "c1", "cx"))
    for block in (c0, c1, cx):                       # cung mot luat cho the va boi canh; y khoa khong tinh
        assert block.max_words == inputs.word_limit(sum(i.shown_words for i in block.sendable))
    assert c0.max_words > sum(i.shown_words for i in c0.sendable)       # khong ep ngan hon mau
    assert inp.edge.max_words == inputs.word_limit(sum(i.shown_words for i in inp.edge.ideas))
    big = Block("c2", tuple(Idea(f"c2i{n}", "base_measured", "một hai ba bốn năm sáu bảy tám chín mười") for n in range(5)))
    assert big.max_words == 65                       # khong con tran co dinh 35
    payload = inp.payload()
    assert payload["blocks"]["c0"]["max_words"] == c0.max_words and payload["edge"]["max_words"] == inp.edge.max_words
    assert "max_line_chars" not in payload


def test_sentence_at_exact_word_limit_passes_and_one_more_fails():
    inp = make_input()
    out = good()
    text = out["cards"][1]["text"]
    out["cards"][1]["text"] = text + " rồi" * (inp.blocks["c1"].max_words - len(text.split()))
    assert not [v for v in gate.check(out, inp) if v.rule == "G8"]
    out["cards"][1]["text"] += " rồi"
    assert [v for v in gate.check(out, inp) if v.rule == "G8" and v.where == "c1"]


def test_a_card_sentence_as_long_as_the_template_is_fine():
    out = good()
    out["cards"][1]["text"] = "Chỉ bậc B theo chuyên gia, yếu hơn lõi bậc S và A. Hạng trung bình 3,45 qua 120 ván"
    assert gate.check(out, make_input()) == []


def test_context_idea_with_slot_prefix_goes_into_payload_for_the_model():
    row = next(i for i in make_input().payload()["blocks"]["cx"]["ideas"] if i["id"] == "shi1")
    assert row["slots"] == "Ô 1, Ô 3"
    assert "slots" not in make_input().payload()["blocks"]["c0"]["ideas"][0]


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
    only = GateInput({"c2": Block("c2", (Idea("c2i0", "evidence_ordinal", "[⚠ nguồn]"),))})
    assert only.payload()["blocks"] == {}
    assert "G1" in rules({"cards": [{"slot": 2, "text": "x", "ids": ["c2i0"]}]}, only)
    assert gate.check({}, only) == []


def test_missing_block_and_unknown_key_are_schema_violations():
    out = good()
    del out["cards"][1]
    out["bonus"] = 1
    assert {v.where for v in gate.check(out, make_input())} >= {"c1", "-"}
    assert gate.failed_blocks(gate.check(out, make_input())) >= {"c1"}
    assert any("shared" in v.detail for v in gate.check({"shared": {}}, make_input()))     # khoa v3 khong con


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
    # tempo_fit khong co cau du phong (audit-reason-text: "hợp nhịp độ" khong noi vi sao) -> bo ve "vì".
    kinds |= {f"edge_why_{k}" for k in ("board_fit", "econ_fit", "item_fit")}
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
            pattern = r"(?:sh|ec)i\d+" if key == "cx" else rf"{key}i\d+"
            assert len(ids) == len(set(ids)) and all(re.fullmatch(pattern, i) for i in ids)
            assert all(i.kind != ideas.RAW or i.locked for i in block.ideas)
        for s in slots:
            assert f"c{s.slot}" in gi.blocks or not s.reasons
    assert {"c0", "cx"} <= seen_blocks and edges >= {"near", "far", "close"}
    assert not seen_blocks & {"sh", "ec", "nt"}                      # v4: ghi chu doi/chon khong con gui


def test_identity_one_sentence_per_block_of_dev_screens_passes_the_gate(built):
    """Mot khoi = mot cau noi cac y nguyen chu: cong khong duoc bat nham chu that cua engine (tru tran tieng: nhieu y gop co the vuot)."""
    bad: list[str] = []
    checked = 0
    for _, gi in built:
        out: dict = {"cards": []}
        for key, block in gi.blocks.items():
            if not block.sendable:
                continue
            text = ", ".join(f"{i.prefix}: {i.text}" if i.prefix else i.text for i in block.sendable)
            row = {"text": text, "ids": [i.id for i in block.sendable]}
            if key == "cx":
                out["context"] = row
            else:
                out["cards"].append({"slot": int(key[1:]), **row})
        sub = replace(gi, edge=None)
        checked += len([b for b in sub.blocks.values() if b.sendable])
        bad += [str(v) for v in gate.check(out, sub) if v.rule != "G8"]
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
        assert not set(top.payload()["blocks"]) & {"cx"}
    assert checked
    # cong kiem khong doi id cua khoi khong gui: dau ra chi co the top + edge van qua
    gi = GateInput({"c0": make_input().blocks["c0"]}, make_input().edge)
    out = {"cards": good()["cards"][:1], "edge": good()["edge"]}
    assert gate.check(out, gi) == []


def test_top_slot_prefers_recommended_then_rank_one_then_first():
    from types import SimpleNamespace as S
    assert inputs.top_slot([S(slot=0, recommended=False, rank=2), S(slot=1, recommended=True, rank=3)]) == 1
    assert inputs.top_slot([S(slot=0, recommended=False, rank=2), S(slot=2, recommended=False, rank=1)]) == 2
    assert inputs.top_slot([S(slot=1), S(slot=2)]) == 1 and inputs.top_slot([]) is None
