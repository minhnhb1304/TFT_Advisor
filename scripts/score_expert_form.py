"""Cham dong thuan chuyen gia tu CSV Google Form (SPEC 12.3).

    python scripts/score_expert_form.py responses.csv
    python scripts/score_expert_form.py responses.csv --mapping local_docs/expert-form/form/mapping-private.csv \
        --tidy-out out/tidy.csv --json-out out/score.json
    python scripts/score_expert_form.py responses.csv --freeze-ok     # CHI sau khi so da dong bang

Doc CSV xuat tu Google Sheets (tieu de tieng Viet; luoi tra loi xuat moi hang mot cot, vd
"... chọn ô nào? [Fast 9]"), ghep voi mapping-private.csv (code, video, stage, the theo thu tu o)
roi tinh, cho tung cau (a | fast9 | fast8 | reroll):

  - chuyen gia vs chuyen gia (tung cap, can >= 2 nguoi tra loi)
  - advisor vs chuyen gia: (a) top cua `rank()`; (b) top cua `rank_by_plan()` theo huong do
  - baseline "chi bang tier" (`config.only("base")`, dong "chi w1" cua ablation) va muc
    TANG THEM so voi bang tier (docs/expert-prior/evaluation-framing.md)

Thong ke: top-1 + Brennan-Prediger S + KTC bootstrap, dung `src.eval.expert_study` (p_e = TB cua
1/k_i, k_i = so the tren man). Luon bao cao ca so man lan so van (cum).

Gioi han phai noi khi bao cao: KTC bootstrap lay lai mau THEO MAN, khong theo van; khi so van
it, KTC thuc te rong hon. Cac man cung van khong doc lap voi nhau.

BAO VE DONG BANG SO: video held-out khong duoc cham truoc khi so dong bang (tuan 12, tu
2026-12-21). Co video held-out (hoac khong co trong split) thi script tu choi chay tru khi co
`--freeze-ok`.

Cau (c) (man co doi loi): 'Nếu được lấy một lõi đã bị đổi đi (ảnh "Ban đầu") thay cho lõi vừa chọn, anh/chị lấy lõi nào?'
- dap an "Không" | "Có: <ten loi>"; ten duoc doi sang apiName qua cot rerolled_names/rerolled_apis cua
mapping. Bao cao RIENG (ti le giu lai loi da bi doi, dong thuan chuyen gia-chuyen gia, S voi
k = 1 + so loi bi doi), khong tron vao S cua (a). Cau (a) doc theo "Ô n" o dau lua chon
("Ô 2 — Tên lõi").

Cau (b) (man co doi loi): 'Với 3 lõi ban đầu (ảnh "Ban đầu", trước khi người chơi đổi), anh/chị đã muốn chọn lõi nào chưa?'
- o tinh theo the BAN DAU (cot initial_apis cua mapping), luu question="b", khong vao thong ke (a).
- "Chưa quyết định" -> slot -1, api "UNDECIDED" trong tidy.
Cau (roll) (checkbox, moi man): 'Anh/chị muốn roll đi lõi nào?' - CSV ghep "Ô 1 — Tên A, Ô 3 — Tên C"
hoac de trong (khong bat buoc): trong ma man do da tra loi (a)/(b) = khong roll (tap rong), man bo qua
(van tuy chon chua lam) = khong ghi. O tinh theo the ban dau. Chi doc vao tidy (RollAnswer), chua thong ke.

Giu y: tieu de moi cau hoi trong form PHAI chua ma man (vd "M07 · 3-2 — Người chơi đã đổi lõi. Với 3 lựa chọn
cuối cùng (ảnh \"Sau khi đổi\"), anh/chị chọn lõi nào?"), vi CSV Google Sheets khong ghi tieu de trang.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Sequence

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.eval.expert_study import (  # noqa: E402
    BOOTSTRAP,
    BOOTSTRAP_SEED,
    ExpertEntry,
    analyze,
    chance_corrected_agreement,
)

QUESTIONS = ("a", "fast9", "fast8", "reroll")
PLAN_OF = {"fast9": "fast9", "fast8": "fast8", "reroll": "reroll"}
DEFAULT_MAPPING = ROOT / "local_docs/expert-form/form/mapping-private.csv"
FREEZE_DATE = "2026-12-21"


# --- chuan hoa chuoi -----------------------------------------------------------


def norm(text: str) -> str:
    """Bo dau, ha chu thuong, gom khoang trang: so khop tieu de khong phu thuoc dau/hoa."""
    t = unicodedata.normalize("NFD", text or "").replace("đ", "d").replace("Đ", "D")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", t.lower()).strip()


def canonical_code(text: str) -> str | None:
    """'m7', 'M07 · 3-2' -> 'M07'. Khong thay ma -> None."""
    m = re.search(r"(?<![A-Za-z0-9])[Mm]\s*(\d{1,3})(?!\d)", text or "")
    return f"M{int(m.group(1)):02d}" if m else None


def classify_header(header: str) -> tuple[str, str] | None:
    """Tieu de cot -> (ma man, cau) voi cau thuoc QUESTIONS hoac 'note'; khong nhan ra -> None."""
    code = canonical_code(header)
    if code is None:
        return None
    h = norm(header)
    row = re.search(r"\[\s*(fast\s*9|fast\s*8|reroll)\s*\]", h)
    if row:
        return code, row.group(1).replace(" ", "")
    if "ghi chu" in h:
        return code, "note"
    if "da bi doi" in h:
        return code, "c"
    if re.search(r"\broll\b", h):
        return code, "roll"
    if "ban dau" in h:
        return code, "b"
    if "o nao" in h or "chon loi nao" in h:
        return code, "a"
    return None


def parse_slot(value: str) -> int | None:
    """'Ô 2' hoac 'Ô 2 — Tên lõi' -> 1 (0-based), chi doc 'Ô n' o dau. Trong / khong khop -> None."""
    m = re.match(r"\s*[ÔôOo]\s*(\d)", value or "")
    if not m:
        return None
    n = int(m.group(1))
    return n - 1 if n >= 1 else None


def parse_roll(value: str) -> tuple[bool, list[int]]:
    """Dap an roll: (hop le, cac o 0-based). 'Không roll lõi nào' -> (True, []). Trong / rac -> (False, [])."""
    v = (value or "").strip()
    if not v:
        return False, []
    if norm(v).startswith("khong"):
        return True, []
    slots = [int(n) - 1 for n in re.findall(r"(?:^|,)\s*[ÔôOo]\s*(\d)", v) if int(n) >= 1]
    return (True, sorted(set(slots))) if slots else (False, [])


def parse_swap(value: str) -> tuple[bool, str | None]:
    """Dap an (c): (hop le, ten loi muon lay lai | None neu 'Không'). Trong -> (False, None)."""
    v = (value or "").strip()
    if not v:
        return False, None
    if norm(v).startswith("khong"):
        return True, None
    m = re.match(r"\s*C[oóÓ]\s*:\s*(.+)$", v, re.I)
    return (True, m.group(1).strip()) if m else (False, None)


# --- doc form ---------------------------------------------------------------------


@dataclass
class Answer:
    respondent: str
    code: str
    question: str          # a | b | fast9 | fast8 | reroll   (b = the ban dau, khong thuoc QUESTIONS)
    slot: int              # 0-based
    note: str = ""


@dataclass
class SwapAnswer:
    """Cau (c): name = ten loi da bi doi muon lay lai; None = 'Không'."""

    respondent: str
    code: str
    name: str | None


@dataclass
class RollAnswer:
    """Cau roll: slots = cac o (0-based, theo the ban dau) muon roll di; rong = khong roll (o de trong)."""

    respondent: str
    code: str
    slots: list[int]


@dataclass
class FormData:
    answers: list[Answer] = field(default_factory=list)
    swaps: list[SwapAnswer] = field(default_factory=list)
    rolls: list[RollAnswer] = field(default_factory=list)
    names: dict[str, str] = field(default_factory=dict)       # respondent -> ten in-game
    warnings: list[str] = field(default_factory=list)


def parse_form(path: Path) -> FormData:
    """CSV Google Sheets -> bang tidy. Cau bo trong = khong tra loi (khong doan ho)."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    data = FormData()
    if not rows:
        return data
    header, body = rows[0], rows[1:]

    cols: dict[int, tuple[str, str]] = {}
    name_col = None
    for i, h in enumerate(header):
        hit = classify_header(h)
        if hit:
            cols[i] = hit
        elif name_col is None and "ten in-game" in norm(h):
            name_col = i
    if not cols:
        data.warnings.append("không nhận ra cột câu hỏi nào (tiêu đề thiếu mã Mxx?)")

    for n, row in enumerate(body, start=1):
        rid = f"R{n:02d}"
        if name_col is not None and name_col < len(row):
            data.names[rid] = row[name_col].strip()
        notes = {cols[i][0]: row[i].strip() for i in cols
                 if cols[i][1] == "note" and i < len(row)}
        for i, (code, q) in cols.items():
            if q == "note" or i >= len(row):
                continue
            if q == "c":
                ok, name = parse_swap(row[i])
                if ok:
                    data.swaps.append(SwapAnswer(rid, code, name))
                elif row[i].strip():
                    data.warnings.append(f"{rid} {code} c: không đọc được '{row[i]}'")
                continue
            if q == "roll":
                if not row[i].strip():  # khong bat buoc: trong = khong roll, neu man da duoc tra loi
                    if any(c == code and cq in ("a", "b") and j < len(row) and row[j].strip()
                           for j, (c, cq) in cols.items()):
                        data.rolls.append(RollAnswer(rid, code, []))
                    continue
                ok, slots = parse_roll(row[i])
                if ok:
                    data.rolls.append(RollAnswer(rid, code, slots))
                elif row[i].strip():
                    data.warnings.append(f"{rid} {code} roll: không đọc được '{row[i]}'")
                continue
            if q == "b" and "chua quyet dinh" in norm(row[i]):  # "Chua quyet dinh": slot -1
                data.answers.append(Answer(rid, code, q, -1, notes.get(code, "")))
                continue
            slot = parse_slot(row[i])
            if slot is None:
                if row[i].strip():
                    data.warnings.append(f"{rid} {code} {q}: không đọc được '{row[i]}'")
                continue
            data.answers.append(Answer(rid, code, q, slot, notes.get(code, "")))
    return data


