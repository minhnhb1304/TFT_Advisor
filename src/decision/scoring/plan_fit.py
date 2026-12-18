"""Thanh phan PlanFit: do hop cua augment voi MOT huong di (directional augment).

Thiet ke: docs/directional-augment/plan-conditioned-advice.md (chot 2026-11-13).

He thong KHONG doan nguoi choi di huong nao - khong co bo doc ban co, va o 4-2
fast8 voi fast9 trong giong het nhau. Thay vao do, moi man chon augment cham
diem MOT LAN CHO MOI HUONG, roi nguoi choi tu chon dong cua minh. Day la
`Score(a | phi)` cua docs/directional-augment/architecture.md buoc 4, hien
tung phi thay vi gop bang belief.

Thanh phan nay KHONG nam trong `AugmentAdvisor.scorers`: `rank()` giu nguyen
tung byte, va do chinh la dong doi chung cua ablation. Chi `rank_by_plan()`
cong them no.

Hai luat cua nguoi choi (tung Thach Dau VN), deu la LUA CHON chua fit tren du
lieu:

  - Loai augment (combat / eco) TRUC GIAO voi huong. Eco khong bat buoc cho
    fast 9; no doi CACH di toi tran. 3 eco phai "full bai" (core 2 sao, reroll
    3 sao) moi manh; 3 combat chi can "full form" (du doi hinh 1 sao).
  - Luat "no suc manh" (dem loi eco/combat da cam, `debt_bonus`) da BO (audit-scoring cau 8,
    2026-12-16): "de choi" do bang so do that - thieu vang (`shortage_delta`), do chu luc (core_fit).
  - Combo / ki nhau / loi rui ro giua loi ung vien va loi da cam: bang
    data/augment_combos.json (augment_combos.py), muc manh `combo_strength`.
  - THIEU TIEN theo huong (docs/directional-augment/plan-shortage.md): moi huong
    co bang "can" (vang, cap) o stage 3/4; thieu = can - co, doc tu HUD. Thieu
    thi loi kinh te duoc cong (`shortage_delta`, cong thang vao tong nhu combo);
    du tien thi khong cong gi, bat ke mau.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, Sequence

from ...game_state.models import GameState
from ...knowledge import augment_phrasing, random_rewards, vi_names
from ...knowledge.augment_features import ECON_TYPES, AugmentFeature
from ..ideas import line, part
from .types import ComponentScore, ScoringConfig, clamp01, neutral

if TYPE_CHECKING:
    from .augment_combos import ComboTable

NAME = "plan_fit"

ECO_CATEGORIES = frozenset({"econ", "reroll"})
POWER_CATEGORIES = frozenset({"combat", "item", "trait"})
DEFAULT_WEIGHT = 0.15
# Diem kinh te cua mot loi eco da cam theo bac (bac -> diem). Nguoi choi 2026-12-16: 2 loi KC ~ 3 loi vang
# >> 3 loi bac; Vay Tam Ung / Nang Tam Uy Luc dinh gia mot buoc bac ~ 20-33 vang -> bac : vang : KC = 1 : 2 : 3.
DEFAULT_ECO_TIER_POINTS = {1: 1.0, 2: 2.0, 3: 3.0}
# Don vi TONG DIEM (khong nhan weight): ~1/2, 1, 2 lan khoang cach top-1/top-2
# trung vi tren dev (0.039, do 2026-11-18).
DEFAULT_COMBO_STRENGTH = {"info": 0.0, "light": 0.02, "medium": 0.04, "strong": 0.08}
# Mot "mang" ~ 10 mau o stage 4; duoi `push_hp` thi het mang du (plan-shortage.md, Mang).
DEFAULT_LIFE_HP = 10
DEFAULT_PUSH_HP = 30
MAX_LIVES = 3
# Neutral HP khi HUD chua doc duoc mau: low = 0.5 (khong day, khong cam), khong canh bao push_hint.
NEUTRAL_LOW = 0.5


def is_eco(feature: AugmentFeature) -> bool:
    """Augment cho tai nguyen (vang/XP/roll)."""
    return feature.econ_value > 0 or bool(ECO_CATEGORIES & set(feature.categories))


def is_power(feature: AugmentFeature) -> bool:
    """Augment cho suc manh truc tiep (chi so, trang bi, toc he)."""
    return bool(POWER_CATEGORIES & set(feature.categories))


def minor_eco(feature: AugmentFeature) -> bool:
    """Loi suc manh chi KEM it kinh te (vd Thuc Vat Hap Thu: Ấn + 3 vang): chi doi CHU, khong doi diem.

    Nhan chinh thuoc POWER_CATEGORIES va econ_value <= 1. econ_value >= 2 van noi nhu loi kinh te.
    Loi tien ich co `main` trong data/augment_phrasing.json (vd Hang Cho Pandora: doi tuong + 1 vang) cung vay (#6).
    """
    if not is_eco(feature) or feature.econ_value > 1:
        return False
    return feature.category in POWER_CATEGORIES or bool(augment_phrasing.of(feature.api_name).main)


def main_value(feature: AugmentFeature) -> str:
    """Gia tri chinh cua loi suc manh bang chu client VN: Ấn <toc/he>, trang bi, hoac suc manh giao tranh.

    `main` trong data/augment_phrasing.json ghi de (vd loi tien ich Hang Cho Pandora) - chi doi chu."""
    override = augment_phrasing.of(feature.api_name).main
    if override:
        return override
    if feature.category == "trait":
        if "Emblem" in feature.item_grants:
            traits = [vi_names.trait(t) for t in feature.trait_affinity[:1]]
            return f"{vi_names.item('Emblem')} {traits[0]}" if traits else f"{vi_names.item('Emblem')} tộc/hệ"
        return "sức mạnh tộc/hệ"
    if feature.category == "item":
        names = list(dict.fromkeys(vi_names.item(g) for g in feature.item_grants[:2]))
        return " và ".join(names) or "trang bị"
    return "sức mạnh giao tranh"


def eco_only(feature: AugmentFeature) -> bool:
    return is_eco(feature) and not is_power(feature)


def power_only(feature: AugmentFeature) -> bool:
    return is_power(feature) and not is_eco(feature)


@dataclass(frozen=True)
class PlanNeed:
    """Tai nguyen huong can o mot stage: len `level` (None = khong doi cap) roi CON `gold` vang."""

    gold: int = 0
    level: int | None = None


@dataclass(frozen=True)
class PlanShortage:
    """Huong thieu vang o vong chon loi nay (plan-shortage.md) - de UI canh bao tren dong huong."""

    plan: str
    stage: str
    missing: int            # vang thieu = can - dang co
    gold: int               # vang dang co (HUD)
    need_gold: int          # vang phai con lai sau khi len cap
    need_level: int | None  # cap phai len (None = khong doi cap)
    level_cost: int         # vang de len cap do (tu XP tren HUD)

    @property
    def goal(self) -> str:
        return goal_text(self.need_gold, self.need_level if self.level_cost else None)

    @property
    def text(self) -> str:
        return f"thiếu {self.missing} vàng ở vòng {self.stage} để {self.goal}"

    def to_dict(self) -> dict[str, Any]:
        return {"plan": self.plan, "stage": self.stage, "missing": self.missing, "gold": self.gold,
                "need_gold": self.need_gold, "need_level": self.need_level,
                "level_cost": self.level_cost, "goal": self.goal, "text": self.text}


@dataclass(frozen=True)
class ShortageRule:
    """He so cong loi kinh te khi thieu tien (plan-shortage.md, bang "Thieu tien thi cong gi").

    bonus = k_now * fill * ((1 - low_hp_boost) + low_hp_boost * low) + k_acc * accum * (1 - low)
    `calm_tempo`: khi thieu, bo phan tempo_fit do mau thap / cham nhip (cu day combat), giu phan uu tien loi cong don
    luc nhieu mau. Nguoi choi 2026-12-06: "bo cu day combat khi mau thap" - thieu tien thi lay tien.
    """

    k_now: float = 0.0
    k_acc: float = 0.0
    low_hp_boost: float = 0.0
    calm_tempo: bool = False

    @classmethod
    def from_config(cls, data: dict[str, Any] | None) -> "ShortageRule":
        data = data or {}
        return cls(float(data.get("k_now", 0.0)), float(data.get("k_acc", 0.0)),
                   float(data.get("low_hp_boost", 0.0)), bool(data.get("calm_tempo", False)))


def held_econ(held: Sequence[AugmentFeature], tier_points: dict[int, float] | None = None) -> float:
    """Luong kinh te da cam (nguoi choi 2026-12-16): tong theo loi cua diem bac x econ_value / 3.

    Diem bac `tier_points` (bac 1 : vang 2 : KC 3); loi lai (kinh te + suc manh) dem theo PHAN kinh te
    (econ_value / 3), econ_value 0 -> 0. Mot do duy nhat cho moi cho dem kinh te da cam (`CombatTurn`,
    cau nhac 3-2); vd Flora+ (bac 2, econ_value 1) = 2 x 1 / 3 = 0,67.
    """
    points = tier_points or DEFAULT_ECO_TIER_POINTS
    return sum(points.get(h.tier, 1.0) * max(h.econ_value, 0) / 3.0 for h in held)


# Vong (stage) nhac "chua co loi kinh te" va cut nguong: duoi 1 = chua cam loi kinh te dang ke.
ECON_SCARCE_STAGE = 3
ECON_SCARCE_BELOW = 1.0
# Mot cau, hai noi gan (econ_fit -> dai chung, plan_fit -> cot): viewmodel so chu nay de chi hien mot lan (D1).
ECON_SCARCE_TEXT = "Chưa có lõi kinh tế, 4-2 sẽ ít lõi kinh tế để bù"


def econ_scarce_part(feature: AugmentFeature | None, held: Sequence[AugmentFeature], state: GameState) -> str:
    """Cau nhac o 3-2 (khong cong/tru diem): chua cam loi kinh te ma the nay cho kinh te -> nen lay vi 4-2 con it.

    Chung (pool 18.6, datatft): ti le loi kinh te trong cac loi duoc chao, Vang 38% (2-1) -> 23% (3-2) -> 18% (4-2);
    Kim Cuong 31% -> 10% -> 10%. 3-2 la luot chao kinh te cuoi con kha nhieu. Chi ap cho the co `econ_value` > 0
    (the khong cho kinh te thi cau nay khong giup duoc gi); moi huong va "Moi huong" deu noi nhu nhau.
    """
    if feature is None or feature.econ_value <= 0 or state.stage_number != ECON_SCARCE_STAGE:
        return ""
    if held_econ(held) >= ECON_SCARCE_BELOW:
        return ""
    # Da cam loi thuong ngau nhien nhieu loai: nguoi choi da nhan vang/tuong tu no, cau "chua co" sai thuc te.
    if any(random_rewards.is_mixed(h.api_name) for h in held):
        return ""
    return part("econ_scarce_42", ECON_SCARCE_TEXT)


@dataclass(frozen=True)
class CombatTurn:
    """Luc huong nay nen chuyen sang loi combat (nguoi choi 2026-12-13, Fast 9):
    luong kinh te da cam `held_econ` >= `eco_cap`, hoac tu vong `hp_stage` con > `hp_above` Mau.
    Khi do loi combat duoc +`power`. 0 = tat dieu kien do.

    Luong kinh te (nguoi choi 2026-12-16): `held_econ()` - diem bac x econ_value / 3, loi lai dem theo phan
    kinh te. MOT moc `eco_cap` 3,5 (duoi: van uu tien kinh te nhu cu; tu 3,5: chuyen combat), khong con
    vung phan van.
    """

    eco_cap: float = 0.0
    hp_above: int = 0
    hp_stage: int = 0
    power: float = 0.0
    tier_points: dict[int, float] = field(default_factory=lambda: dict(DEFAULT_ECO_TIER_POINTS))

    @classmethod
    def from_config(cls, data: dict[str, Any] | None) -> "CombatTurn":
        data = data or {}
        points = {int(k): float(v) for k, v in (data.get("tier_points") or DEFAULT_ECO_TIER_POINTS).items()}
        return cls(float(data.get("eco_cap", 0)), int(data.get("hp_above", 0)),
                   int(data.get("hp_stage", 0)), float(data.get("power", 0.0)), points)

    def held_econ(self, held: Sequence[AugmentFeature]) -> float:
        """Luong kinh te da cam theo `tier_points` cua huong nay (xem `held_econ`)."""
        return held_econ(held, self.tier_points)

    def reason(self, held_econ_value: float, state: GameState) -> str:
        """"cap" (du kinh te) / "hp" (nhieu Mau o vong hp_stage) / "" (chua toi luc)."""
        if self.eco_cap and held_econ_value >= self.eco_cap:
            return "cap"
        if (self.hp_above and "hp" not in state.unread and state.stage_number >= self.hp_stage
                and state.hp > self.hp_above):
            return "hp"
        return ""


def goal_text(need_gold: int, need_level: int | None) -> str:
    """Muc tieu cua bang "can" bang chu: "lên cấp 8 và còn 40 vàng" / "còn 50 vàng"."""
    return f"lên cấp {need_level} và còn {need_gold} vàng" if need_level else f"còn {need_gold} vàng"


# Hinh thai kinh te -> chu theo client VN (cau "loi cho ...").
ECON_WORDS = {"gold": "vàng", "xp": "Kinh nghiệm", "reroll": "lượt làm mới",
              "interest": "lãi", "dupe_lesser": "bản sao tướng"}
# Duoi nguong nay phan huong (eco/power) khong du de noi "hop/khong hop" (don vi plan_fit.score - 0.5).
FIT_WORDS_MIN = 0.02


def _econ_what(types: Sequence[str]) -> str:
    words = [ECON_WORDS[t] for t in types if t in ECON_WORDS]
    return " và ".join(dict.fromkeys(words)) or "kinh tế"


def minor_econ_what(types: Sequence[str]) -> str:
    """Phan kinh te kem theo cua loi suc manh: "vàng" / "Kinh nghiệm" / "lợi kinh tế" (khong biet loai)."""
    return _econ_what(types) if any(t in ECON_WORDS for t in types) else "lợi kinh tế"


def fit_sentence(label: str, feature: AugmentFeature, plan: "PlanProfile", eco_part: float,
                 power_part: float, eco_held: int = 0, turn: str = "", hp: int = 0,
                 slow: float = 1.0, gold_now: int = 0, since: int = 0, econ_count: int = 0) -> str:
    """Y dau khi da chon huong: vi sao loi HOP / KHONG HOP huong nay, bang chu (khong so).

    `eco_part`, `power_part`: phan diem huong do loai loi (chinh cac so da cong vao delta).
    `eco_held`: so loi kinh te thuan dang cam (`eco_min`: con thieu thi noi); `turn`: ly do `CombatTurn`.
    `econ_count`: so loi da cam co phan kinh te (lai tinh vao `held_econ`) - de noi "Da co N loi kinh te" khi du kinh te.
    `gold_now`: vang dung ngay (de noi "tuong dang khoang N vang"); `since`: giai doan bat dau bo trong so
    `by_stage` dang ap dung (0 = khong).
    Trung tinh (|tong| < FIT_WORDS_MIN) -> "" de khong in cau rong kieu "khong co y kien".
    Nguoi dung 2026-12-14: bai nao co loi kinh te cung de choi hon - cau khong khang dinh "huong nay khong
    can kinh te" nhu chan ly. Luat cu "cau do trong so sinh ra thi noi la cach cham" da THAY bang quyet dinh
    nguoi dung 2026-12-17: bo chu "duoc cham" cho ngan, giu ten huong lam chu ngu (khong lat chieu); bao cao
    noi mot lan rang uu tien cua tung huong la tham so chuyen gia.
    """
    total = eco_part + power_part
    eco, power = is_eco(feature), is_power(feature)
    on_pace = slow < 0.5
    if turn and on_pace:
        n_eco = max(eco_held, econ_count)
        why = (f"Đã có {n_eco} lõi kinh tế" if turn == "cap" else f"Còn {hp} Máu")
        slots = {"plan": label, **({"eco_held": n_eco} if turn == "cap" else {"hp": hp})}
        if power:
            return part(f"fit_turn_{turn}_power", f"{why}, {label} nên thêm sức mạnh để giữ Máu",
                        **slots)
        return part(f"fit_turn_{turn}_no_eco", f"{why}, {label} giờ ưu tiên sức mạnh hơn thêm kinh tế",
                    **slots) if eco else ""
    if plan.eco_min and eco_held >= plan.eco_min and on_pace and eco and not power:
        return part("fit_eco_done", f"Đủ lõi kinh tế và vàng theo mốc, {label} giờ ưu tiên sức mạnh hơn",
                    plan=label)
    if plan.eco_min and eco_held < plan.eco_min and power and not eco:
        return part("fit_needs_eco_min", f"{label} nên có ít nhất {plan.eco_min} lõi kinh tế, lõi này không cho vàng",
                    plan=label, eco_min=plan.eco_min)
    if plan.eco_min and power and not eco and abs(total) < FIT_WORDS_MIN:
        return ""            # da du loi kinh te toi thieu: khong lap cau "uu tien kinh te" tren moi the combat
    if abs(total) < FIT_WORDS_MIN:
        # Huong khong cong/tru loai loi nay, nhung uu tien loai kia: noi ro the nay thieu gi.
        if power and not eco and plan.eco >= FIT_WORDS_MIN:
            return part("fit_prefers_eco", f"{label} ưu tiên kinh tế hơn sức mạnh", plan=label)
        if eco and not power and plan.power >= FIT_WORDS_MIN:
            return part("fit_prefers_power", f"{label} ưu tiên sức mạnh hơn kinh tế", plan=label)
        return ""
    # Chi ke loai tai nguyen huong nay CAN (vd Reroll can luot lam moi, khong can Kinh nghiem).
    wanted = [t for t in feature.econ_type if plan.econ_type.get(t, 0.0) > 0]
    types = wanted or list(feature.econ_type)
    minor = minor_eco(feature)
    if total > 0:
        if eco_part >= power_part:
            if minor:
                what, main = minor_econ_what(types), main_value(feature)
                return part("fit_yes_minor_eco", f"Hợp {label} một phần: chủ yếu cho {main}, kèm ít {what}",
                            plan=label, main=main, what=what)
            if not types:
                return part("fit_yes_eco", f"Hợp {label}: {label} ưu tiên lõi kinh tế", plan=label)
            sources = augment_phrasing.gold_sources(feature.api_name)
            if feature.tempo == "immediate" and "gold" in types and sources and "vàng" not in sources and gold_now > 0:
                # Loi cho tuong (vd Goi Tang Cuong) duoc quy ra vang de cham: noi dung thu loi cho (#6).
                got = augment_phrasing.join_words(sources)
                return part("fit_yes_eco_units", f"Hợp {label}: lõi cho {got} đáng khoảng {gold_now} vàng",
                            plan=label, what=got, gold=gold_now)
            return part("fit_yes_eco_types", f"Hợp {label}: lõi cho {_econ_what(types)}",
                        plan=label, what=_econ_what(types))
        if power_only(feature) and feature.tempo == "immediate":
            return part("fit_yes_power", f"Hợp {label}: hướng này cần sức mạnh ngay", plan=label)
        # Loi lai / loi tra sau: khong noi "ngay" (#11).
        main = main_value(feature)
        return part("fit_yes_power_main", f"Hợp {label}: lõi cho {main}",
                    plan=label, main=main)
    unwanted = [t for t in feature.econ_type if plan.econ_type.get(t, 0.0) < 0]
    if minor and (unwanted or eco_part < 0):
        what, main = minor_econ_what(unwanted or types), main_value(feature)
        return part("fit_no_minor_eco", f"Không hợp {label}: chủ yếu cho {main}, phần {what} kèm theo ít giá trị",
                    plan=label, main=main, what=what)
    if unwanted:
        what = _econ_what(unwanted)
        if unwanted == ["xp"]:
            # Reroll giu cap thap de roll (nguoi dung 2026-12-14): Kinh nghiem it gia tri, khong phai "khong can".
            return part("fit_no_unwanted_xp", f"Không hợp {label}: giữ cấp thấp để roll, {what} ít giá trị",
                        plan=label, what=what)
        return part("fit_no_unwanted", f"Không hợp {label}: {what} ít giá trị", plan=label, what=what)
    if eco_part < 0:
        if since and plan.key == "reroll":
            return part("fit_no_power_since", f"Không hợp {label}: từ giai đoạn {since} đã roll xong, "
                        f"giờ ưu tiên sức mạnh hơn kinh tế", plan=label, since=since)
        return part("fit_no_needs_power", f"Không hợp {label}: {label} ưu tiên sức mạnh hơn kinh tế",
                    plan=label)
    return part("fit_no_needs_eco", f"Không hợp {label}: {label} ưu tiên kinh tế hơn sức mạnh", plan=label)


def level_cost(state: GameState, target: int | None, xp_to_next: dict[int, int],
               xp_per_buy: int = 4, gold_per_buy: int = 4) -> int:
    """Vang mua XP de tu cap hien tai len `target` (0 neu da toi). XP le lam tron len mot goi (`economy.xp_per_buy`)."""
    if target is None or state.level >= target:
        return 0
    first = state.xp_needed or xp_to_next.get(state.level, 0)
    xp = max(0, first - state.xp) + sum(xp_to_next.get(lv, 0) for lv in range(state.level + 1, target))
    return math.ceil(xp / xp_per_buy) * gold_per_buy


def lives(hp: int, push_hp: int, life_hp: float) -> float:
    """So mang du tren moc phai day: max(0, hp - push_hp) / life_hp."""
    return max(0, hp - push_hp) / life_hp if life_hp > 0 else 0.0


def accum_strength(feature: AugmentFeature, gold_now: int) -> float:
    """Phan "tich luy" cua loi kinh te (lai, thu nhap moi vong): GIA DINH TIEN NGHIEM, chua fit.

    clamp01(max(econ_value, 1) / 3 - gold_now / 30): loi kinh te manh ma cho it vang ngay -> phan lon la tich luy.
    """
    if not is_eco(feature):
        return 0.0
    return clamp01(max(feature.econ_value, 1) / 3.0 - gold_now / 30.0)


@dataclass(frozen=True)
class PlanProfile:
    """Mot huong di va cach no dinh gia augment. Doc tu `tuning.plan_fit.plans`."""

    key: str
    label: str
    # Chip ngan (F9/F8/R) tren UI; de canh `label` de khong lech voi engine.
    token: str = ""
    eco: float = 0.0
    power: float = 0.0
    econ_type: dict[str, float] = field(default_factory=dict)
    # Huong can it nhat bay nhieu loi kinh te (chi doi cau chu); 0 = khong xet.
    eco_min: int = 0
    # Luc nen chuyen sang loi combat (Fast 9): du loi kinh te / nhieu Mau o 4-2.
    combat_turn: CombatTurn = CombatTurn()
    # Nhip kinh te: vang thieu (slow_from, slow_full) -> do cham 0..1; (0, 0) = khong xet nhip.
    pace: tuple[int, int] = (0, 0)
    # Nhan `plan.route` trong file nhan playtest anh xa vao huong nay.
    routes: tuple[str, ...] = ()
    # Bang "can" theo stage (chi 3, 4): {stage: PlanNeed}. Rong = huong nay khong xet thieu tien.
    need: tuple[tuple[int, PlanNeed], ...] = ()
    # Moc mau phai day nhanh (mang = (hp - push_hp) / life_hp) va loi nhac khi duoi moc (rong = khong nhac).
    push_hp: int = DEFAULT_PUSH_HP
    push_hint: str = ""
    shortage: ShortageRule = ShortageRule()
    # Tu stage nay tro di dung bo trong so khac. Vd reroll da roll xong 3 sao
    # o 4-2 thi loi eco het gia tri: "du eco, thieu combat" (minh_04 4-2).
    by_stage: tuple[tuple[int, "PlanProfile"], ...] = ()

    def need_at(self, stage_number: int) -> PlanNeed | None:
        return dict(self.need).get(stage_number)

    def at_stage(self, stage_number: int) -> "PlanProfile":
        """Bo trong so ap dung o stage nay (moc lon nhat <= stage)."""
        active = self
        for start, profile in sorted(self.by_stage, key=lambda x: x[0]):
            if stage_number >= start:
                active = profile
        return active

    @classmethod
    def from_config(cls, key: str, data: dict[str, Any]) -> "PlanProfile":
        econ_type = {str(k): float(v) for k, v in (data.get("econ_type") or {}).items()}
        unknown = set(econ_type) - set(ECON_TYPES)
        if unknown:
            raise ValueError(f"plan '{key}': econ_type không hợp lệ {sorted(unknown)}")
        need = tuple(sorted(
            (int(stage), PlanNeed(int(v.get("gold", 0)), int(v["level"]) if v.get("level") is not None else None))
            for stage, v in (data.get("need") or {}).items()))
        base = cls(
            key=key,
            label=str(data.get("label") or key),
            token=str(data.get("token") or ""),
            eco=float(data.get("eco", 0.0)),
            power=float(data.get("power", 0.0)),
            econ_type=econ_type,
            eco_min=int(data.get("eco_min", 0)),
            combat_turn=CombatTurn.from_config(data.get("combat_turn")),
            pace=(int((data.get("pace") or {}).get("slow_from", 0)),
                  int((data.get("pace") or {}).get("slow_full", 0))),
            routes=tuple(str(r) for r in data.get("routes") or ()),
            need=need,
            push_hp=int(data.get("push_hp", DEFAULT_PUSH_HP)),
            push_hint=str(data.get("push_hint") or ""),
            shortage=ShortageRule.from_config(data.get("shortage")),
        )
        # Moc stage chi doi trong so; nhan, route, bang can, mau, he so thieu tien ke thua tu huong goc.
        stages = []
        for start, override in (data.get("by_stage") or {}).items():
            merged = {
                "label": base.label, "token": base.token, "eco": base.eco, "power": base.power,
                "econ_type": dict(base.econ_type), **(override or {}),
            }
            stage_profile = replace(cls.from_config(key, merged), need=base.need, push_hp=base.push_hp,
                                    eco_min=base.eco_min, combat_turn=base.combat_turn, pace=base.pace,
                                    push_hint=base.push_hint, shortage=base.shortage)
            stages.append((int(start), stage_profile))
        return replace(base, by_stage=tuple(stages))


@dataclass(frozen=True)
class PlanSettings:
    """Khoi `tuning.plan_fit` trong scoring_weights.yaml."""

    enabled: bool = False
    weight: float = DEFAULT_WEIGHT
    plans: tuple[PlanProfile, ...] = ()
    # Muc nhe/vua/manh cua luat combo; rong = gia tri mac dinh cua augment_combos.
    combo_strength: dict[str, float] = field(default_factory=dict)
    life_hp: float = DEFAULT_LIFE_HP
    # Bang XP + goi mua: DOC tu khoi `comp_selector.economy` (mot nguon duy nhat, chung voi comp_selector).
    xp_to_next: dict[int, int] = field(default_factory=dict)
    xp_per_buy: int = 4
    gold_per_buy: int = 4
    # Thieu < so vang nay = van dung nhip: khong cong thieu tien (nhip kinh te, 2026-12-13).
    shortage_min: int = 0

    @classmethod
    def from_config(cls, config: ScoringConfig) -> "PlanSettings":
        tune = config.tune(NAME)
        from ..comp_selector import DEFAULT_ADAPTIVE   # import tre: comp_selector keo nhieu module khac
        economy = {**DEFAULT_ADAPTIVE["economy"], **(config.tune("comp_selector").get("economy") or {})}
        plans = tuple(
            PlanProfile.from_config(str(k), v or {}) for k, v in (tune.get("plans") or {}).items()
        )
        return cls(
            enabled=bool(tune.get("enabled", False)),
            weight=float(tune.get("weight", DEFAULT_WEIGHT)),
            shortage_min=int(tune.get("shortage_min", 0)),
            plans=plans,
            combo_strength={str(k): float(v) for k, v in (tune.get("combo_strength") or {}).items()},
            life_hp=float(tune.get("life_hp", DEFAULT_LIFE_HP)),
            xp_to_next={int(k): int(v) for k, v in economy["xp_to_next"].items()},
            xp_per_buy=int(economy["xp_per_buy"]),
            gold_per_buy=int(economy["gold_per_buy"]),
        )

    def shortage(self, state: GameState, plan: PlanProfile) -> tuple[int, PlanNeed | None, int]:
        """(thieu, bang can, vang len cap) cua huong o trang thai nay. Ngoai stage co bang can -> (0, None, 0)."""
        need = plan.need_at(state.stage_number)
        if need is None:
            return 0, None, 0
        # HUD chua doc duoc (gia tri mac dinh cua GameState) -> khong ket luan thieu.
        unread = set(state.unread)
        if "gold" in unread or (need.level is not None and {"level", "xp"} & unread):
            return 0, None, 0
        cost = level_cost(state, need.level, self.xp_to_next, self.xp_per_buy, self.gold_per_buy)
        return max(0, cost + need.gold - state.gold), need, cost

    def slowness(self, state: GameState, plan: PlanProfile) -> float:
        """Do cham nhip 0..1 theo `plan.pace`: 0 = dung nhip, 1 = cham. Huong khong xet nhip -> 1 (giu cach cu);
        ngoai vong co bang can -> 0; vang/cap chua doc -> 0.5 (khong ket luan)."""
        start, full = plan.pace
        if full <= 0:
            return 1.0
        if plan.need_at(state.stage_number) is None:
            return 0.0
        missing, need, _ = self.shortage(state, plan)
        if need is None:
            return 0.5
        if full <= start:
            return 1.0 if missing >= full else 0.0
        return clamp01((missing - start) / (full - start))

    def shortage_of(self, state: GameState, plan: PlanProfile) -> PlanShortage | None:
        """`shortage` dang doc duoc cho UI; None khi du tien / ngoai bang can / HUD chua doc."""
        missing, need, cost = self.shortage(state, plan.at_stage(state.stage_number))
        if missing <= 0 or need is None:
            return None
        return PlanShortage(plan.key, state.stage, missing, state.gold, need.gold, need.level, cost)

    def plan_for_route(self, route: str | None) -> PlanProfile | None:
        """Huong ung voi nhan `plan.route` (vd `standard` -> fast8)."""
        if route is None:
            return None
        return next((p for p in self.plans if route in p.routes or route == p.key), None)


class PlanFitScorer:
    """Cham mot augment duoi MOT huong. 0.5 = huong nay khong co y kien."""

    def __init__(self, settings: PlanSettings, combos: "ComboTable | None" = None) -> None:
        self.settings = settings
        self.combos = combos

    def __call__(
        self,
        api_name: str,
        feature: AugmentFeature | None,
        state: GameState,
        plan: PlanProfile,
        held: Sequence[AugmentFeature] = (),
        skip_only_plans: bool = False,
        gold_now: int = 0,
        tempo_delta: float = 0.0,
    ) -> ComponentScore:
        """`skip_only_plans`: loi da co phat lech huong `off_plan_penalty` (nhan tong) nen bo phat cong `only_plans` (tranh tinh hai lan).

        `gold_now`: vang dung ngay cua loi (PlanLabelTable.gold_now). `tempo_delta`: phan tempo_fit do do cap bach
        (w_tempo * (tempo(u) - tempo(u=0))) - huong `calm_tempo` bo no khi thieu tien ("bo cu day combat khi mau thap").
        """
        if feature is None:
            return neutral(NAME, part("no_feature", "Không có dữ liệu về lõi này"), plan=plan.key)
        if random_rewards.is_mixed(feature.api_name):
            # Thuong ngau nhien nhieu loai (vang/tuong, do, suc manh): huong nao cung dung duoc -> trung lap.
            return neutral(NAME, part("plan_random_mixed", "Thưởng ngẫu nhiên nhiều loại, hướng nào cũng dùng được"),
                           plan=plan.key)
        # Loi thuong ngau nhien da cam: ket qua da ra, phan doc duoc (do) vao diem qua state -> khong dem o day.
        all_held, held = held, [h for h in held if not random_rewards.is_mixed(h.api_name)]

        label = plan.label
        since = max((start for start, _ in plan.by_stage if state.stage_number >= start), default=0)
        plan = plan.at_stage(state.stage_number)
        delta = 0.0
        parts: list[str] = []
        eco, power = is_eco(feature), is_power(feature)
        eco_part = power_part = 0.0
        eco_held = sum(1 for h in held if eco_only(h))      # so loi (cho cau chu va `eco_min`)
        held_econ_value = plan.combat_turn.held_econ(held)
        turn = plan.combat_turn.reason(held_econ_value, state)
        # Nhip kinh te (nguoi choi 2026-12-13): da du loi kinh te toi thieu thi loi kinh te chi con gia
        # khi cham nhip; luc nen lay combat (`turn`) cung chi khi dung nhip.
        slow = self.settings.slowness(state, plan)
        eco_scale = slow if plan.eco_min and eco_held >= plan.eco_min else 1.0
        if eco:
            # Strength theo econ_value; loi eco khong ghi econ_value (vd chi co
            # nhan `reroll`) van tinh nhu muc thap nhat, khong phai bang 0.
            strength = max(feature.econ_value, 1) / 3.0
            eco_part = plan.eco * strength
            eco_part += sum(plan.econ_type.get(t, 0.0) for t in feature.econ_type) * strength
            eco_part *= eco_scale
            delta += eco_part
        if power:
            power_part = plan.power + (plan.combat_turn.power * (1.0 - slow) if turn else 0.0)
            delta += power_part
        fit = fit_sentence(label, feature, plan, eco_part, power_part, eco_held, turn, state.hp, slow,
                           gold_now=gold_now, since=since, econ_count=sum(1 for h in held if h.econ_value > 0))
        if fit:
            parts.append(fit)
        scarce = econ_scarce_part(feature, all_held, state)      # chi cau chu (khong vao `delta`): xem econ_scarce_part
        if scarce:
            parts.append(scarce)

        shortage, need, cost = self.settings.shortage(state, plan)
        hp_unread = "hp" in state.unread
        behind = shortage > 0 and shortage >= self.settings.shortage_min   # cham nhip: thieu tu `shortage_min`

        warnings: list[str] = []
        combo_delta = 0.0
        if self.combos is not None:
            effect = self.combos.effect(feature, held, plan.key,
                                        {**DEFAULT_COMBO_STRENGTH, **self.settings.combo_strength},
                                        skip_only_plans=skip_only_plans)
            # Khong vao `delta`: rank_by_plan() cong thang vao tong diem.
            combo_delta = effect.delta
            parts.extend(effect.reasons)
            warnings.extend(effect.warnings)

        # Thieu tien: cong thang vao tong (khong vao `delta`, khong nhan weight), nhu combo.
        shortage_bonus = tempo_calm = 0.0
        if behind:
            rule = plan.shortage
            # HP chua doc duoc (gia tri mac dinh 100) -> khong suy ra "du mau": low trung tinh.
            low = (NEUTRAL_LOW if hp_unread
                   else 1.0 - min(lives(state.hp, plan.push_hp, self.settings.life_hp), MAX_LIVES) / MAX_LIVES)
            fill = min(gold_now, shortage) / shortage if eco else 0.0      # chi loi kinh te
            accum = accum_strength(feature, gold_now)
            shortage_bonus = (rule.k_now * fill * ((1.0 - rule.low_hp_boost) + rule.low_hp_boost * low)
                              + rule.k_acc * accum * (1.0 - low))
            if rule.calm_tempo:
                tempo_calm = -tempo_delta
            # Cau chu khong mang diem (+0,05...): chi noi loi bu duoc bao nhieu vang dang thieu.
            if shortage_bonus >= 0.005 and fill > 0:
                filled = min(gold_now, shortage)
                # gold_now ghi de (vd 2 cau xam x 3 vang) khong co trong file tu dong: lay thu loi tra (`gives`).
                sources = (augment_phrasing.gold_sources(feature.api_name)
                           or [g for g in [augment_phrasing.of(feature.api_name).gives] if g])
                if sources and sources != ["vàng"]:
                    # gold_now quy tuong / Kinh nghiem / luot lam moi ra vang (#5): noi ro la quy doi.
                    src = augment_phrasing.join_words(sources)
                    parts.append(part("plan_short_fill_value", f"{label} thiếu {shortage} vàng, lõi bù ngay "
                                      f"khoảng {filled} vàng (quy từ {src})",
                                      plan=label, shortage=shortage, filled=filled, what=src))
                else:
                    parts.append(part("plan_short_fill", f"{label} thiếu {shortage} vàng, lõi bù ngay "
                                      f"{filled} vàng", plan=label, shortage=shortage, filled=filled))
            elif shortage_bonus >= 0.005:
                info = augment_phrasing.of(feature.api_name)
                if info.payoff == "per_round" and info.when:
                    parts.append(part("plan_short_round", f"{label} thiếu {shortage} vàng, lõi trả thêm "
                                      f"{info.when}", plan=label, shortage=shortage, when=info.when))
                elif info.payoff == "later" and info.when:
                    parts.append(part("plan_short_later", f"{label} thiếu {shortage} vàng, lõi trả thêm "
                                      f"{info.when}", plan=label, shortage=shortage, when=info.when))
                elif augment_phrasing.gold_sources(feature.api_name):
                    # Loi khong tra dan (#21): khong noi "tich luy"; noi thu loi cho.
                    src = augment_phrasing.join_words(augment_phrasing.gold_sources(feature.api_name))
                    parts.append(part("plan_short_gives", f"{label} thiếu {shortage} vàng, lõi cho {src}, "
                                      f"không phải vàng ngay", plan=label, shortage=shortage, what=src))
                else:
                    parts.append(part("plan_short_accum", f"{label} thiếu {shortage} vàng, lõi không cho vàng "
                                      f"ngay nhưng có lợi kinh tế về sau", plan=label, shortage=shortage))
            elif abs(tempo_calm) >= 0.005:
                parts.append(part("plan_short_gold_first", f"{label} thiếu {shortage} vàng nên ưu tiên vàng hơn sức mạnh",
                                  plan=label, shortage=shortage))
        shortage_delta = shortage_bonus + tempo_calm

        if plan.push_hint and not hp_unread and state.hp < plan.push_hp:
            warnings.insert(0, f"Còn {state.hp} Máu: {plan.push_hint}")
        warning = " · ".join(warnings)

        # Moi y mot menh de; y dau (neu co) la "hop / khong hop huong". Khong co y nao -> rong,
        # khong in cau kieu "khong co y kien rieng".
        reason = line(*parts)
        return ComponentScore(
            NAME,
            clamp01(0.5 + delta),
            reason,
            {
                "plan": plan.key,
                "eco": eco,
                "power": power,
                "held_econ": held_econ_value,
                "combo_delta": round(combo_delta, 3),
                # Thieu tien: rank_by_plan() cong `shortage_delta` (= bonus + tempo_calm) thang vao tong.
                "shortage": shortage,
                "shortage_bonus": shortage_bonus,
                "tempo_calm": tempo_calm,
                "shortage_delta": shortage_delta,
                "warning": warning,
                "warnings": warnings,
            },
        )

