"""Bien `AdviceReady` thanh du lieu de VE - thuan Python, khong Qt (moc M1b).

Tach ra vi hai ly do:
  - test duoc cach hien thi ma khong can dung cua so;
  - vo chi con viec do du lieu vao widget, khong tu tinh lai gi.

Hai quy tac trinh bay nam o day, khong nam trong widget:
  1. Cot xep theo O TREN MAN GAME, khong theo thu hang. Thu hang the hien bang
     thanh diem va vien vang - mat nhin tu game sang panel la khop.
  2. Cau ly do xuat hien o CA BA the bi gom len dai trang thai. Lap ba lan mot
     cau khong them thong tin, chi lam loang cai dang thuc su chi phoi.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import Any, Callable, Sequence

from ..decision.ideas import OWNER_PREFIX, line as idea_line
from ..decision.margin import with_subject
from ..knowledge import vi_names
from .bands import CLOSE, Band, is_clear_lead, thresholds

MAX_REASONS = 3
LOW_CONFIDENCE = 0.75


@dataclass
class SlotVM:
    """Mot cot the."""

    slot: int
    name: str
    api_name: str = ""
    tier: str = ""
    rarity: int | None = None
    score: float | None = None
    rank: int | None = None
    reasons: list[str] = field(default_factory=list)
    reroll: str = "unknown"          # available | used | unknown
    recommended: bool = False
    unread: bool = False
    ambiguous: bool = False
    low_confidence: bool = False
    raw_text: str = ""

    @property
    def score_text(self) -> str:
        return f"{self.score:.2f}" if self.score is not None else "—"


@dataclass
class VerdictVM:
    """Dai ket luan: dong tu truoc, chenh lech sau."""

    action: str = ""                 # CHỌN | ĐỔI
    slot: int | None = None
    name: str = ""
    delta: float | None = None       # CHON: hon lua chon ke; DOI: loi ky vong khi doi
    note: str = ""
    edge: str = ""                   # chenh lech do tach ve thanh phan (A2)
    # CLOSE khi the dau khong vuot ro the ke (top1 - top2 < close); None = vuot ro / khong co so.
    # Live chi noi bat the khi band la None (docs/ui-overhaul/shared-semantics.md).
    band: Band | None = None
    # Hai o dung dau khi CLOSE (tang dan theo o) - de cau "Sat nut: o X ≈ o Y" khong phai doan.
    close_slots: tuple[int, int] | None = None

    @property
    def headline(self) -> str:
        if not self.action:
            return "chưa có khuyến nghị"
        where = f" Ô {self.slot + 1}" if self.slot is not None else ""
        return f"{self.action}{where} · {self.name}" if self.name else f"{self.action}{where}"

    @property
    def delta_text(self) -> str:
        """Muc chenh bang CHU (khong so diem - so chi o cot Diem / tab Chi tiet)."""
        if self.delta is None:
            return ""
        if self.action == "ĐỔI":         # `expected_gain` cua chinh sach, khong phai chenh lech xep hang
            if abs(self.delta) < 0.01:
                # Doi o kem nhat khi gan nhu mien phi: loi nho nhung khong am (dominance-theorem.md).
                return "đổi gần như không mất gì"
            return "đổi có lợi" if self.delta > 0 else "đổi bị thiệt"
        if self.delta < 0:
            return "kém hơn"
        t = thresholds()
        return "sát nút" if self.delta < t.close else ("hơn rõ" if self.delta < t.far else "hơn hẳn")


def compact_verdict(verdict: VerdictVM) -> str:
    """Mot dong ket luan cho che do gon: khong so chenh lech; sat nut thi noi hai o."""
    if not verdict.action:
        return ""
    if verdict.action == "CHỌN" and verdict.band is not None and verdict.close_slots:
        a, b = verdict.close_slots
        return f"{verdict.band.label}: ô {a + 1} {verdict.band.mark} ô {b + 1}"
    return verdict.headline


@dataclass
class StripVM:
    """Dai trang thai tran dau."""

    stage: str = "?"
    level: str = "?"
    xp: str = "?"
    gold: str = "?"
    hp: str = "?"
    streak: str = "?"
    rerolls_left: int | None = None
    unknown: list[str] = field(default_factory=list)   # chua doc lan nao -> hien "?"
    stale: list[str] = field(default_factory=list)     # so truoc man chon loi (man che HUD)
    econ: str = ""
    shared: list[str] = field(default_factory=list)     # cau ly do chung cua ca ba the
    sources: list[str] = field(default_factory=list)    # xuat xu bang diem - noi MOT lan
    warnings: list[str] = field(default_factory=list)
    held: list[str] = field(default_factory=list)       # apiName loi da chon (dai icon)

    @property
    def hud_warnings(self) -> list[str]:
        out = []
        if self.unknown:
            out.append("số chưa đọc được: " + ", ".join(self.unknown))
        if self.stale:
            out.append("số trước màn chọn lõi: " + ", ".join(self.stale))
        return out

    @property
    def line(self) -> str:
        return (f"{self.stage}  ·  Cấp {self.level} ({self.xp} kinh nghiệm)  ·  {self.gold} vàng  "
                f"·  Máu {self.hp}  ·  chuỗi {self.streak}")


@dataclass
class PlanLineVM:
    """Mot dong "<huong> -> <loi>" (directional). Nhieu huong cung loi da gop san."""

    label: str
    plans: list[str]
    api_name: str
    name: str
    token: str = ""                  # chip ngan cua huong dau (F9/F8/R), tu config huong
    tokens: list[str] = field(default_factory=list)   # moi huong mot token, cung thu tu `plans`
    slot: int | None = None
    kind: str = ""                   # eco | combat | "" - cai gia: full bai hay full form
    warnings: list[str] = field(default_factory=list)

    @property
    def cost(self) -> str:
        return {"eco": "cần nâng sao đội hình mới mạnh", "combat": "đủ đội hình là mạnh"}.get(self.kind, "")


@dataclass(frozen=True)
class CardLabelVM:
    """Nhan huong tren MOT the (Fast8/9 / Reroll), theo ban chat loi - xem `CardLabel` o decision."""

    slot: int
    group: str                       # khoa nhom = khoa mau (theme.PLAN_COLORS)
    text: str                        # viet du chu, khong dung token ngan


@dataclass(frozen=True)
class ChipVM:
    """Chip co dinh duoi mot the: chu bac + token huong. Khong bao gio bia bac."""

    slot: int
    tier: str = ""
    plans: tuple[str, ...] = ()      # khoa nhom nhan - de to mau
    tokens: tuple[str, ...] = ()     # Fast8/9 / Reroll, cung thu tu `plans`
    mark: "PlanMarkVM | None" = None  # dau huong (`▸F9 F8`) - chi khi dang o Moi huong

    @property
    def text(self) -> str:
        parts = (self.tier, " ".join(self.tokens), self.mark.text if self.mark else "")
        return " · ".join(part for part in parts if part)


def compact_chips(slots: Sequence[SlotVM], cards: Sequence[CardLabelVM],
                  marks: Sequence["PlanMarkVM"] = ()) -> list[ChipVM]:
    """<= 1 chip moi the: chu bac + nhan ban chat + dau huong."""
    by_slot: dict[int, dict[str, str]] = {}
    for card in cards:
        if card.text:
            by_slot.setdefault(card.slot, {}).setdefault(card.group, card.text)
    mark_of = {m.slot: m for m in marks}
    chips: list[ChipVM] = []
    for slot in slots:
        found = by_slot.get(slot.slot, {})
        tier = (slot.tier or "").strip().upper()
        mark = mark_of.get(slot.slot)
        if tier or found or mark:
            chips.append(ChipVM(slot.slot, tier, tuple(found), tuple(found.values()), mark))
    return chips


def build_card_labels(event: Any) -> list[CardLabelVM]:
    """Nhan huong tren the tu `bundle.plans.cards` (luat theo ban chat loi). Chi the doc duoc o co nhan."""
    plans = getattr(getattr(event, "bundle", None), "plans", None)
    slots = {a: c.slot for c in getattr(event, "cards", []) for a in c.api_names}
    return [CardLabelVM(slots[card.entry.api_name], card.group, card.label)
            for card in getattr(plans, "cards", None) or [] if card.entry.api_name in slots]


# Huong co dau tren the (docs/directional-augment/plan-selector.md).
MARK_PLANS = ("fast9", "fast8", "reroll")
ALL_PLANS = "Mọi hướng"
MARK = "▸"
# Chip panel "theo hướng đi" ghi du ten huong (khop chip `Fast8/9` tren the); cho khac giu token ngan.
PANEL_NAMES = {"fast9": "Fast 9", "fast8": "Fast 8", "reroll": "Reroll"}
# Nut chon huong (replay + live) (docs/directional-augment/plan-selector.md): None = Moi huong (mac dinh, D2).
PLAN_CHOICES = ((None, "Mọi hướng", "Mỗi thẻ ghi hướng nào chọn nó"),
                ("fast9", "F9", "Fast 9: viền và điểm theo hướng Fast 9"),
                ("fast8", "F8", "Fast 8: viền và điểm theo hướng Fast 8"),
                ("reroll", "R", "Reroll: viền và điểm theo hướng Reroll"))


@dataclass(frozen=True)
class PlanMarkVM:
    """Dau huong tren MOT the: cac huong co the nay dung dau (`▸F9 F8`); ca ba huong cung the -> `▸Mọi hướng`.

    Khac nhan ban chat (`CardLabelVM`, chip nen dac ghi du chu): dau la token co mui ten tren nen toi.
    """

    slot: int
    plans: tuple[str, ...]           # khoa huong, theo thu tu MARK_PLANS - de to mau
    tokens: tuple[str, ...]          # F9 / F8 / R, cung thu tu `plans`
    agree: bool = False

    @property
    def text(self) -> str:
        return MARK + (ALL_PLANS if self.agree else " ".join(self.tokens))


def plan_marks(event: Any) -> list[PlanMarkVM]:
    """O nao dung dau huong nao (top cua `rankings[huong]`, chinh la cac dong theo huong). Thuan, test duoc."""
    by_slot: dict[int, dict[str, str]] = {}
    for line in build_plans(event):
        if line.slot is None:
            continue
        for key, token in zip(line.plans, line.tokens):
            if key in MARK_PLANS:
                by_slot.setdefault(line.slot, {})[key] = token
    agree = len(by_slot) == 1 and set(next(iter(by_slot.values()))) == set(MARK_PLANS)
    out: list[PlanMarkVM] = []
    for slot in sorted(by_slot):
        keys = tuple(k for k in MARK_PLANS if k in by_slot[slot])
        out.append(PlanMarkVM(slot, keys, tuple(by_slot[slot][k] for k in keys), agree))
    return out


def apply_plan(slots: Sequence[SlotVM], verdict: VerdictVM, event: Any,
               plan_key: str | None) -> tuple[list[SlotVM], VerdictVM]:
    """Cot + ket luan theo huong NGUOI CHOI chon tren thanh chon huong (None = Moi huong: giu nguyen).

    Ca hai loi khuyen deu theo huong do: CHON = the dung dau `rankings[plan_key]` (dai chenh = top1 - top2 cua
    huong), DOI/CHON = `bundle.reroll_by_plan[plan_key]` (o va ky vong cua pool cham theo diem huong, quyet
    dinh 2026-12-16). Bundle khong co khuyen nghi theo huong thi giu hanh dong DOI/CHON cua xep hang chung.
    Khong bao gio doan huong.
    """
    if plan_key is None:
        return list(slots), verdict
    from .detail import plan_sentence      # tranh vong import luc nap module
    from .review import _plan_tag, _ranking
    bundle = getattr(event, "bundle", None)
    ranking, used = _ranking(bundle, plan_key)
    if used is None:                       # khong co xep hang theo huong nay -> giu xep hang chung
        return list(slots), verdict
    out = with_plan_reasons(with_plan_totals(slots, event, plan_key), ranking)
    top = getattr(ranking, "top", None)
    best = next((s for s in out if top is not None and s.api_name == top.api_name), None)
    edge = plan_sentence(ranking, True, _plan_tag(bundle, used).strip("()"), PANEL_NAMES.get(used, ""))
    advice = (getattr(bundle, "reroll_by_plan", None) or {}).get(used)
    rerolls = advice.action == "REROLL" if advice is not None else verdict.action != "CHỌN"
    note = str(advice.reason or "") if advice is not None else verdict.note
    if rerolls:
        # DOI: "vi sao" phai noi ve xep hang CUA HUONG DANG CHON (khong phai bang chung): ghi ten the dung
        # dau huong vi o tieu de la o se doi.
        if best is not None and edge:
            edge = with_subject(best.name, edge)
        edge = edge if best is not None else verdict.edge
        if advice is None:                 # khong co khuyen nghi theo huong: giu nguyen o/loi cua xep hang chung
            return out, replace(verdict, edge=edge)
        target = next((s for s in out if s.slot == advice.target_slot), None)
        out = [replace(s, recommended=s.slot == advice.target_slot) for s in out]
        return out, replace(verdict, action="ĐỔI", slot=advice.target_slot, name=target.name if target else "",
                            delta=float(advice.expected_gain), note=note, edge=edge, **_plan_band(out, best))
    if best is None:
        return out, verdict
    scores = sorted((s.score for s in out if s.score is not None), reverse=True)
    delta = scores[0] - scores[1] if len(scores) >= 2 else None
    out = [replace(s, recommended=s.slot == best.slot) for s in out]
    return out, replace(verdict, action="CHỌN", slot=best.slot, name=best.name, delta=delta, note=note,
                        edge=edge, **_plan_band(out, best))


def _plan_band(slots: Sequence[SlotVM], best: SlotVM | None) -> dict[str, Any]:
    """band/close_slots cua huong: top1 - top2 theo `score` cua cot (rong khi < 2 o co diem hoac khong co `best`)."""
    scored = [s for s in slots if s.score is not None]
    if best is None or len(scored) < 2:
        return {"band": None, "close_slots": None}
    ranked = sorted(scored, key=lambda s: -s.score)
    if is_clear_lead(ranked[0].score - ranked[1].score):
        return {"band": None, "close_slots": None}
    runner = max((s for s in scored if s.slot != best.slot), key=lambda s: s.score)
    return {"band": CLOSE, "close_slots": tuple(sorted((best.slot, runner.slot)))}


def build_plans(event: Any) -> list[PlanLineVM]:
    """Cac dong theo huong tu `bundle.plans`. Ten lay theo CHU TREN THE nhu cot."""
    bundle = getattr(event, "bundle", None)
    plans = getattr(bundle, "plans", None)
    titles = {a: c for c in getattr(event, "cards", []) for a in c.api_names}
    out: list[PlanLineVM] = []
    for line in getattr(plans, "lines", None) or []:
        api = line.entry.api_name
        card = titles.get(api)
        detail = line.plan_fit.detail or {}
        eco, power = bool(detail.get("eco")), bool(detail.get("power"))
        out.append(PlanLineVM(
            label=line.label,
            plans=[p.key for p in line.plans],
            api_name=api,
            name=(card.title if card and card.title else vi_names.augment(api, line.entry.name)),
            token=line.plans[0].token if line.plans else "",
            tokens=[p.token for p in line.plans],
            slot=card.slot if card else None,
            kind="eco" if eco and not power else ("combat" if power and not eco else ""),
            warnings=list(line.warnings),
        ))
    return out


def build_view(
    event: Any, rarity_of: Callable[[str], int | None] | None = None
) -> tuple[StripVM, VerdictVM, list[SlotVM]]:
    """`AdviceReady` -> (dai trang thai, dai ket luan, ba cot)."""
    bundle = getattr(event, "bundle", None)
    ranking = getattr(bundle, "ranking", None)
    entries = {e.api_name: e for e in getattr(ranking, "entries", [])}

    slots = _slots(event, entries, rarity_of)
    shared, drop = _shared_reasons(slots)
    for s in slots:
        s.reasons = [r for r in s.reasons if r not in drop][:MAX_REASONS]

    verdict = _verdict(bundle, slots, ranking)
    for s in slots:
        s.recommended = verdict.slot is not None and s.slot == verdict.slot
    strip = _strip(event, bundle, shared)
    strip.sources = _sources(ranking)
    return strip, verdict, slots


def _sources(ranking) -> list[str]:
    """Xuat xu cua bang diem - giong het nhau tren moi the, nen noi MOT lan.

    Truoc khi tach ra, menh de nay nam trong chinh `reason` cua thanh phan
    `base` va lap nguyen van tren tung cot: 10/33 o tren nhan playtest. Bo
    han thi khong duoc - no la rao chan giua "y kien" va "so do".
    """
    out: list[str] = []
    for entry in getattr(ranking, "entries", []) or []:
        comp = entry.components.get("base")
        text = str((comp.detail or {}).get("caveat") or "") if comp else ""
        if text and text not in out:
            out.append(text)
    return out


def _slots(event, entries, rarity_of) -> list[SlotVM]:
    out: list[SlotVM] = []
    for card in getattr(event, "cards", []):
        api = card.api_names[0] if card.api_names else ""
        entry = entries.get(api)
        vm = SlotVM(
            slot=card.slot,
            # Ten tren the (tieng client) truoc: `entry.name` la ten CDragon en_us,
            # lech voi chu nguoi choi dang nhin.
            name=card.title or (vi_names.augment(api, entry.name) if entry else "") or "chưa đọc được",
            api_name=api,
            unread=not card.api_names,
            ambiguous=len(card.api_names) > 1,
            low_confidence=bool(card.api_names) and card.confidence < LOW_CONFIDENCE,
            raw_text=card.reason if not card.api_names else "",
            rarity=rarity_of(api) if rarity_of and api else None,
            reroll=_reroll_state(event, card.slot),
        )
        if entry is not None:
            vm.score = entry.total
            vm.tier = str((entry.components.get("base").detail or {}).get("tier") or "") \
                if entry.components.get("base") else ""
            vm.reasons = ideas(entry.reasons)
        out.append(vm)
    # Hang tinh trong CAC O, khong trong `ranking`: the doc ra hai ung vien
    # (Nidalee/Sivir) them mot dong vao ranking va day o cuoi thanh "#4".
    for vm in out:
        if vm.score is not None:
            vm.rank = 1 + sum(1 for o in out if o.score is not None and o.score > vm.score)
    return sorted(out, key=lambda s: s.slot)


def ideas(reasons: Sequence[str]) -> list[str]:
    """Moi y mot dong: mot `reason` co the gop hai y bang " · " (vd tộc/hệ · sát thương).
    Tach ra de gioi han MAX_REASONS dem theo Y, khong theo thanh phan; bo y trung."""
    out: list[str] = []
    for reason in reasons:
        for idea in str(reason).split(" · "):
            idea = idea.strip()
            if idea and idea not in out:
                out.append(idea)
    return out


SLOW_LEVEL = re.compile(r"chậm \d+ cấp")


# Thanh phan noi "hop / khong hop huong" - dung dau cot khi da chon huong. Khong hop truoc.
PLAN_IDEA_KEYS = ("off_plan", "core_fit", "plan_fit")


def plan_ideas(entry: Any) -> list[str]:
    """Y theo huong cua MOT the: lech huong / lech sat thuong truoc, roi hop huong, roi trang bi chu luc."""
    comps = getattr(entry, "components", None) or {}
    first: list[str] = []
    rest: list[str] = []
    for key in PLAN_IDEA_KEYS:
        comp = comps.get(key)
        # plan_fit trung tinh van co the noi "huong nay uu tien loai kia" - y co ich cho the kem.
        if comp is None or not comp.reason or (comp.is_neutral and key != "plan_fit"):
            continue
        bad = key == "off_plan" or bool((comp.detail or {}).get("off_damage"))
        (first if bad else rest).append(comp.reason)
    # core_fit thuong (cho manh con thieu) dung sau plan_fit: plan_fit noi ve loai loi truoc.
    rest.sort(key=lambda r: r.startswith("Hợp ") and ": cho " in r)
    out = ideas(first + rest)
    if first:
        # Da "Khong hop" thi bo cau "Hop <huong>: ..." cung the, tranh noi nguoc nhau.
        out = [i for i in out if not i.startswith("Hợp ")]
    return out


def _without_pace(reasons: Sequence[str], entry: Any) -> list[str]:
    """Huong Reroll: cau tempo chung co "dang cham N cap" -> doi bang cau tempo khong chua y cham cap."""
    comp = (getattr(entry, "components", None) or {}).get("tempo_fit")
    general = str((comp.detail or {}).get("general_reason") or "") if comp is not None else ""
    if not general:
        return list(reasons)
    return [comp.reason if str(r).strip() == general else r for r in reasons]


def plan_strip(strip: StripVM, plan_key: str | None) -> StripVM:
    """Huong Reroll giu cap thap co y: bo cau trang thai "Vi chậm N cấp, ..." khoi dai trang thai."""
    if plan_key != "reroll":
        return strip
    return replace(strip, shared=[t for t in strip.shared if not SLOW_LEVEL.search(str(t))])


def without_strip_scarce(slots: Sequence[SlotVM], strip: StripVM) -> list[SlotVM]:
    """Y da len dai chung chi hien MOT cho, khong lap lai o cot huong (nguoi dung 2026-12-17, D1; tong quat hoa).

    `with_plan_reasons` dua lai cac y (vd econ_scarce_42) vao cot du chung da len dai. So voi dai DANG HIEN
    (sau `plan_strip`): dong tran -> bo o moi cot; dong "Ô 1, Ô 3: ..." -> chi bo o cac o do. So khop ca
    y tran lan y co tien to "Ô …: ". Chi bo y TRUNG HET cau, giu MAX_REASONS o cho khac.
    """
    owners_of: dict[str, set[int] | None] = {}       # y -> cac o (None = moi o)
    for text in strip.shared:
        text = str(text)
        found = OWNER_PREFIX.match(text)
        body = text[found.end():] if found else text
        if not found:
            owners_of[body] = None
        elif owners_of.get(body, set()) is not None:
            owners_of[body] = owners_of.get(body, set()) | {int(n) - 1 for n in re.findall(r"\d+", found.group(1))}
    if not owners_of:
        return list(slots)

    def kept(slot: SlotVM, reason: str) -> bool:
        owners = owners_of.get(reason, False)
        return owners is False or (owners is not None and slot.slot not in owners)

    return [replace(s, reasons=[r for r in s.reasons if kept(s, r)]) for s in slots]


NOTE_PREFIX = re.compile(r"^(?:Đổi|Chọn) ô (\d+) \([^)]*\): ")


def note_under_headline(verdict: VerdictVM) -> str:
    """Ghi chu doi/chon khi tieu de "ĐỔI Ô N · Tên" nam ngay tren (nguoi dung 2026-12-17, D2): bo tien to
    "Đổi ô N (Tên): " cung o, viet hoa chu dau. Noi khac (ghi chu dung mot minh) giu nguyen `verdict.note`."""
    note = verdict.note or ""
    found = NOTE_PREFIX.match(note)
    if not found or verdict.slot is None or int(found.group(1)) != verdict.slot + 1:
        return note
    rest = note[found.end():]
    return rest[:1].upper() + rest[1:]


def with_plan_reasons(slots: Sequence[SlotVM], ranking: Any) -> list[SlotVM]:
    """Cot theo huong dang chon: y dau noi vi sao the HOP / KHONG HOP huong, roi toi y chung.

    Chi doi chu; diem, hang, o goi y khong doi. Van cat MAX_REASONS y.
    """
    entries = {e.api_name: e for e in getattr(ranking, "entries", None) or []}
    out: list[SlotVM] = []
    for s in slots:
        entry = entries.get(s.api_name)
        lead = plan_ideas(entry) if entry is not None else []
        if not lead:
            out.append(s)
            continue
        merged = ideas([*lead, *_without_pace(s.reasons, entry)])[:MAX_REASONS]
        out.append(replace(s, reasons=merged))
    return out


def with_plan_totals(slots: Sequence[SlotVM], event: Any, plan_key: str | None) -> list[SlotVM]:
    """Diem + hang cua cot theo CUNG Ranking voi bong bong (huong `plan_key`, khong co thi xep hang chung).

    `build_view` chi biet xep hang chung (diem goc); bong bong so sanh tren tong da cong delta huong.
    Cot phai hien dung so do, neu khong nguoi xem thay chenh 0,05 o cot ma bong bong noi -0,01.
    Khong dong den engine hay o duoc goi y; chi doi so hien cua replay (live khong goi ham nay).
    """
    from .review import _ranking          # tranh vong import luc nap module
    ranking, _ = _ranking(getattr(event, "bundle", None), plan_key)
    totals = {e.api_name: e.total for e in getattr(ranking, "entries", None) or []}
    out = [replace(s, score=totals[s.api_name]) if s.api_name in totals else s for s in slots]
    for vm in out:
        if vm.score is not None:
            vm.rank = 1 + sum(1 for o in out if o.score is not None and o.score > vm.score)
    return out


def _reroll_state(event, slot: int) -> str:
    available = getattr(getattr(event, "rerolls", None), "available", ())
    if slot >= len(available) or available[slot] is None:
        return "unknown"
    return "available" if available[slot] else "used"


def _shared_reasons(slots: Sequence[SlotVM]) -> tuple[list[str], set[str]]:
    """Cau dung cho TU HAI O TRO LEN - gom len dai trang thai.

    Nguong la HAI, khong phai "tat ca ba". Luat cu chi gom khi ca ba o deu co
    cau do, ma dang lap thuong gap nhat lai la HAI the cung bac ("Bac B theo
    bang tier") - no lot luoi va nguoi choi doc lai nguyen doan. Do duoc o
    buoc A3 tren nhan playtest: 30/66 o mang cau trung.

    Cau dung cho mot phan phai NOI RO O NAO. Khong noi thi dai trang thai
    dang phat bieu mot dieu sai ve o con lai - do la mot loi nang hon lap.

    Tra ve (dong hien tren dai, tap cau phai cat khoi cac cot).
    """
    scored = [s for s in slots if s.score is not None]
    if len(scored) < 2:
        return [], set()

    owners: dict[str, list[int]] = {}
    for s in scored:
        for reason in s.reasons:
            owners.setdefault(reason, []).append(s.slot)

    lines: list[str] = []
    drop: set[str] = set()
    for reason in (r for s in scored for r in s.reasons):    # giu thu tu xuat hien
        if reason in drop or len(owners[reason]) < 2:
            continue
        drop.add(reason)
        if len(owners[reason]) == len(scored):
            lines.append(reason)
        else:
            where = ", ".join(f"Ô {i + 1}" for i in owners[reason])
            lines.append(f"{where}: {reason}")
    return lines, drop


def _verdict(bundle, slots: Sequence[SlotVM], ranking=None) -> VerdictVM:
    advice = getattr(bundle, "reroll", None)
    # Hoa diem: giu thu tu cua `ranking` (cau so sanh lay #1/#2 tu do), tranh "X gan ngang X".
    order = {e.api_name: i for i, e in enumerate(getattr(ranking, "entries", None) or [])}
    ranked = sorted((s for s in slots if s.score is not None),
                    key=lambda s: (-s.score, order.get(s.api_name, len(order))))
    delta = (ranked[0].score - ranked[1].score) if len(ranked) >= 2 else None
    band = CLOSE if delta is not None and not is_clear_lead(delta) else None
    close_slots = tuple(sorted((ranked[0].slot, ranked[1].slot))) if band is not None else None
    # Cau nay noi ve XEP HANG, khong noi ve hanh dong - nen no dung ca khi
    # khuyen nghi la DOI.
    from .detail import plan_sentence      # tranh vong import luc nap module
    edge = plan_sentence(ranking, False) if ranking is not None else ""

    if advice is None:
        if not ranked:
            return VerdictVM()
        best = ranked[0]
        return VerdictVM("CHỌN", best.slot, best.name, delta, edge=edge, band=band,
                         close_slots=close_slots)

    slot = int(getattr(advice, "target_slot", 0))
    target = next((s for s in slots if s.slot == slot), None)
    action = "ĐỔI" if getattr(advice, "action", "PICK") == "REROLL" else "CHỌN"
    if edge and (target is None or not ranked or target.slot != ranked[0].slot) and ranked:
        # Cau so sanh noi ve the DUNG DAU, khac o tieu de: ghi ten the do de khong doc nham.
        edge = with_subject(ranked[0].name, edge)
    if action == "ĐỔI":
        gain = getattr(advice, "expected_gain", None)
        delta = float(gain) if gain is not None else None
    return VerdictVM(action, slot, target.name if target else "", delta,
                     str(getattr(advice, "reason", "") or ""), edge, band, close_slots)


def _hud_fields(state, stale: Sequence[str], never_seen: Sequence[str]) -> dict[str, Any]:
    """Phan HUD cua thanh trang thai.

    Chi truong CHUA DOC LAN NAO moi hien "?". Truong stale (man chon loi che HUD)
    van hien so truoc man - dung so engine dang dung - va duoc to mau canh bao.
    """
    unknown = sorted(set(never_seen))

    def show(field_name: str, value: Any) -> str:
        return "?" if field_name in unknown or value is None else str(value)

    return dict(
        stage=show("stage", getattr(state, "stage", None)),
        level=show("level", getattr(state, "level", None)),
        xp=f"{show('xp', getattr(state, 'xp', None))}/{show('xp_needed', getattr(state, 'xp_needed', None))}",
        gold=show("gold", getattr(state, "gold", None)),
        hp=show("hp", getattr(state, "hp", None)),
        streak=show("streak", getattr(state, "streak", None)),
        unknown=unknown,
        stale=sorted(set(stale) - set(unknown)),
        held=list(getattr(state, "augments", None) or []),
    )


def with_hud(strip: StripVM, event) -> StripVM:
    """Thay phan HUD cua `strip` bang so tu mot `Idle` mang state; giu phan loi khuyen."""
    return replace(strip, **_hud_fields(event.state, event.stale_fields, event.never_seen))


def hud_only(strip: StripVM) -> StripVM:
    """Chi giu phan HUD - khi roi man chon loi, so tren thanh van con."""
    keep = ("stage", "level", "xp", "gold", "hp", "streak", "unknown", "stale", "held")
    return StripVM(**{k: getattr(strip, k) for k in keep})


def _strip(event, bundle, shared: list[str]) -> StripVM:
    state = getattr(event, "state", None)
    strip = StripVM(
        **_hud_fields(state, getattr(event, "stale_fields", ()), getattr(event, "never_seen", ())),
        shared=shared,
    )
    economy = list(getattr(bundle, "economy", None) or [])
    strip.econ = idea_line(*(getattr(a, "message", a) for a in economy[:2]))
    note = str(getattr(event, "state_note", "") or "")
    if note:
        strip.shared = [note] + list(strip.shared)

    available = getattr(getattr(event, "rerolls", None), "available", ())
    if available:
        strip.rerolls_left = sum(1 for ok in available if ok is not False)
    unread = [c.slot + 1 for c in getattr(event, "cards", []) if not c.api_names]
    if unread:
        strip.warnings.append("chưa đọc được ô " + ", ".join(map(str, unread)))
    stale = list(getattr(bundle, "stale_data", None) or [])
    if stale:
        strip.warnings.append(f"dữ liệu cũ hơn patch hiện tại ({len(stale)} bảng)")
    return strip
