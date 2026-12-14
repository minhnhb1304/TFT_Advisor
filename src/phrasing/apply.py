"""Lop hien thi: cau mau / so cau / Gemini cho tung be mat cua mot man (plan-reason-phrasing.md D3).

    phrase_view(event, strip, verdict, slots, plan_key, mode, entries, model=...) -> Phrased

Chi DOC cache (khong mang). Che do gemini (v4): moi the MOT cau, boi canh (y chung + kinh te cua dai) MOT cau,
duoi cau so sanh; ghi chu doi/chon va canh bao giu cau mau. Dem `output` da luu qua `gate.check` lai (cong doi thi
ket qua theo cong moi), tung khoi truot / thieu cache -> cau mau cua RIENG khoi do (O3). Y khoa chen nguyen van.
Ham nay khong sua `slots` / `verdict` / `strip` va khong cham diem, hang, `recommended`: chi tra chu.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..decision import ideas as ideas_mod
from . import gate
from .cache import cache_key
from .client import PROMPT_VERSION
from .inputs import CONTEXT, Block, GateInput, build_input

MODES = ("template", "phrasebook", "gemini")
TEMPLATE, GEMINI = "template", "gemini"
DECIMAL = re.compile(r"(?<=\d)\.(?=\d)")


def tidy(text: str) -> str:
    """Chu Gemini -> chu hien thi: dau thap phan "," (audit 2026-12-13), "Vàng" giua cau thanh "vàng"."""
    text = DECIMAL.sub(",", text)
    return text[:1] + text[1:].replace("Vàng", "vàng")


@dataclass(frozen=True)
class PLine:
    text: str
    src: str = TEMPLATE        # template | gemini (gemini = qua cong, hien dau "da kiem")

    def to_dict(self) -> dict[str, str]:
        return {"text": self.text, "src": self.src}


@dataclass
class Phrased:
    cards: dict[int, list[PLine]] = field(default_factory=dict)
    context: list[PLine] = field(default_factory=list)      # dai trang thai: y chung + kinh te
    note: list[PLine] = field(default_factory=list)         # ghi chu doi/chon: luon cau mau
    edge: PLine | None = None
    cached: bool = False                       # co muc cache cho dau vao nay (du truot hay qua)


def _template(strip: Any, verdict: Any, slots: list[Any]) -> Phrased:
    t = lambda xs: [PLine(str(x)) for x in xs if x]  # noqa: E731
    return Phrased({s.slot: t(s.reasons) for s in slots}, t([*strip.shared, strip.econ]), t([verdict.note]),
                   PLine(str(verdict.edge)) if verdict.edge else None)


def _sentence(output: dict[str, Any], key: str) -> dict[str, Any]:
    if key == CONTEXT:
        return output["context"]
    return next(i for i in output["cards"] if f"c{i['slot']}" == key)


def _compose(block: Block, item: dict[str, Any]) -> list[PLine]:
    """Cau Gemini (da qua cong) + y khoa nguyen van (moi dong goc mot PLine mau)."""
    out = [PLine(tidy(item["text"]), GEMINI)]
    locked: dict[int, list[Any]] = {}
    for i in block.ideas:
        if i.locked:
            locked.setdefault(i.line, []).append(i)
    for its in locked.values():
        text = ideas_mod.SEP.join(i.text for i in its)
        out.append(PLine(f"{its[0].prefix}: {text}" if its[0].prefix else text))
    return out


def _gemini(base: Phrased, gi: GateInput, entry: dict[str, Any]) -> None:
    output = entry.get("output")
    found = gate.check(output, gi)
    failed = gate.failed_blocks(found)
    if "-" in failed:
        return
    for key, block in gi.blocks.items():
        if key in failed or not block.sendable:
            continue
        lines = _compose(block, _sentence(output, key))
        if key == CONTEXT:
            base.context = lines
        else:
            base.cards[int(key[1:])] = lines
    edge = gi.edge
    if "edge" not in failed and edge is not None and edge.sendable:
        base.edge = PLine(f"{edge.head} {tidy(output['edge']['tail'].strip())}", GEMINI)


def phrase_view(event: Any, strip: Any, verdict: Any, slots: list[Any], plan_key: str | None, mode: str,
                entries: dict[str, Any], *, model: str, prompt_version: str = PROMPT_VERSION) -> Phrased:
    out = _template(strip, verdict, slots)
    if mode != GEMINI:                         # "phrasebook" chua co so cau (P2): dung cau mau
        return out
    gi = build_input(event, strip, verdict, slots, plan_key)
    payload = gi.payload()
    if not payload["blocks"] and "edge" not in payload:
        return out
    entry = entries.get(cache_key(payload, prompt_version, model))
    if not entry or not isinstance(entry.get("output"), dict):
        return out
    out.cached = True
    try:
        _gemini(out, gi, entry)
    except (KeyError, TypeError, StopIteration):      # cache hong / sai luoc do: giu cau mau
        return replace_template(strip, verdict, slots, cached=True)
    return out


def replace_template(strip: Any, verdict: Any, slots: list[Any], *, cached: bool) -> Phrased:
    out = _template(strip, verdict, slots)
    out.cached = cached
    return out
