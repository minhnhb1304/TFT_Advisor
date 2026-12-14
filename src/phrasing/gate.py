"""Cong kiem tat dinh G1-G8: dau ra cua LLM co trung thanh voi cac y da gui khong? (plan-reason-phrasing.md §Cong kiem)

    check(output, inputs) -> list[Violation]        # rong = qua cong; khong goi mang, khong doc file

Dau ra: {"cards":[{"slot":0,"lines":[{"text","ids"}]}], "shared":{"lines":[..]}, "econ":{..}, "note":{..},
         "edge":{"tail","ids"}}. Moi dong nhac toi da 2 id (O4) - moi id khong khoa dung 1 lan trong khoi.
G1 luoc do (<= max_lines, id la/khoa/lap/thieu)  G2 so  G3 ten  G4 tieu chi  G5 dau  G6 so sanh (duoi)
G7 tu cam  G8 do dai. Truot -> thay the CA KHOI do bang cau mau (`failed_blocks`), khong sua mot phan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from ..knowledge import vi_names
from .catalogue import AMBIGUOUS_NAMES, BANNED, CRITERIA, LEVEL_WORDS, NEGATION, NEGATIVE_PHRASES, PLAN_NAMES, spec
from .inputs import GateInput, Idea

TOP_KEYS = {"shared": "sh", "econ": "ec", "note": "nt"}
NAME_SLOTS = ("name", "runner", "partner", "trait", "plan")
NUMBER = re.compile(r"\d+\s?[-–]\s?\d+|\d+(?:[.,]\d+)?")
FAST = re.compile(r"Fast\s?\d")
MAX_MERGE = 2                  # mot dong gop toi da 2 y (O4 sua 2026-12-14)


@dataclass(frozen=True)
class Violation:
    rule: str          # G1..G8
    where: str         # khoi: c0 / sh / ec / nt / edge / "-"
    detail: str

    def __str__(self) -> str:
        return f"{self.rule} {self.where}: {self.detail}"


def failed_blocks(violations: list[Violation]) -> set[str]:
    return {v.where for v in violations}


@lru_cache(maxsize=1)
def _name_re() -> re.Pattern[str]:
    names = sorted((vi_names.all_names() - AMBIGUOUS_NAMES) | PLAN_NAMES, key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in names) + r")(?!\w)")


def scrub(text: str) -> tuple[set[str], str]:
    """(ten tra duoc theo bang ten, chu da thay ten bang khoang trang) - so/tu cam khong duoc doc trong ten."""
    found: set[str] = set()

    def take(m: re.Match[str]) -> str:
        found.add(m.group(0))
        return " "
    return found, _name_re().sub(take, text)


def numbers(text: str) -> set[str]:
    """Moi so, "," = "."; "Fast 9/8" va so trong ten khong tinh."""
    clean = FAST.sub(" ", scrub(text)[1])
    return {re.sub(r"\s", "", m).replace(",", ".").replace("–", "-") for m in NUMBER.findall(clean)}


def names_of(idea: Idea) -> set[str]:
    found = scrub(idea.text)[0]
    for key in NAME_SLOTS:
        value = idea.slots.get(key)
        if isinstance(value, str) and value and value in idea.text:
            found.add(value)
    return found


def _read(output: Any, inp: GateInput, out: list[Violation]) -> dict[str, list[tuple[str, Any]]]:
    """Doc luoc do -> {khoi: [(text, ids)]}; sai luoc do -> G1."""
    lines: dict[str, list[tuple[str, Any]]] = {}

    def lines_of(where: str, rows: Any) -> None:
        if not isinstance(rows, list) or not all(isinstance(r, dict) and isinstance(r.get("text"), str)
                                                 and isinstance(r.get("ids"), list) for r in rows):
            out.append(Violation("G1", where, "lines phai la [{text, ids}]"))
            return
        lines[where] = [(r["text"].strip(), r["ids"]) for r in rows]

    if not isinstance(output, dict):
        out.append(Violation("G1", "-", "dau ra khong phai object JSON"))
        return lines
    for key in output.keys() - {"cards", "edge", *TOP_KEYS}:
        out.append(Violation("G1", "-", f"khoa la: {key}"))
    for item in output.get("cards") or []:
        if not isinstance(item, dict) or f"c{item.get('slot')}" not in inp.blocks:
            out.append(Violation("G1", "-", f"the la: {item!r:.60}"))
            continue
        lines_of(f"c{item['slot']}", item.get("lines"))
    for name, key in TOP_KEYS.items():
        if name in output:
            lines_of(key, (output[name] or {}).get("lines") if isinstance(output[name], dict) else None)
    return lines


def _check_lines(where: str, rows: list[tuple[str, Any]], ideas: dict[str, Idea], sendable: tuple[Idea, ...],
                 max_lines: int, max_chars: int, out: list[Violation], *, extra_names: set[str] = frozenset(),
                 level: str = "") -> None:
    v = lambda rule, msg: out.append(Violation(rule, where, msg))  # noqa: E731
    if len(rows) > max_lines:
        v("G1", f"{len(rows)} dong > {max_lines}")
    cited: dict[str, int] = {}
    for text, ids in rows:
        if not text:
            v("G1", "dong rong")
        if not ids:
            v("G1", f"dong khong trich id: {text[:40]!r}")
        if len(ids) > MAX_MERGE:
            v("G1", f"dong gop {len(ids)} y > {MAX_MERGE}: {text[:40]!r}")
        for i in ids:
            if not isinstance(i, str) or i not in ideas:
                v("G1", f"id la: {i!r}")
            elif ideas[i].locked:
                v("G1", f"id khoa: {i}")
            else:
                cited[i] = cited.get(i, 0) + 1
    for i in sendable:
        if cited.get(i.id, 0) != 1:
            v("G1", f"{i.id} duoc nhac {cited.get(i.id, 0)} lan (can dung 1)")
    for text, ids in rows:
        used = [ideas[i] for i in ids if isinstance(i, str) and i in ideas and not ideas[i].locked]
        if used:
            _check_line(where, text, used, max_chars, out, extra_names, level)


def _check_line(where: str, text: str, used: list[Idea], max_chars: int, out: list[Violation],
                extra_names: set[str], level: str) -> None:
    v = lambda rule, msg: out.append(Violation(rule, where, f"{msg} | {text[:60]}"))  # noqa: E731
    found, clean = scrub(text)
    want_names = set().union(*(names_of(i) for i in used))
    own = " ".join(i.text for i in used)
    lens = sorted((len(i.text) for i in used), reverse=True)
    # cau mau da dai hon tran thi cho phep ~+15% theo y DAI NHAT; gop 2 y thi cong them nua y ngan hon
    limit = max(max_chars, int(lens[0] * 1.15 + (0.5 * lens[1] if len(lens) > 1 else 0)))
    if len(text) > limit:
        v("G8", f"{len(text)} ky tu > {limit}")
    have, want = numbers(text), set().union(*(numbers(i.text) for i in used))
    if have - want:
        v("G2", f"so khong co trong y: {sorted(have - want)}")
    if want - have:
        v("G2", f"thieu so: {sorted(want - have)}")
    if [n for n in want_names if n not in text]:
        v("G3", f"thieu/sai ten: {sorted(n for n in want_names if n not in text)}")
    if found - want_names - extra_names:
        v("G3", f"ten khong thuoc y: {sorted(found - want_names - extra_names)}")
    allowed = set().union(*(spec(i.kind).criteria for i in used)) | {c for c, p in CRITERIA.items() if p.search(own)}
    stray = [c for c, p in CRITERIA.items() if c not in allowed and p.search(clean)]
    if stray:
        v("G4", f"tu cua tieu chi khong duoc trich: {stray}")
    pols = {spec(i.kind).polarity for i in used}
    if "neg" in pols and not NEGATION.search(clean):
        v("G5", "y am nhung cau khong co tu phu dinh")
    if "neg" not in pols and "pos" in pols and NEGATIVE_PHRASES.search(clean) and not NEGATIVE_PHRASES.search(own):
        v("G5", "y duong nhung cau mang giong tieu cuc")
    for label, pat in BANNED.items():
        if (m := pat.search(clean)) and not pat.search(own):
            v("G7", f"{label}: {m.group(0)!r}")
    if level:
        for other, pat in LEVEL_WORDS.items():
            if other != level and pat.search(clean) and not pat.search(own):
                v("G6", f"tu cua muc '{other}' trong duoi muc '{level}': {pat.search(clean).group(0)!r}")


def check(output: Any, inp: GateInput) -> list[Violation]:
    out: list[Violation] = []
    lines = _read(output, inp, out)
    for key, block in inp.blocks.items():
        if not block.sendable:
            if key in lines:
                out.append(Violation("G1", key, "khoi chi co y khoa, khong duoc viet lai"))
            continue
        if key not in lines:
            out.append(Violation("G1", key, "thieu khoi"))
            continue
        _check_lines(key, lines[key], {i.id: i for i in block.ideas}, block.sendable, block.max_lines,
                     inp.max_line_chars, out)
    edge, got = inp.edge, output.get("edge") if isinstance(output, dict) else None
    if edge is None or not edge.sendable:
        if got is not None:
            out.append(Violation("G6", "edge", "duoi cau so sanh khong duoc gui (gan ngang / co y khoa)"))
    elif not isinstance(got, dict) or not isinstance(got.get("tail"), str) or not isinstance(got.get("ids"), list):
        out.append(Violation("G1", "edge", "can {tail, ids}"))
    else:
        head_names = scrub(edge.head)[0]
        _check_lines("edge", [(got["tail"].strip(), got["ids"])], {i.id: i for i in edge.ideas}, edge.ideas, 1,
                     inp.max_line_chars, out, extra_names=head_names, level=edge.level)
    return out
