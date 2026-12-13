"""Lop hien thi: cau mau / so cau / Gemini cho tung be mat cua mot man (plan-reason-phrasing.md D3).

    phrase_view(event, strip, verdict, slots, plan_key, mode, entries, model=...) -> Phrased

Chi DOC cache (khong mang). Che do gemini: dem `output` da luu qua `gate.check` lai (cong doi thi ket qua theo
cong moi), tung khoi truot / thieu cache -> cau mau cua RIENG khoi do (O3). Y khoa chen nguyen van. Ham nay
khong sua `slots` / `verdict` / `strip` va khong cham diem, hang, `recommended`: chi tra chu.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..decision import ideas as ideas_mod
from . import gate
from .cache import cache_key
from .client import PROMPT_VERSION
from .inputs import MAX_LINE_CHARS, Block, GateInput, build_input

MODES = ("template", "phrasebook", "gemini")
TEMPLATE, GEMINI = "template", "gemini"
TOP = {"sh": "shared", "ec": "econ", "nt": "note"}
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
    shared: list[PLine] = field(default_factory=list)
    econ: list[PLine] = field(default_factory=list)
    note: list[PLine] = field(default_factory=list)
    edge: PLine | None = None
    cached: bool = False                       # co muc cache cho dau vao nay (du truot hay qua)


def _template(strip: Any, verdict: Any, slots: list[Any]) -> Phrased:
    t = lambda xs: [PLine(str(x)) for x in xs if x]  # noqa: E731
    return Phrased({s.slot: t(s.reasons) for s in slots}, t(strip.shared), t([strip.econ]), t([verdict.note]),
                   PLine(str(verdict.edge)) if verdict.edge else None)


def _block_lines(output: dict[str, Any], key: str) -> list[dict[str, Any]]:
    if key.startswith("c"):
        item = next(i for i in output["cards"] if f"c{i['slot']}" == key)
        return item["lines"]
    return output[TOP[key]]["lines"]


def _compose(block: Block, rows: list[dict[str, Any]]) -> list[PLine] | None:
    """Dong Gemini (da qua cong) + y khoa nguyen van. None = khong ghep duoc (khoi dung cau mau)."""
    by_id = {i.id: i for i in block.ideas}
    out: list[PLine] = []
    for row in rows:
        prefixes = {by_id[i].prefix for i in row["ids"]}
        if len(prefixes) > 1:                  # gop y cua cac o khac nhau vao mot dong chung: khong gan duoc "Ô x:"
            return None
        prefix = next(iter(prefixes), "")
        body = tidy(row["text"])
        out.append(PLine(f"{prefix}: {body}" if prefix else body, GEMINI))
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
        lines = _compose(block, _block_lines(output, key))
        if lines is None:
            continue
        if key.startswith("c"):
            base.cards[int(key[1:])] = lines
        else:
            setattr(base, TOP[key], lines)
    edge = gi.edge
    if "edge" not in failed and edge is not None and edge.sendable:
        base.edge = PLine(f"{edge.head} {tidy(output['edge']['tail'].strip())}", GEMINI)


def phrase_view(event: Any, strip: Any, verdict: Any, slots: list[Any], plan_key: str | None, mode: str,
                entries: dict[str, Any], *, model: str, prompt_version: str = PROMPT_VERSION,
                max_line_chars: int = MAX_LINE_CHARS) -> Phrased:
    out = _template(strip, verdict, slots)
    if mode != GEMINI:                         # "phrasebook" chua co so cau (P2): dung cau mau
        return out
    gi = build_input(event, strip, verdict, slots, plan_key, max_line_chars)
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
