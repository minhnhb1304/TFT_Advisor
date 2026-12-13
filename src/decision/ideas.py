"""Moi cau ly do mang MA Y (kind) + o trong (slot) - nen cua viec dien dat lai co cong kiem (P0).

`Part` la chuoi chu y HET NHU CU (subclass cua `str`) kem `kind` + `slots`, nen scorer chi can
boc f-string cu: `part("econ_early", f"...", gold=55)`. Chu hien thi khong doi mot byte.
Quy uoc: LUA CHON PHAN LOAI nam trong `kind`; slot chi la ten / so / nhan huong.

`Line` la nhieu y noi bang `sep` (vd " · ", ", "). `ComponentScore` tu ghi cac y vao
`detail["ideas"]` (dict JSON duoc); `lookup(entry, text)` tra mot dong hien thi ve y cua no.
Dong khong tra duoc -> kind `raw`, khoa (khong gui LLM).
decision KHONG import phrasing: file nay thuan, khong biet gi ve LLM.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, Sequence

RAW = "raw"
SEP = " · "
# Slot la chu nguyen van (chep tu du lieu / tu cau khac): khong duoc viet lai.
LOCKED_SLOTS = frozenset({"note", "idea"})
# "Ô 1, Ô 3: <cau>" - tien to dai chung cho cau chi dung o mot phan cac o (viewmodel._shared_reasons).
OWNER_PREFIX = re.compile(r"^(Ô \d+(?:, Ô \d+)*): ")


class Part(str):
    """Mot y: chu hien thi + `kind` + `slots`. Dung nhu `str` o moi cho."""

    kind: str
    slots: dict[str, Any]

    def __new__(cls, kind: str, text: str, slots: dict[str, Any] | None = None) -> "Part":
        self = super().__new__(cls, text)
        self.kind = kind
        self.slots = dict(slots or {})
        return self

    def __getnewargs__(self) -> tuple[Any, ...]:    # copy / pickle
        return self.kind, str(self), self.slots

    @property
    def locked(self) -> bool:
        return self.kind == RAW

    @property
    def locked_slots(self) -> tuple[str, ...]:
        return tuple(k for k in self.slots if k in LOCKED_SLOTS)

    def to_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "text": str(self), "slots": dict(self.slots)}


class Line(str):
    """Nhieu y (Part hoac Line long) noi bang `sep`. `parts` = cac y la, theo thu tu."""

    items: tuple[Any, ...]
    sep: str

    def __new__(cls, items: Sequence[Any], sep: str, text: str | None = None) -> "Line":
        self = super().__new__(cls, sep.join(items) if text is None else text)
        self.items = tuple(items)
        self.sep = sep
        return self

    def __getnewargs__(self) -> tuple[Any, ...]:
        return self.items, self.sep, str(self)

    @property
    def parts(self) -> tuple[Part, ...]:
        return tuple(p for it in self.items for p in (it.parts if isinstance(it, Line) else (it,)))

    @property
    def kinds(self) -> list[str]:
        return [p.kind for p in self.parts]

    def to_dict(self) -> dict[str, Any]:
        return {"text": str(self), "sep": self.sep, "parts": [p.to_dict() for p in self.parts]}


def part(kind: str, text: str, **slots: Any) -> Part:
    return Part(kind, text, slots)


def line(*items: str, sep: str = SEP) -> Line:
    """Noi cac y bang `sep`; chuoi tran thanh y `raw`; bo y rong. Giu cau truc long (moi tang mot `sep`)."""
    return Line([it if isinstance(it, (Part, Line)) else Part(RAW, it) for it in items if it], sep)


def chunks(reason: str) -> list[Line]:
    """Cac y NGUOI CHOI THAY (viewmodel.ideas cat tai " · "): moi y la mot Line, co the nhieu Part."""
    if isinstance(reason, Line) and reason.sep == SEP:
        return [c for it in reason.items for c in chunks(it)]
    if isinstance(reason, Line):
        return [reason]
    return [Line([reason if isinstance(reason, Part) else Part(RAW, reason)], "")] if reason else []


def attach(reason: str, detail: dict[str, Any]) -> dict[str, Any]:
    """`detail` + khoa "ideas" (chi khi `reason` do `part`/`line` tao); khong sua `detail` goc."""
    if isinstance(reason, (Part, Line)):
        return {**detail, "ideas": [c.to_dict() for c in chunks(reason)]}
    return detail


def _revive(item: dict[str, Any]) -> Line:
    parts = [Part(p["kind"], p["text"], p.get("slots")) for p in item["parts"]]
    return Line(parts, item.get("sep", ""), item["text"])


def _index(entry: Any) -> dict[str, Line]:
    """text -> y, tu detail["ideas"] cua moi thanh phan. Y co " · " ben trong cung tra duoc tung manh."""
    out: dict[str, Line] = {}
    for comp in (getattr(entry, "components", None) or {}).values():
        for item in (getattr(comp, "detail", None) or {}).get("ideas", ()):
            idea = _revive(item)
            out.setdefault(str(idea), idea)
            if SEP in idea:
                for piece in str(idea).split(SEP):
                    out.setdefault(piece.strip(), idea)
    return out


def _raw(text: str) -> Line:
    return Line([Part(RAW, text)], "")


def lookup(entry: Any, text: str) -> Line:
    """Dong hien thi cua mot the -> y cua no (khop chu nguyen). Khong thay -> `raw`.

    `text` co the mang tien to "Ô 1, Ô 3: " (dong chung cua dai); tien to bi bo truoc khi tra.
    """
    index = _index(entry)
    found = index.get(OWNER_PREFIX.sub("", text, count=1)) or index.get(text)
    return found if found is not None else _raw(text)


def lookup_any(entries: Iterable[Any], text: str) -> Line:
    """Nhu `lookup` nhung thu lan luot nhieu the (dong chung / dong gop nhieu o)."""
    for entry in entries:
        found = lookup(entry, text)
        if RAW not in found.kinds:
            return found
    return _raw(text)


def lookup_note(advice: Any, text: str) -> Line:
    """Ghi chu doi/chon (RerollAdvice.reason): y cua `text` neu la dung ca cau; khong thi `raw`."""
    reason = getattr(advice, "reason", "")
    return reason if isinstance(reason, Line) and text == reason else _raw(text)