# --- mapping ------------------------------------------------------------------------


@dataclass
class MapRow:
    code: str
    video: str
    stage: str
    cards: list[str]       # apiName theo thu tu o; "" = o trong
    swap_apis: list[str] = field(default_factory=list)    # loi da bi doi (thu tu o cua offer dau)
    swap_names: list[str] = field(default_factory=list)   # ten VI tuong ung (khop dap an (c))
    initial: list[str] = field(default_factory=list)      # apiName 3 the offer ban dau theo o; "" = o trong


def load_mapping(path: Path) -> dict[str, MapRow]:
    """mapping-private.csv: code, video, stage, card1..cardN (hoac mot cot `cards` ngan bang | ; ,)."""
    out: dict[str, MapRow] = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            r = {norm(k): (v or "").strip() for k, v in row.items() if k}
            code = canonical_code(r.get("code", ""))
            if not code:
                continue
            numbered = sorted((k for k in r if re.fullmatch(r"(card|slot|o)[ _]?\d", k)),
                              key=lambda k: int(k[-1]))
            if numbered:
                cards = [r[k] for k in numbered]
            else:
                cards = [c.strip() for c in re.split(r"[|;]", r.get("cards", ""))] if r.get("cards") else []
            def split(key: str) -> list[str]:
                return [x.strip() for x in r.get(key, "").split("|") if x.strip()]

            # initial_apis giu o trong ("A||C"); thieu cot / de trong -> man khong doi, ban dau = cards
            initial = [x.strip() for x in r["initial_apis"].split("|")] if r.get("initial_apis") else list(cards)
            out[code] = MapRow(code, r.get("video", ""), r.get("stage", ""), cards,
                               split("rerolled_apis"), split("rerolled_names"), initial)
    return out


