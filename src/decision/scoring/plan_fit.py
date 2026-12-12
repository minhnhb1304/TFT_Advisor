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
  - Vi vay moi augment eco DA CAM la mot khoan "no suc manh" ban co phai tra:
    augment combat o man sau duoc cong theo so no do (`debt_bonus`).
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
from ...knowledge.augment_features import ECON_TYPES, AugmentFeature
from .types import ComponentScore, ScoringConfig, clamp01, neutral

if TYPE_CHECKING:
    from .augment_combos import ComboTable

NAME = "plan_fit"

ECO_CATEGORIES = frozenset({"econ", "reroll"})
POWER_CATEGORIES = frozenset({"combat", "item", "trait"})
DEFAULT_WEIGHT = 0.15
DEFAULT_DEBT_BONUS = 0.05
# Cam tu chung nay loi combat tro len thi dong du kinh te uu tien them combat.
COMBAT_STACK = 2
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
        return f"lên {self.need_level} + giữ {self.need_gold}" if self.level_cost else f"giữ {self.need_gold}"

    @property
    def text(self) -> str:
        return f"thiếu ~{self.missing} vàng cho mốc {self.stage} ({self.goal})"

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
                                    push_hint=base.push_hint, shortage=base.shortage)
            stages.append((int(start), stage_profile))
        return replace(base, by_stage=tuple(stages))


@dataclass(frozen=True)
class PlanSettings:
    """Khoi `tuning.plan_fit` trong scoring_weights.yaml."""

    enabled: bool = False
    weight: float = DEFAULT_WEIGHT
    debt_bonus: float = DEFAULT_DEBT_BONUS
    plans: tuple[PlanProfile, ...] = ()
    # Muc nhe/vua/manh cua luat combo; rong = gia tri mac dinh cua augment_combos.
    combo_strength: dict[str, float] = field(default_factory=dict)
    life_hp: float = DEFAULT_LIFE_HP
    # Bang XP + goi mua: DOC tu khoi `comp_selector.economy` (mot nguon duy nhat, chung voi comp_selector).
    xp_to_next: dict[int, int] = field(default_factory=dict)
    xp_per_buy: int = 4
    gold_per_buy: int = 4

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
            debt_bonus=float(tune.get("debt_bonus", DEFAULT_DEBT_BONUS)),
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
            return neutral(NAME, "Không có dữ liệu đặc trưng cho augment này", plan=plan.key)

        label = plan.label
        plan = plan.at_stage(state.stage_number)
        delta = 0.0
        parts: list[str] = []
        eco, power = is_eco(feature), is_power(feature)
        if eco:
            # Strength theo econ_value; loi eco khong ghi econ_value (vd chi co
            # nhan `reroll`) van tinh nhu muc thap nhat, khong phai bang 0.
            strength = max(feature.econ_value, 1) / 3.0
            delta += plan.eco * strength
            delta += sum(plan.econ_type.get(t, 0.0) for t in feature.econ_type) * strength
        if power:
            delta += plan.power

        # Can bang HAI chieu: cam eco -> thieu suc manh, loi combat dang gia;
        # cam combat lam ban dap -> can tien de len full bai, loi eco dang gia
        # (minh_06 4-2). `debt` > 0 = nghieng eco, < 0 = nghieng combat.
        # Rieng khi da cam >= 2 loi combat: nguoi choi 2026-11-18: du kinh te ->
        # them combat; thieu kinh te -> eco; 'thieu' nay do tu HUD (plan-shortage.md).
        shortage, need, cost = self.settings.shortage(state, plan)
        hp_unread = "hp" in state.unread
        combat_held = sum(1 for h in held if power_only(h))
        debt = sum(1 for h in held if eco_only(h)) - combat_held
        stack_combat = combat_held >= COMBAT_STACK and not shortage
        debt_delta = 0.0
        if debt > 0 and power_only(feature):
            debt_delta = self.settings.debt_bonus * debt
            parts.append(f"đã nặng kinh tế ({debt} lõi) — cần lõi combat bù sức mạnh")
        elif debt < 0 and stack_combat and power_only(feature):
            debt_delta = self.settings.debt_bonus * -debt
            parts.append(f"đã {combat_held} lõi combat, đủ kinh tế — thêm combat")
        elif debt < 0 and not stack_combat and eco_only(feature):
            debt_delta = self.settings.debt_bonus * -debt
            parts.append(f"đã có {-debt} lõi combat làm bàn đạp — cần tiền lên full bài")
        delta += debt_delta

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
        if shortage > 0:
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
            goal = f"lên {need.level} + giữ {need.gold}" if cost else f"giữ {need.gold}"
            said: list[str] = []
            if shortage_bonus >= 0.005:
                what = f"lõi cho {gold_now} vàng ngay" if fill > 0 else "lõi tích lũy"
                said.append(f"{what} +{_fmt(shortage_bonus)}")
            if abs(tempo_calm) >= 0.005:
                said.append(f"bỏ cú đẩy combat theo máu {_signed(tempo_calm)}")
            if said:
                parts.append(f"thiếu ~{shortage} vàng cho mốc {state.stage} ({goal}): " + ", ".join(said))
        shortage_delta = shortage_bonus + tempo_calm

        if eco_only(feature):
            parts.append("lõi kinh tế: phải lên full bài mới mạnh")
        elif power_only(feature):
            parts.append("lõi combat: full form là đủ")

        if plan.push_hint and not hp_unread and state.hp < plan.push_hp:
            warnings.insert(0, f"còn {state.hp} máu — {plan.push_hint}")
        warning = " · ".join(warnings)

        reason = f"{label}: " + (" · ".join(parts) if parts else "không có ý kiến riêng")
        return ComponentScore(
            NAME,
            clamp01(0.5 + delta),
            reason,
            {
                "plan": plan.key,
                "eco": eco,
                "power": power,
                "debt": debt,
                "debt_delta": round(debt_delta, 3),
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


def _fmt(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def _signed(value: float) -> str:
    return f"{'+' if value >= 0 else '−'}{_fmt(abs(value))}"
