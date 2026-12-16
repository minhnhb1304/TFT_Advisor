"""Dau vao cua cong kiem: cac y (id + kind + chu mau + slot) cua tung the / dai chung / ghi chu / cau so sanh.

`build_input` dung tu mot man replay da qua `build_view` + `apply_plan` (dung nhu nguoi choi thay): moi dong
hien thi -> `ideas.lookup*` -> cac `Part`; moi Part la mot y co id. Id: `c<o>i<n>` (the o), `shi<n>` (dai chung),
`eci<n>` (kinh te tren dai), `edi<n>` (duoi cau so sanh). Cau truc v4: khoi `cx` (boi canh) GOP dai chung + kinh
te thanh MOT cau; moi the MOT cau; ghi chu doi/chon (`nt`) khong con gui - hien nguyen van.

QUYET DINH khoa (documented): y khoa (catalogue.locked / kind la / raw / slot `note`/`idea`) KHONG gui cho LLM.
Lop hien thi chen nguyen van; cong kiem coi viec LLM nhac id khoa la loi. Cau so sanh: phan dau (ten the +
"hơn/hơn hẳn X" hoac ca cau "gần ngang") do code viet; LLM chi viet DUOI (ly do + "dù kém hơn về ..."); duoi chi
duoc gui khi moi y cua no deu khong khoa va muc khong phai `close`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from ..decision import ideas
from .catalogue import spec

CONTEXT = "cx"                # khoi boi canh: y chung (sh) + kinh te (ec) cua dai trang thai
WORDS_SLACK = 5               # G8 chi la chan "lan man": <= max(mau + 5, ceil(1,3 x mau)) tieng, cung luat moi khoi
WORDS_RATIO = 1.3
HEAD_KINDS = {"edge_subject", "edge_lead_near", "edge_lead_far", "edge_close", "edge_close_tradeoff"}
LEVELS = {"edge_close": "close", "edge_close_tradeoff": "close", "edge_lead_near": "near", "edge_lead_far": "far"}


def words(text: str) -> int:
    """So tieng (am tiet) tieng Viet = so tu cach nhau bang khoang trang."""
    return len(text.split())


def word_limit(template_words: int) -> int:
    """Tran G8 cua mot cau: max(mau + 5, ceil(1,3 x mau)); mau = tong tieng cac y duoc trich (khong ep ngan hon)."""
    return max(template_words + WORDS_SLACK, math.ceil(WORDS_RATIO * template_words))


@dataclass(frozen=True)
class Idea:
    id: str
    kind: str
    text: str
    slots: dict[str, Any] = field(default_factory=dict)
    line: int = 0                 # chi so dong hien thi goc trong khoi
    prefix: str = ""              # "Ô 1, Ô 3" cua dong chung cua dai: cau boi canh phai noi ro cac o nay

    @property
    def shown_words(self) -> int:
        """Tieng cua y nhu cau mau hien (tien to "Ô 1, Ô 3" tinh cung)."""
        return words(f"{self.prefix} {self.text}")

    @property
    def locked(self) -> bool:
        return spec(self.kind).locked or any(k in ideas.LOCKED_SLOTS for k in self.slots)


@dataclass(frozen=True)
class Block:
    key: str                      # c0 / c1 / c2 / cx
    ideas: tuple[Idea, ...]

    @property
    def sendable(self) -> tuple[Idea, ...]:
        return tuple(i for i in self.ideas if not i.locked)

    @property
    def max_words(self) -> int:
        """Tran so tieng cua MOT cau cua khoi (boi canh / the): `word_limit` cua tong tieng cac y gui di."""
        return word_limit(sum(i.shown_words for i in self.sendable))


@dataclass(frozen=True)
class Edge:
    level: str                    # close | near | far
    head: str                     # do code viet: "<ten the> hơn <X>" / ca cau "gần ngang"
    ideas: tuple[Idea, ...]       # cac y cua duoi (ly do + danh doi)

    @property
    def max_words(self) -> int:
        return word_limit(sum(i.shown_words for i in self.ideas))

    @property
    def sendable(self) -> bool:
        return self.level != "close" and bool(self.ideas) and not any(i.locked for i in self.ideas)


@dataclass(frozen=True)
class GateInput:
    blocks: dict[str, Block]
    edge: Edge | None = None

    def payload(self) -> dict[str, Any]:
        """Phan gui cho LLM: chi cac y KHONG khoa (id, kind, chu mau; `slots` neu y chi dung cho mot so o) + tran so tieng."""
        def row(i: Idea) -> dict[str, str]:
            return {"id": i.id, "kind": i.kind, "text": i.text, **({"slots": i.prefix} if i.prefix else {})}

        out: dict[str, Any] = {"blocks": {}}
        for key, b in self.blocks.items():
            if b.sendable:
                out["blocks"][key] = {"max_words": b.max_words, "input_words": sum(words(i.text) for i in b.sendable),
                                      "ideas": [row(i) for i in b.sendable]}
        if self.edge and self.edge.sendable:
            out["edge"] = {"level": self.edge.level, "head": self.edge.head, "max_words": self.edge.max_words,
                           "ideas": [row(i) for i in self.edge.ideas]}
        return out


def _idea_rows(prefix: str, found: list[tuple[str, ideas.Line, str]], first_line: int = 0) -> tuple[Idea, ...]:
    out: list[Idea] = []
    for li, (shown, line, owner) in enumerate(found, first_line):
        parts = line.parts if str(line) == shown else (ideas.Part(ideas.RAW, shown),)   # chu lech -> khoa
        out.extend(Idea(f"{prefix}i{len(out)}", p.kind, str(p), dict(p.slots), li, owner) for p in parts)
    return tuple(out)


def _owner(text: str) -> tuple[str, str]:
    m = ideas.OWNER_PREFIX.match(text)
    return (m.group(1), text[m.end():]) if m else ("", text)


def _edge(verdict: Any) -> Edge | None:
    edge = getattr(verdict, "edge", "")
    parts = edge.parts if isinstance(edge, ideas.Line) else ()
    head = [p for p in parts if p.kind in HEAD_KINDS]
    level = next((LEVELS[p.kind] for p in head if p.kind in LEVELS), "")
    if not level:
        return None
    tail = [p for p in parts if p.kind not in HEAD_KINDS]
    rows = tuple(Idea(f"edi{n}", p.kind, str(p), dict(p.slots)) for n, p in enumerate(tail))
    return Edge(level, " ".join(str(p) for p in head), rows)


def top_slot(slots: list[Any]) -> int | None:
    """O duoc khuyen (recommended), khong co thi o hang 1, khong co nua thi o dau tien."""
    pick = next((s for s in slots if getattr(s, "recommended", False)), None)         or next((s for s in slots if getattr(s, "rank", None) == 1), None) or next(iter(slots), None)
    return None if pick is None else pick.slot


def build_input(event: Any, strip: Any, verdict: Any, slots: list[Any], plan_key: str | None,
                cards: str = "all") -> GateInput:
    """Man replay (event + strip/verdict/slots sau `apply_plan(.., plan_key)`) -> `GateInput`.

    cards="top" (live): chi gui the dung dau + cau so sanh; khoi khac (ke ca boi canh) giu cau mau.
    Ghi chu doi/chon (`verdict.note`) va canh bao khong bao gio gui: hien nguyen van."""
    from ..replay.review import _ranking  # noqa: PLC0415 - tang hien thi, import tre cho nhe

    def entries(key: str | None) -> dict[str, Any]:
        ranking, _ = _ranking(getattr(event, "bundle", None), key)
        return {e.api_name: e for e in getattr(ranking, "entries", None) or []}

    blocks: dict[str, Block] = {}
    for s in slots:
        entry = entries(plan_key).get(s.api_name)
        found = [(t, ideas.lookup(entry, t), "") for t in s.reasons]
        if found:
            blocks[f"c{s.slot}"] = Block(f"c{s.slot}", _idea_rows(f"c{s.slot}", found))
    general = list(entries(None).values())
    note_part = getattr(event, "state_note", "")
    shared = []
    for text in strip.shared:
        owner, body = _owner(text)
        line = (ideas.chunks(note_part)[0] if text == note_part and isinstance(note_part, ideas.Part)
                else ideas.lookup_any(general, text))
        shared.append((body, line, owner))
    econ = [(str(c), c, "") for c in ideas.chunks(strip.econ)] if strip.econ else []
    if shared or econ:                              # boi canh = y chung + kinh te, mot cau
        blocks[CONTEXT] = Block(CONTEXT, _idea_rows("sh", shared) + _idea_rows("ec", econ, len(shared)))
    edge = _edge(verdict)
    if cards == "top":
        top = top_slot(slots)
        blocks = {k: b for k, b in blocks.items() if k == f"c{top}"}
    return GateInput(blocks, edge)