# --- bao ve dong bang so --------------------------------------------------------------


def video_roles(split_path: Path) -> dict[str, str]:
    split = json.loads(split_path.read_text(encoding="utf-8"))
    return {v["video_id"]: v.get("role", "heldout") for v in split["videos"]}


def freeze_guard(videos: Iterable[str], roles: dict[str, str], freeze_ok: bool) -> list[str]:
    """Tra ve cac video held-out (video la/khong co trong split cung bi coi la held-out).

    Co held-out ma chua `--freeze-ok` thi thoat voi ma 2 TRUOC khi cham bat ky man nao.
    """
    held = sorted({v for v in videos if roles.get(v, "heldout") != "development"})
    if not held:
        return held
    if not freeze_ok:
        raise SystemExit(
            f"TỪ CHỐI: {len(held)} video held-out ({', '.join(held[:5])}"
            f"{'...' if len(held) > 5 else ''}). Held-out chỉ được chấm sau khi số đóng băng "
            f"(tuần 12, từ {FREEZE_DATE}); chạy lại với --freeze-ok nếu đã đến lúc."
        )
    print(f"CẢNH BÁO: đang chấm {len(held)} video held-out (--freeze-ok). "
          f"Chỉ làm khi số đã đóng băng (từ {FREEZE_DATE}); sau đó không chỉnh hệ thống theo kết quả.",
          file=sys.stderr)
    return held


