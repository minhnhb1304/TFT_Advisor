"""Cong kiem tat dinh G1-G8: dau ra cua LLM co trung thanh voi cac y da gui khong? (plan-reason-phrasing.md §Cong kiem)

    check(output, inputs) -> list[Violation]        # rong = qua cong; khong goi mang, khong doc file

Dau ra v4: {"context":{"text","ids"}, "cards":[{"slot":0,"text","ids"}], "edge":{"tail","ids"}} - moi khoi MOT cau
trich MOI id khong khoa dung 1 lan.
G1 luoc do (id la/khoa/lap/thieu, o chung phai noi ro)  G2 so  G3 ten  G4 tieu chi  G5 dau  G6 so sanh (duoi)
G7 tu cam  G8 do dai theo SO TIENG (inputs.Block.max_words / EDGE_WORDS). Truot -> thay the CA KHOI do bang cau mau
(`failed_blocks`), khong sua mot phan.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from ..knowledge import vi_names
from .catalogue import AMBIGUOUS_NAMES, BANNED, CRITERIA, LEVEL_WORDS, NEGATION, NEGATIVE_PHRASES, PLAN_NAMES, spec
from .inputs import CONTEXT, EDGE_WORDS, GateInput, Idea, words

NAME_SLOTS = ("name", "runner", "partner", "trait", "plan")
NUMBER = re.compile(r"\d+\s?[-–]\s?\d+|\d+(?:[.,]\d+)?")
FAST = re.compile(r"Fast\s?\d")
OWNER_WORD = re.compile(r"\bô\b", re.IGNORECASE)      # cau boi canh ghi o nao: "Ô 1, Ô 2"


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


def _read(output: Any, inp: GateInput, out: list[Violation]) -> dict[str, tuple[str, Any]]:
    """Doc luoc do -> {khoi: (text, ids)}; sai luoc do -> G1."""
    sentences: dict[str, tuple[str, Any]] = {}

    def sentence(where: str, item: Any, field: str) -> None:
        if not isinstance(item, dict) or not isinstance(item.get(field), str) or not isinstance(item.get("ids"), list):
            out.append(Violation("G1", where, f"phai la {{{field}, ids}}"))
            return
        sentences[where] = (item[field].strip(), item["ids"])

    if not isinstance(output, dict):
        out.append(Violation("G1", "-", "dau ra khong phai object JSON"))
        return sentences
    for key in output.keys() - {"cards", "edge", "context"}:
        out.append(Violation("G1", "-", f"khoa la: {key}"))
    for item in output.get("cards") or []:
        if not isinstance(item, dict) or f"c{item.get('slot')}" not in inp.blocks:
            out.append(Violation("G1", "-", f"the la: {item!r:.60}"))
            continue
        sentence(f"c{item['slot']}", item, "text")
    if "context" in output:
        sentence(CONTEXT, output["context"], "text")
    return sentences


def _check_sentence(where: str, text: str, ids: list[Any], ideas: dict[str, Idea], sendable: tuple[Idea, ...],
                    max_words: int, out: list[Violation], *, extra_names: set[str] = frozenset(),
                    level: str = "") -> None:
    v = lambda rule, msg: out.append(Violation(rule, where, msg))  # noqa: E731
    if not text:
        v("G1", "cau rong")
    if not ids:
        v("G1", f"cau khong trich id: {text[:40]!r}")
    cited: dict[str, int] = {}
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
    used = [ideas[i] for i in ids if isinstance(i, str) and i in ideas and not ideas[i].locked]
    if used:
        _check_text(where, text, used, max_words, out, extra_names, level)


def _check_text(where: str, text: str, used: list[Idea], max_words: int, out: list[Violation],
                extra_names: set[str], level: str) -> None:
    v = lambda rule, msg: out.append(Violation(rule, where, f"{msg} | {text[:60]}"))  # noqa: E731
    found, clean = scrub(text)
    want_names = set().union(*(names_of(i) for i in used))
    own = " ".join(i.text for i in used)
    if words(text) > max_words:
        v("G8", f"{words(text)} tieng > {max_words}: cat it nhat {words(text) - max_words} tieng, nhung giu moi so va ten")
    prefixes = [i.prefix for i in used if i.prefix]
    if prefixes and not OWNER_WORD.search(clean):
        v("G1", f"y chi dung cho mot so o ({prefixes[0]}) nhung cau khong noi ro o nao")
    have = numbers(text)
    want = set().union(*(numbers(i.text) for i in used)) | set().union(*(numbers(p) for p in prefixes))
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
    sentences = _read(output, inp, out)
    for key, block in inp.blocks.items():
        if not block.sendable:
            if key in sentences:
                out.append(Violation("G1", key, "khoi chi co y khoa, khong duoc viet lai"))
            continue
        if key not in sentences:
            if not any(v.where == key for v in out):
                out.append(Violation("G1", key, "thieu khoi"))
            continue
        text, ids = sentences[key]
        _check_sentence(key, text, ids, {i.id: i for i in block.ideas}, block.sendable, block.max_words, out)
    edge, got = inp.edge, output.get("edge") if isinstance(output, dict) else None
    if edge is None or not edge.sendable:
        if got is not None:
            out.append(Violation("G6", "edge", "duoi cau so sanh khong duoc gui (gan ngang / co y khoa)"))
    elif not isinstance(got, dict) or not isinstance(got.get("tail"), str) or not isinstance(got.get("ids"), list):
        out.append(Violation("G1", "edge", "can {tail, ids}"))
    else:
        head_names = scrub(edge.head)[0]
        _check_sentence("edge", got["tail"].strip(), got["ids"], {i.id: i for i in edge.ideas}, edge.ideas, EDGE_WORDS,
                        out, extra_names=head_names, level=edge.level)
    return out