# --- phia advisor -------------------------------------------------------------------


@dataclass
class AdvisorTops:
    """O (0-based) ma advisor chon, moi cau mot o; None = khong xep duoc."""

    general: int | None = None
    fast9: int | None = None
    fast8: int | None = None
    reroll: int | None = None
    tier: int | None = None     # baseline chi bang tier (only base)

    def for_question(self, q: str) -> int | None:
        return self.general if q == "a" else getattr(self, q)


@dataclass
class ScreenTruth:
    code: str
    video: str
    stage: str
    names: list[str]            # apiName theo o (tu mapping), "" = o trong
    tops: AdvisorTops
    swap_apis: list[str] = field(default_factory=list)
    swap_names: list[str] = field(default_factory=list)
    initial: list[str] = field(default_factory=list)

    @property
    def open_slots(self) -> list[int]:
        return [i for i, n in enumerate(self.names) if n]


TopsFn = Callable[[str, list, object], AdvisorTops]    # (video, choices, state) -> AdvisorTops


def slot_of(choices: Sequence, api: str | None) -> int | None:
    if api is None:
        return None
    for c in choices:
        if api in c.api_names:
            return c.slot
    return None


def engine_tops(engine, tier_engine, choices, state) -> AdvisorTops:
    """Cham tren man da gan nhan bang cac ham cua engine - KHONG viet lai logic cham diem."""
    top = engine.rank(choices, state).top
    advice = engine.rank_by_plan(choices, state)
    tier_top = tier_engine.rank(choices, state).top
    return AdvisorTops(
        general=slot_of(choices, top.api_name if top else None),
        fast9=slot_of(choices, advice.top_for("fast9")),
        fast8=slot_of(choices, advice.top_for("fast8")),
        reroll=slot_of(choices, advice.top_for("reroll")),
        tier=slot_of(choices, tier_top.api_name if tier_top else None),
    )


def score_screens(
    mapping: dict[str, MapRow],
    codes: Iterable[str],
    labels_loader: Callable[[str], object],
    tops_fn: TopsFn,
    state_of: Callable,
    warnings: list[str],
) -> dict[str, ScreenTruth]:
    """Voi moi ma man: lay offer cuoi + state tu nhan (nhu eval_plan_advice) roi nho advisor cham."""
    from src.decision.augment_advisor import AugmentChoice

    out: dict[str, ScreenTruth] = {}
    cache: dict[str, object] = {}
    for code in sorted(set(codes)):
        row = mapping.get(code)
        if row is None:
            warnings.append(f"{code}: không có trong mapping, bỏ qua")
            continue
        if row.video not in cache:
            cache[row.video] = labels_loader(row.video)
        labels = cache[row.video]
        held: list[str] = []
        screen = None
        for s in labels.screens:
            if s.stage == row.stage and s.offers:
                screen = s
                break
            if s.picked:
                held.append(s.picked)
        if screen is None:
            warnings.append(f"{code}: không thấy màn {row.video} {row.stage} trong nhãn")
            continue
        slots = screen.offers[-1].cards
        choices = [AugmentChoice(list(slot), slot=i) for i, slot in enumerate(slots) if slot]
        for i, name in enumerate(row.cards):
            if name and (i >= len(slots) or name not in slots[i]):
                warnings.append(f"{code}: mapping ô {i + 1} ({name}) lệch nhãn {slots[i] if i < len(slots) else '-'}")
        tops = tops_fn(row.video, choices, state_of(screen, held))
        out[code] = ScreenTruth(code, row.video, row.stage, list(row.cards), tops,
                                list(row.swap_apis), list(row.swap_names), list(row.initial))
    return out


# --- thong ke -------------------------------------------------------------------------


def _entry(sid: str, truth: ScreenTruth, a: int, b: int, who: str) -> ExpertEntry:
    """Mot man: `a` la phia tham chieu (advisor / chuyen gia 1), `b` la chuyen gia."""
    return ExpertEntry(
        scenario_id=sid,
        candidates=[str(i) for i in truth.open_slots],
        advisor_ranking=[str(a)],
        expert_ranking=[str(b)],
        expert_id=who,
    )


def paired_delta_ci(
    adv: Sequence[ExpertEntry], base: Sequence[ExpertEntry],
    iterations: int = BOOTSTRAP, seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float, float]:
    """S(advisor) - S(tier) tren CUNG cac man, KTC bootstrap ghep cap (lay lai mau theo man)."""
    n = len(adv)
    point = chance_corrected_agreement(adv)[0] - chance_corrected_agreement(base)[0]
    if n < 2:
        return point, 0.0, 0.0
    rng = random.Random(seed)
    stats = []
    for _ in range(iterations):
        idx = [rng.randrange(n) for _ in range(n)]
        stats.append(chance_corrected_agreement([adv[i] for i in idx])[0]
                     - chance_corrected_agreement([base[i] for i in idx])[0])
    stats.sort()
    return point, stats[int(0.025 * (len(stats) - 1))], stats[int(0.975 * (len(stats) - 1))]


def _counts(entries: Sequence[ExpertEntry], videos: dict[str, str]) -> tuple[int, int, int]:
    """(so cau tra loi, so man khac nhau, so van khac nhau)."""
    codes = {e.scenario_id.split(":")[-1] for e in entries}
    return len(entries), len(codes), len({videos[c] for c in codes if c in videos})


def build_advisor_entries(
    form: FormData, truths: dict[str, ScreenTruth], q: str, base: bool
) -> list[ExpertEntry]:
    out = []
    for a in form.answers:
        t = truths.get(a.code)
        if a.question != q or t is None:
            continue
        ref = t.tops.tier if base else t.tops.for_question(q)
        if ref is None or a.slot not in t.open_slots:
            continue
        out.append(_entry(f"{a.respondent}:{a.code}", t, ref, a.slot, a.respondent))
    return out


def build_pair_entries(
    form: FormData, truths: dict[str, ScreenTruth], q: str
) -> dict[tuple[str, str], list[ExpertEntry]]:
    by: dict[tuple[str, str], dict[str, int]] = {}
    for a in form.answers:
        if a.question == q and a.code in truths and a.slot in truths[a.code].open_slots:
            by.setdefault((a.code, a.respondent), {})[q] = a.slot
    people = sorted({r for _, r in by})
    pairs: dict[tuple[str, str], list[ExpertEntry]] = {}
    for i, p in enumerate(people):
        for r in people[i + 1:]:
            ents = [_entry(f"{p}+{r}:{c}", truths[c], by[(c, p)][q], by[(c, r)][q], f"{p}+{r}")
                    for c in sorted(truths) if (c, p) in by and (c, r) in by]
            if ents:
                pairs[(p, r)] = ents
    return pairs


def swap_choice(truth: ScreenTruth, name: str | None) -> str | None:
    """Ten loi trong dap an (c) -> apiName (None = khong lay lai hoac khong khop ten)."""
    if name is None:
        return None
    target = norm(name)
    for api, n in zip(truth.swap_apis, truth.swap_names):
        if norm(n) == target:
            return api
    return None


def score_swaps(form: FormData, truths: dict[str, ScreenTruth], warnings: list[str] | None = None) -> dict:
    """Cau (c), bao cao rieng: ti le giu lai loi da bi doi + dong thuan chuyen gia-chuyen gia (S, k = 1 + so loi bi doi)."""
    videos = {c: t.video for c, t in truths.items()}
    per: dict[str, dict] = {}
    choice: dict[tuple[str, str], str] = {}      # (ma, nguoi) -> apiName giu lai | "none"
    for a in form.swaps:
        t = truths.get(a.code)
        if t is None or not t.swap_apis:
            continue
        api = swap_choice(t, a.name)
        if a.name is not None and api is None:
            if warnings is not None:
                warnings.append(f"{a.respondent} {a.code} c: '{a.name}' không khớp lõi bị đổi nào")
            continue
        choice[(a.code, a.respondent)] = api or "none"
    for (code, _), v in choice.items():
        d = per.setdefault(code, {"n": 0, "kept": 0, "options": truths[code].swap_apis})
        d["n"] += 1
        d["kept"] += v != "none"
    for d in per.values():
        d["rate"] = d["kept"] / d["n"]
    n = sum(d["n"] for d in per.values())
    kept = sum(d["kept"] for d in per.values())
    out: dict = {"per_screen": per, "n_answers": n, "n_screens": len(per),
                 "n_games": len({videos[c] for c in per}), "kept": kept,
                 "keep_rate": kept / n if n else None, "expert_pairs": {}}
    people = sorted({r for _, r in choice})
    pooled: list[ExpertEntry] = []
    for i, p in enumerate(people):
        for r in people[i + 1:]:
            ents = []
            for c in sorted(per):
                if (c, p) in choice and (c, r) in choice:
                    ents.append(ExpertEntry(
                        scenario_id=f"{p}+{r}:{c}", candidates=["none", *truths[c].swap_apis],
                        advisor_ranking=[choice[(c, p)]], expert_ranking=[choice[(c, r)]],
                        expert_id=f"{p}+{r}"))
            if ents:
                rep = analyze(ents)
                out["expert_pairs"][f"{p}-{r}"] = {**rep.to_dict(), "counts": _counts(ents, videos),
                                                   "line": _line(rep, _counts(ents, videos))}
                pooled += ents
    if pooled:
        rep = analyze(pooled)
        out["expert_pooled"] = {**rep.to_dict(), "counts": _counts(pooled, videos),
                                "line": _line(rep, _counts(pooled, videos))}
    return out


def _line(rep, counts: tuple[int, int, int]) -> str:
    n_ans, n_scr, n_games = counts
    return (f"top-1 {rep.top1_agreement:.1%} · S {rep.kappa:.3f} "
            f"[KTC95 {rep.ci_low:.3f} .. {rep.ci_high:.3f}] · "
            f"{n_ans} câu trả lời / {n_scr} màn / {n_games} ván")


def score(form: FormData, truths: dict[str, ScreenTruth]) -> dict:
    """Tinh toan toan bo, tra dict (de in va de ghi JSON)."""
    videos = {c: t.video for c, t in truths.items()}
    respondents = sorted({a.respondent for a in form.answers})
    result: dict = {"n_respondents": len(respondents), "questions": {}}
    for q in QUESTIONS:
        block: dict = {}
        adv = build_advisor_entries(form, truths, q, base=False)
        tier = build_advisor_entries(form, truths, q, base=True)
        if adv:
            rep, rep_tier = analyze(adv), analyze(tier)
            delta, lo, hi = paired_delta_ci(adv, tier) if len(adv) == len(tier) else (0.0, 0.0, 0.0)
            block["advisor_vs_expert"] = {**rep.to_dict(), "counts": _counts(adv, videos),
                                          "text": rep.report(), "line": _line(rep, _counts(adv, videos))}
            block["tier_vs_expert"] = {**rep_tier.to_dict(), "counts": _counts(tier, videos),
                                       "text": rep_tier.report(), "line": _line(rep_tier, _counts(tier, videos))}
            block["gain_over_tier"] = {"delta_s": round(delta, 4), "ci_low": round(lo, 4),
                                       "ci_high": round(hi, 4)}
        pairs = build_pair_entries(form, truths, q)
        block["expert_pairs"] = {}
        for (p, r), ents in pairs.items():
            rep = analyze(ents)
            block["expert_pairs"][f"{p}-{r}"] = {**rep.to_dict(), "counts": _counts(ents, videos),
                                                 "line": _line(rep, _counts(ents, videos))}
        if len(pairs) >= 1:
            pooled = [e for ents in pairs.values() for e in ents]
            rep = analyze(pooled)
            block["expert_pooled"] = {**rep.to_dict(), "counts": _counts(pooled, videos),
                                      "line": _line(rep, _counts(pooled, videos))}
        result["questions"][q] = block
    result["swap"] = score_swaps(form, truths)
    return result


def print_score(result: dict) -> None:
    label = {"a": "(a) Chọn ô nào", "fast9": "(b) Fast 9", "fast8": "(b) Fast 8", "reroll": "(b) Reroll"}
    print(f"Số người trả lời: {result['n_respondents']}")
    for q, block in result["questions"].items():
        print(f"\n== {label[q]} ==")
        if "advisor_vs_expert" not in block and not block["expert_pairs"]:
            print("  chưa có câu trả lời")
            continue
        if "advisor_vs_expert" in block:
            print(f"  advisor vs chuyên gia : {block['advisor_vs_expert']['line']}")
            print(f"  chỉ bảng tier         : {block['tier_vs_expert']['line']}")
            g = block["gain_over_tier"]
            print(f"  tăng thêm so với tier : ΔS {g['delta_s']:+.3f} [KTC95 {g['ci_low']:+.3f} .. {g['ci_high']:+.3f}]")
            print("  " + block["advisor_vs_expert"]["text"].replace("\n", "\n  ").rstrip())
        if block["expert_pairs"]:
            for pair, d in block["expert_pairs"].items():
                print(f"  chuyên gia {pair}      : {d['line']}")
            if len(block["expert_pairs"]) > 1:
                print(f"  chuyên gia (gộp cặp)  : {block['expert_pooled']['line']}")
        else:
            print("  chuyên gia vs chuyên gia: cần ≥ 2 người trả lời")
    print_swap(result["swap"])


def print_swap(sw: dict) -> None:
    print("\n== (c) Lấy lại lõi đã bị đổi (báo cáo riêng, không tính vào S của (a)) ==")
    if not sw["n_answers"]:
        print("  chưa có câu trả lời")
        return
    print(f"  tỉ lệ giữ lại lõi đã bị đổi: {sw['keep_rate']:.1%} "
          f"({sw['kept']}/{sw['n_answers']} câu trả lời / {sw['n_screens']} màn / {sw['n_games']} ván)")
    for code, d in sorted(sw["per_screen"].items()):
        print(f"    {code}: {d['kept']}/{d['n']} giữ lại ({d['rate']:.0%}); lõi bị đổi: {', '.join(d['options'])}")
    for pair, d in sw["expert_pairs"].items():
        print(f"  chuyên gia {pair}: {d['line']}")
    if len(sw["expert_pairs"]) > 1:
        print(f"  chuyên gia (gộp cặp): {sw['expert_pooled']['line']}")
    elif not sw["expert_pairs"]:
        print("  chuyên gia vs chuyên gia: cần ≥ 2 người trả lời")


def write_tidy(form: FormData, truths: dict[str, ScreenTruth], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["respondent", "code", "question", "slot", "api", "note"])
        for a in form.answers:
            t = truths.get(a.code)
            names = t.initial if t and a.question == "b" and t.initial else (t.names if t else [])
            api = "UNDECIDED" if a.slot < 0 else names[a.slot] if a.slot < len(names) else ""
            w.writerow([a.respondent, a.code, a.question, a.slot, api, a.note])
        for r in form.rolls:   # roll: mot dong moi o roll di (api theo the ban dau); 'khong roll' = 1 dong slot/api rong
            t = truths.get(r.code)
            names = (t.initial or t.names) if t else []
            if not r.slots:
                w.writerow([r.respondent, r.code, "roll", "", "", ""])
            for s in r.slots:
                w.writerow([r.respondent, r.code, "roll", s, names[s] if s < len(names) else "", ""])
        for a in form.swaps:   # cau (c): api = loi da bi doi muon lay lai (giu_lai), de trong = khong
            t = truths.get(a.code)
            api = swap_choice(t, a.name) if t else None
            w.writerow([a.respondent, a.code, "c", "", api or "", ""])


# --- chay that --------------------------------------------------------------------------


def make_real_tops_fn(split_path: Path) -> TopsFn:
    from src.decision.advisor import Advisor
    from src.decision.augment_advisor import AugmentAdvisor
    from src.utils.settings import Settings
    from eval_plan_advice import data_patch

    base_settings = Settings.load()
    cache: dict[str | None, tuple] = {}

    def fn(video, choices, state):
        patch = data_patch(split_path, video)
        if patch not in cache:
            engine = Advisor(settings=base_settings.for_patch(patch)).augment_advisor
            tier = AugmentAdvisor(engine.features, engine.stats, engine.config.only("base"))
            cache[patch] = (engine, tier)
        return engine_tops(*cache[patch], choices, state)

    return fn


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", help="CSV xuất từ Google Sheets")
    ap.add_argument("--mapping", default=str(DEFAULT_MAPPING))
    ap.add_argument("--split", default=str(ROOT / "data/eval/split.json"))
    ap.add_argument("--labels-dir", default=str(ROOT / "data/eval/playtest"))
    ap.add_argument("--tidy-out", help="ghi bảng tidy ra CSV")
    ap.add_argument("--json-out", help="ghi kết quả ra JSON")
    ap.add_argument("--freeze-ok", action="store_true",
                    help="cho phép chấm video held-out (chỉ sau khi số đóng băng)")
    args = ap.parse_args(argv)

    from eval_plan_advice import state_of
    from src.eval.playtest_labels import load

    form = parse_form(Path(args.csv))
    mapping = load_mapping(Path(args.mapping))
    codes = {a.code for a in form.answers} | {a.code for a in form.swaps} | {a.code for a in form.rolls}
    split = Path(args.split)
    freeze_guard([mapping[c].video for c in codes if c in mapping], video_roles(split), args.freeze_ok)

    warnings = list(form.warnings)
    truths = score_screens(
        mapping, codes, lambda v: load(Path(args.labels_dir) / f"{v}.json"),
        make_real_tops_fn(split), state_of, warnings,
    )
    for w in warnings:
        print(f"cảnh báo: {w}", file=sys.stderr)
    result = score(form, truths)
    print_score(result)
    if args.tidy_out:
        write_tidy(form, truths, Path(args.tidy_out))
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
