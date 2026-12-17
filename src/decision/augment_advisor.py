"""Augment Advisor - loi thuat toan cua do an (SPEC 3.5.4).

    Score(a | S) = w1*Base + w2*BoardFit + w3*EconFit + w4*ItemFit + w5*TempoFit

Ba rang buoc kien truc, khong duoc pha:

1. KHONG CO LLM TREN DUONG QUYET DINH. Man chon augment chi keo dai khoang
   30 giay. Toan bo diem so o day la so hoc dong tren du lieu da cache, tra
   loi tuc thi. LLM (neu bat) chi den sau, va chi duoc sua CAU CHU.

2. MOI THANH PHAN PHAI TRA VE LY DO. Xep hang khong kem ly do la hop den;
   hop den thi khong tu van duoc cho ai, va cung khong ablation duoc.

3. KHONG BAO GIO DOAN CAP MAP MO. Bon cap augment trung ca ten lan icon
   (local_docs/research/vision-stack/augments.md). Gap chung thi cham diem CA HAI va
   gan nhan - vi day la gioi han cua du lieu, va giau no di thi bao cao do
   an mat trung thuc.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Iterable, Sequence

from ..game_state.models import GameState
from ..knowledge.augment_catalog import MatchResult
from ..knowledge.augment_features import AugmentFeature, FeatureTable
from ..knowledge.core_items import CoreTable
from ..knowledge.item_grants import ItemGrantTable
from ..knowledge.stats_provider import AugmentStatsProvider, NullProvider
from .ideas import line, part
from .reroll_policy import (
    EvidenceLevel,
    PoolDistribution,
    RerollAdvice,
    RerollState,
    RerollTuning,
    build_advice,
    is_fabricated,
    select_pool_members,
    slot_views,
    tailoring_weight,
)
from .scoring import (
    BaseScorer,
    BoardFitScorer,
    ComponentScore,
    EconFitScorer,
    ItemFitScorer,
    PlanFitScorer,
    PlanProfile,
    PlanSettings,
    ScoringConfig,
    TempoFitScorer,
)
from .scoring.core_fit import NAME as CORE_FIT
from .scoring.plan_fit import econ_scarce_part
from .scoring.tempo_fit import tempo_score
from .scoring.augment_combos import ComboTable
from .scoring.plan_label import FAST, FAST9, GROUP_LABELS, GROUP_PLANS, GROUPS, OFF_PLAN, PENALTY_PLANS, REROLL, PlanLabelTable
from .scoring.core_fit import CoreFit, CoreFitSettings

# Nhom nhan cua loi -> ten huong trong cau "Khong hop <huong>: loi nay danh cho ...".
OFF_PLAN_TARGET = {FAST9: "Fast 9", FAST: "Fast 8 hoặc Fast 9", REROLL: "Reroll"}
OFF_PLAN_FLEX = "lõi ngẫu nhiên, hợp khi chưa chốt bài"

@dataclass
class AugmentChoice:
    """Mot o augment tren man hinh chon.

    `api_names` co the co NHIEU phan tu: do la mot cap map mo ma nhan dang
    khong tach duoc. Khong phai loi - la gioi han du lieu, va advisor phai
    hien thi ca hai.
    """

    api_names: list[str]
    confidence: float = 1.0
    display_name: str = ""
    # O tren man hinh (0-2). None = dung vi tri trong danh sach. Phai co khi
    # danh sach bo o chua doc duoc, neu khong chi so bi don va tro sai o.
    slot: int | None = None

    @property
    def ambiguous(self) -> bool:
        return len(self.api_names) > 1

    @classmethod
    def from_match(cls, match: MatchResult, confidence: float = 1.0) -> "AugmentChoice":
        """Doi ket qua khop ten cua AugmentCatalog thanh mot o lua chon."""
        return cls(
            api_names=[a.api_name for a in match.candidates],
            confidence=confidence,
            display_name=match.candidates[0].name if match.candidates else "",
        )


@dataclass
class ScoredAugment:
    """Mot augment da cham diem, kem diem tung thanh phan va ly do."""

    api_name: str
    name: str
    total: float
    components: dict[str, ComponentScore]
    ambiguous: bool = False
    choice_index: int = 0
    confidence: float = 1.0

    @property
    def reasons(self) -> list[str]:
        """Ly do cua cac thanh phan CO TIN HIEU, xep theo dong gop giam dan.

        Bo qua thanh phan trung tinh: "khong co tin hieu" khong phai ly do de
        chon hay khong chon, hien ra chi lam loang cai dang thuc su chi phoi.
        """
        informative = [c for c in self.components.values() if not c.is_neutral and c.reason]
        informative.sort(key=lambda c: abs(c.score - 0.5), reverse=True)
        out = [c.reason for c in informative]
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "api_name": self.api_name,
            "name": self.name,
            "total": round(self.total, 4),
            "ambiguous": self.ambiguous,
            "confidence": self.confidence,
            "components": {
                k: {"score": round(v.score, 4), "reason": v.reason, "detail": v.detail}
                for k, v in self.components.items()
            },
        }


@dataclass
class Ranking:
    """Ket qua xep hang cho mot man chon augment."""

    entries: list[ScoredAugment] = field(default_factory=list)
    weights: dict[str, float] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.entries)

    def __iter__(self):
        return iter(self.entries)

    @property
    def top(self) -> ScoredAugment | None:
        return self.entries[0] if self.entries else None

    @property
    def order(self) -> list[str]:
        """Thu tu apiName."""
        return [e.api_name for e in self.entries]

    def component_scores(self) -> dict[str, dict[str, float]]:
        """Bang diem thanh phan cho ScenarioLogger (SPEC 12.0)."""
        return {
            e.api_name: {k: round(v.score, 4) for k, v in e.components.items()}
            for e in self.entries
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "weights": self.weights,
            "ranking": [e.to_dict() for e in self.entries],
        }


@dataclass
class PlanLine:
    """Mot dong goi y theo huong: "<huong> -> lay <augment>".

    `plans` co nhieu phan tu khi nhieu huong cung ra mot augment - khi do
    overlay gop thanh mot dong thay vi lap lai.
    """

    plans: list[PlanProfile]
    entry: ScoredAugment
    plan_fit: ComponentScore
    warnings: list[str] = field(default_factory=list)
    # Thuong manh core / chap loi cua huong dau tien (None = CoreFit tat).
    core_fit: ComponentScore | None = None

    @property
    def label(self) -> str:
        return " / ".join(p.label for p in self.plans)

    def to_dict(self) -> dict[str, Any]:
        return {
            "plans": [p.key for p in self.plans],
            "label": self.label,
            "api_name": self.entry.api_name,
            "name": self.entry.name,
            "total": round(self.entry.total, 4),
            "plan_fit": {"score": round(self.plan_fit.score, 4), "reason": self.plan_fit.reason},
            "warnings": self.warnings,
            **({"core_fit": {"score": round(self.core_fit.score, 4), "reason": self.core_fit.reason,
                             "detail": self.core_fit.detail}} if self.core_fit else {}),
        }


@dataclass
class CardLabel:
    """Nhan huong tren MOT the: "<Fast8/9|Reroll>" (docs/directional-augment/plan-labels.md).

    Moi nhom nhan co toi da mot the, va chi the THUOC VE nhom theo ban chat loi.
    """

    group: str
    label: str
    entry: ScoredAugment
    total: float
    plan_key: str

    def to_dict(self) -> dict[str, Any]:
        return {"group": self.group, "label": self.label, "api_name": self.entry.api_name,
                "total": round(self.total, 4), "plan": self.plan_key}


@dataclass
class PlanAdvice:
    """Ket qua `rank_by_plan`: mot xep hang cho moi huong, cac dong da gop va nhan tren the."""

    rankings: dict[str, Ranking] = field(default_factory=dict)
    plan_fits: dict[str, dict[str, ComponentScore]] = field(default_factory=dict)
    lines: list[PlanLine] = field(default_factory=list)
    cards: list[CardLabel] = field(default_factory=list)
    # Huong dang thieu vang o vong nay (plan-shortage.md): plan key -> PlanShortage. Khong thieu = khong co khoa.
    shortages: dict[str, Any] = field(default_factory=dict)

    def top_for(self, plan_key: str) -> str | None:
        ranking = self.rankings.get(plan_key)
        return ranking.top.api_name if ranking and ranking.top else None

    def to_dict(self) -> dict[str, Any]:
        return {"lines": [line.to_dict() for line in self.lines],
                "cards": [card.to_dict() for card in self.cards],
                "shortages": {k: s.to_dict() for k, s in self.shortages.items()}}


def item_grants_by_level(advisor: "AugmentAdvisor", api: str) -> bool:
    """Loi co dong tang do theo cap trong bang da duyet (nhom "cap")."""
    table = getattr(advisor.scorers["item_fit"], "grants", None)
    return table is not None and table.has_level(api)


class AugmentAdvisor:
    """Tong hop 5 thanh phan thanh mot xep hang co giai thich."""

    def __init__(
        self,
        features: FeatureTable | None = None,
        stats: AugmentStatsProvider | None = None,
        config: ScoringConfig | None = None,
        core_table: CoreTable | None = None,
        combos: ComboTable | None = None,
        plan_labels: PlanLabelTable | None = None,
        item_grants: ItemGrantTable | None = None,
    ) -> None:
        self.features = features or FeatureTable.empty()
        self.stats = stats or NullProvider()
        self.config = config or ScoringConfig.default()
        # Bang do core (docs/item-reading/plan-item-fit.md). None = CoreFit tat,
        # rank_by_plan() nhu truoc.
        self.core_table = core_table
        # Bang combo loi (docs/directional-augment/augment-combos.md). None = tat.
        self.combos = combos
        # Bang gan tay nhan huong tren the (data/augment_plan_labels.json). Rong = chi luat chung.
        self.plan_labels = plan_labels or PlanLabelTable()

        self.scorers = {
            "base": BaseScorer(self.stats, self.config),
            "board_fit": BoardFitScorer(self.config),
            "econ_fit": EconFitScorer(self.config),
            # Bang so luong do da duyet (data/augment_item_grants.json). None = cach tinh cu theo item_grants.
            "item_fit": ItemFitScorer(self.config, item_grants),
            "tempo_fit": TempoFitScorer(self.config),
        }

    # -- cham diem ---------------------------------------------------------

    def score_one(self, api_name: str, state: GameState) -> tuple[float, dict[str, ComponentScore]]:
        """Cham diem MOT augment. Tra ve (tong co trong so, diem tung thanh phan)."""
        feature: AugmentFeature | None = self.features.get(api_name)
        components = {
            name: scorer(api_name, feature, state) for name, scorer in self.scorers.items()
        }
        total = sum(
            self.config.weight(name) * comp.score for name, comp in components.items()
        )
        # Cau nhac 3-2 "chua co loi kinh te" (khong doi diem): xem econ_scarce_part.
        scarce = econ_scarce_part(feature, [f for f in (self.features.get(a) for a in state.augments) if f], state)
        if scarce and "econ_fit" in components:
            econ = components["econ_fit"]
            components["econ_fit"] = replace(econ, reason=line(econ.reason, scarce))
        return total, components

    def rank(
        self, choices: Sequence[AugmentChoice | MatchResult | str], state: GameState
    ) -> Ranking:
        """Xep hang cac lua chon tren man chon augment.

        Nhan ca ba dang dau vao vi ba tang goi no khac nhau: reader tra ve
        MatchResult, test viet thang apiName, orchestrator dung AugmentChoice.
        """
        normalized = [_as_choice(c) for c in choices]
        entries: list[ScoredAugment] = []

        for idx, choice in enumerate(normalized):
            for api_name in choice.api_names:
                total, components = self.score_one(api_name, state)
                feature = self.features.get(api_name)
                entries.append(
                    ScoredAugment(
                        api_name=api_name,
                        name=(feature.name if feature else choice.display_name) or api_name,
                        total=total,
                        components=components,
                        ambiguous=choice.ambiguous,
                        choice_index=idx if choice.slot is None else choice.slot,
                        confidence=choice.confidence,
                    )
                )

        # Sap xep on dinh: diem giam dan, hoa thi giu thu tu apiName de ket qua
        # tai lap duoc 100% - ablation study can dieu do.
        entries.sort(key=lambda e: (-e.total, e.api_name))
        return Ranking(entries, dict(self.config.weights))

    # -- goi y theo huong (directional augment) ----------------------------

    def rank_by_plan(
        self,
        choices: Sequence[AugmentChoice | MatchResult | str],
        state: GameState,
        plans: Sequence[PlanProfile] | None = None,
    ) -> PlanAdvice:
        """Xep hang MOT LAN CHO MOI HUONG, roi gop cac huong ra cung augment.

        Diem theo huong = tong cua `rank()` + w * (plan_fit - 0.5) + combo + thieu tien
        (`shortage_delta`, docs/directional-augment/plan-shortage.md). Cong lech
        khoi trung tinh thay vi them mot trong so moi: huong khong co y kien
        (0.5) thi thu tu dung bang `rank()`, va `rank()` khong doi mot byte.
        Loi da cam (`state.augments`) di vao plan_fit qua luong kinh te da cam (luat "no suc manh" da bo 2026-12-16).

        Co bang do core thi cong them w_core * thuong manh core cua huong; loi bi
        "chap loi" (lech AD/AP voi moi comp ung vien) thi diem huong bi nhan voi
        `off_damage_factor`.
        """
        settings = PlanSettings.from_config(self.config)
        plans = list(plans if plans is not None else settings.plans)
        scorer = PlanFitScorer(settings, self.combos)
        core_settings = CoreFitSettings.from_config(self.config)
        core = (CoreFit(self.core_table, core_settings)
                if self.core_table is not None and core_settings.enabled else None)
        base = self.rank(choices, state)
        held = [f for f in (self.features.get(a) for a in state.augments) if f is not None]
        # Phat lech huong theo tung loi (data/augment_plan_labels.json): api -> {huong: phat}.
        off_plan = {e.api_name: rule for e in base.entries
                    if (rule := self.plan_labels.off_plan_penalties(
                        e.api_name, self.features.get(e.api_name), state.stage_number)) is not None}

        # Phan tempo_fit do MAU/nhip day (so voi luc khong cap bach): huong `calm_tempo` bo no khi thieu tien.
        # Khong phu thuoc huong -> tinh MOT lan moi loi, va chi khi co huong nao dung.
        tempo_deltas: dict[str, float] = {}
        if any(p.shortage.calm_tempo for p in plans):
            for e in base.entries:
                feature = self.features.get(e.api_name)
                tempo = e.components.get("tempo_fit")
                if tempo is not None and feature is not None:
                    tempo_deltas[e.api_name] = self.config.weight("tempo_fit") * (
                        tempo.score - tempo_score(feature.tempo, 0.0))

        advice = PlanAdvice()
        for plan in plans:
            if (short := settings.shortage_of(state, plan)) is not None:
                advice.shortages[plan.key] = short
            fits: dict[str, ComponentScore] = {}
            entries: list[ScoredAugment] = []
            for e in base.entries:
                feature = self.features.get(e.api_name)
                rule = off_plan.get(e.api_name)
                tempo_delta = tempo_deltas.get(e.api_name, 0.0)
                components = dict(e.components)
                tempo_shift = 0.0
                tempo = components.get("tempo_fit")
                if plan.key == "reroll" and tempo is not None and tempo.detail.get("pace_delta"):
                    # Reroll giu cap thap co y (nguoi choi 2026-12-14): DIEM khong tinh cham nhip len cap.
                    # Viewmodel lay ly do tu xep hang chung: component cua huong mang chu khong cham cap, kem chu
                    # chung (`general_reason`) de viewmodel thay dung cau do tren the.
                    calm = self.scorers["tempo_fit"](e.api_name, feature, state, ignore_pace=True)
                    components["tempo_fit"] = ComponentScore(
                        calm.name, calm.score, calm.reason, {**calm.detail, "general_reason": str(tempo.reason)})
                    tempo_shift = self.config.weight("tempo_fit") * (calm.score - tempo.score)
                    if e.api_name in tempo_deltas:
                        tempo_delta = self.config.weight("tempo_fit") * (calm.score - tempo_score(feature.tempo, 0.0))
                item = components.get("item_fit")
                if plan.key == "reroll" and item is not None and item_grants_by_level(self, e.api_name):
                    # Loi tang do theo cap (nhom "cap"): Reroll khong len cap theo nhip -> he so co dinh theo cap
                    # (src/knowledge/item_grants.py `reroll_level`), thay item_fit cua xep hang chung.
                    rr = self.scorers["item_fit"](e.api_name, feature, state, reroll=True)
                    components["item_fit"] = rr
                    tempo_shift += self.config.weight("item_fit") * (rr.score - item.score)
                fit = scorer(e.api_name, feature, state, plan, held, skip_only_plans=rule is not None,
                             gold_now=self.plan_labels.gold_now(e.api_name), tempo_delta=tempo_delta)
                fits[e.api_name] = fit
                total = (e.total + tempo_shift + settings.weight * (fit.score - 0.5)
                         + float(fit.detail.get("combo_delta") or 0.0)
                         + float(fit.detail.get("shortage_delta") or 0.0))
                components[fit.name] = fit
                if core is not None:
                    cf = core(e.api_name, feature, state, plan.key, plan.label)
                    components[cf.name] = cf
                    if cf.detail.get("off_damage"):
                        # Loi chi hoi nghieng (carry_lean < 1): tru nhe, 1 - s*(1 - factor); s = 1 -> factor.
                        s = float(cf.detail.get("off_damage_strength", 1.0))
                        total *= (core_settings.off_damage_factor if s >= 1.0
                                  else 1.0 - s * (1.0 - core_settings.off_damage_factor))
                    else:
                        total += core_settings.weight * float(cf.detail.get("bonus") or 0.0)
                penalty = rule.get(plan.key) if rule is not None else None
                if penalty:
                    # Loi lech huong nay: tru `penalty` cua ca tong (sau core_fit), cung dang voi off_damage_factor.
                    keep = 1.0 - penalty
                    total *= keep
                    group = self.plan_labels.group(e.api_name, feature, state.stage_number)
                    # Khong nhom + bi tru o MOI huong = loi chi hop nguoi chua chot bai (nhom Van Menh, quyet-dinh.md #1).
                    flex = group is None and set(rule) == set(PENALTY_PLANS)
                    if flex:
                        text = f"Không hợp {plan.label}: {OFF_PLAN_FLEX}"
                    else:
                        target = OFF_PLAN_TARGET.get(group or "", "hướng khác")
                        text = f"Không hợp {plan.label}: dành cho {target}"
                    components[OFF_PLAN] = ComponentScore(
                        OFF_PLAN, keep, part("off_plan", text, plan=plan.label),
                        {"penalty": penalty, "plan": plan.key, "flex": flex})
                entries.append(
                    ScoredAugment(
                        api_name=e.api_name,
                        name=e.name,
                        total=total,
                        components=components,
                        ambiguous=e.ambiguous,
                        choice_index=e.choice_index,
                        confidence=e.confidence,
                    )
                )
            entries.sort(key=lambda x: (-x.total, x.api_name))
            weights = {**base.weights, "plan_fit": settings.weight}
            if core is not None:
                weights["core_fit"] = core_settings.weight
            advice.rankings[plan.key] = Ranking(entries, weights)
            advice.plan_fits[plan.key] = fits

        by_api: dict[str, PlanLine] = {}
        for plan in plans:
            top = advice.rankings[plan.key].top
            if top is None:
                continue
            fit = advice.plan_fits[plan.key][top.api_name]
            line = by_api.get(top.api_name)
            if line is None:
                line = by_api[top.api_name] = PlanLine([plan], top, fit,
                                                       core_fit=top.components.get(CORE_FIT))
                advice.lines.append(line)
            else:
                line.plans.append(plan)
            # Cung mot loi o nhieu huong -> canh bao giong nhau chi hien mot lan.
            for warning in fit.detail.get("warnings") or ():
                if warning not in line.warnings:
                    line.warnings.append(warning)
        advice.cards = self._card_labels(advice, base, state.stage_number)
        return advice

    def _card_labels(self, advice: PlanAdvice, base: Ranking, stage: int) -> list[CardLabel]:
        """Nhan tren the theo BAN CHAT loi, khong theo huong nao cho diem cao nhat.

        Buoc 1: moi loi thuoc nhom Fast8/9, Reroll hoac khong nhan (`PlanLabelTable`).
        Buoc 2: moi nhom chi hien MOT the - the thuoc nhom co tong diem cao nhat
        (hai the khac nhom -> hien ca hai).
        Nhom khong co the nao thuoc ve thi khong hien (bo nhan muon 2026-12-05,
        docs/directional-augment/plan-selector.md).
        Tong diem cua nhom = tong cao nhat cua loi do trong cac huong cua nhom
        (`GROUP_PLANS`); diem va xep hang tung huong khong doi.
        """
        def group_total(api_name: str, group: str) -> tuple[float, str] | None:
            best: tuple[float, str] | None = None
            for key in GROUP_PLANS[group]:
                ranking = advice.rankings.get(key)
                entry = next((e for e in ranking.entries if e.api_name == api_name), None) if ranking else None
                if entry is not None and (best is None or entry.total > best[0]):
                    best = (entry.total, key)
            return best

        out: list[CardLabel] = []
        for group in GROUPS:
            candidates: list[tuple[float, int, str, ScoredAugment, str]] = []
            for e in base.entries:
                if self.plan_labels.group(e.api_name, self.features.get(e.api_name), stage) != group:
                    continue
                scored = group_total(e.api_name, group)
                if scored is not None:
                    candidates.append((scored[0], e.choice_index, e.api_name, e, scored[1]))
            if not candidates:
                continue
            total, _, _, entry, plan_key = min(candidates, key=lambda c: (-c[0], c[1], c[2]))
            out.append(CardLabel(group, GROUP_LABELS[group], entry, total, plan_key))
        return out

    # -- reroll (SPEC 3.5.5) -----------------------------------------------

    def pool_distribution(
        self,
        tier: int,
        state: GameState,
        exclude: Iterable[str] = (),
        tuning: RerollTuning | None = None,
    ) -> PoolDistribution:
        """Phan bo diem cua ca MOT BAC augment duoi trang thai hien tai.

        Goi MOT LAN moi man chon augment roi cache lai. Do duoc tren may nay:
        1.39 ms p50 / 2.18 ms p95 cho bac dong nhat (N=132) - vua ngan sach
        5 ms. Cham ca 254 augment thi 4.5 ms p50 / 12.2 ms p95, tuc VO ngan
        sach: luon phai loc theo bac truoc, dung bao gio quet ca bang.

        Pool = cung bac VA (khi `pool_by_offer_round` bat) chao o luot hien tai.
        `exclude` (the dang hien + the da dot) duoc tru SAU khi chon pool: the
        dang hien hien nhien thuoc luot nay, con the da dot ma khong chao o luot
        nay thi bo loc da loai san - tru hai lan cung khong sai.
        `tuning` truyen vao de ablation ep co ma khong sua file config.
        """
        skip = {str(x) for x in exclude}
        tuning = tuning or RerollTuning.from_config(self.config)
        members, scope, offer_round = select_pool_members(
            [(a, f) for a, f in self.features.features.items() if f.tier == tier],
            state.stage_number,
            tuning,
        )
        active = state.active_traits or {}

        rows: list[tuple[float, float, str]] = []
        sample_n = 0
        n_measured = 0
        n_ordinal = 0
        sources: set[str] = set()

        for api_name, feature in members:
            if api_name in skip:
                continue
            total, _ = self.score_one(api_name, state)
            rows.append((total, tailoring_weight(feature, active, tuning.tailoring_beta), api_name))
            stats = self.stats.get(api_name)
            if stats is not None:
                sample_n += int(stats.sample_n)
                sources.add(stats.source)
                if stats.is_evidence and not is_fabricated(stats.source):
                    n_measured += 1
                elif stats.is_ordinal:
                    n_ordinal += 1

        # Sap theo diem, hoa thi theo apiName - de ket qua tai lap 100%.
        rows.sort(key=lambda r: (r[0], r[2]))
        total_w = sum(r[1] for r in rows) or 1.0

        if n_measured:
            evidence: EvidenceLevel = "measured"
        elif n_ordinal:
            evidence = "ordinal"
        else:
            evidence = "uncalibrated"

        return PoolDistribution(
            tier=tier,
            scores=tuple(r[0] for r in rows),
            weights=tuple(r[1] / total_w for r in rows),
            api_names=tuple(r[2] for r in rows),
            source=",".join(sorted(sources)) or getattr(self.stats, "name", "unknown"),
            sample_n=sample_n,
            is_evidence=evidence == "measured",
            evidence=evidence,
            scope=scope,
            offer_round=offer_round,
        )

    def advise_reroll(
        self,
        ranking: Ranking,
        state: GameState,
        rerolls: RerollState | None = None,
        pool: PoolDistribution | None = None,
    ) -> RerollAdvice:
        """Mot buoc: nen doi the nao, hay chot the nao.

        Goi lai sau moi lan doi - `ranking` va `rerolls` moi phan anh man hinh
        moi. `pool` truyen vao de tai su dung cache giua cac buoc trong cung
        mot man; None thi tu dung.
        """
        rerolls = rerolls or RerollState()
        views = slot_views(ranking)
        tuning = RerollTuning.from_config(self.config)

        if pool is None:
            exclude = {a for v in views for a in v.api_names}
            if tuning.burn_on_reveal:
                exclude |= set(rerolls.burned)
            pool = self.pool_distribution(self._offered_tier(ranking), state, exclude, tuning)

        return build_advice(views, rerolls, pool, tuning, state.stage_number)

    def advise_reroll_by_plan(
        self,
        plans: PlanAdvice,
        ranking: Ranking,
        state: GameState,
        rerolls: RerollState | None = None,
    ) -> dict[str, RerollAdvice]:
        """Khuyen nghi DOI/CHON cho tung huong: o lay diem tu `plans.rankings[huong]`, ky vong cua pool
        cung cham theo huong do (nguoi choi da chon huong thi "doi the" phai hoi: the moi co tot hon THEO HUONG DO).

        Pool (tap loi, trong so tailoring, the da tru) giu nguyen nhu `advise_reroll`; chi diem duoc cham lai bang
        `rank_by_plan` MOT LAN cho ca pool (moi huong cung mot lan chay). Thieu huong nao thi khong co khoa do.
        """
        rerolls = rerolls or RerollState()
        tuning = RerollTuning.from_config(self.config)
        exclude = {a for v in slot_views(ranking) for a in v.api_names}
        if tuning.burn_on_reveal:
            exclude |= set(rerolls.burned)
        pool = self.pool_distribution(self._offered_tier(ranking), state, exclude, tuning)

        weight_of = dict(zip(pool.api_names, pool.weights))
        plan_pool = self.rank_by_plan(list(pool.api_names), state) if pool.api_names else None
        out: dict[str, RerollAdvice] = {}
        for key, plan_ranking in plans.rankings.items():
            pool_k = pool
            if plan_pool is not None and key in plan_pool.rankings:
                rows = sorted((e.total, e.api_name) for e in plan_pool.rankings[key].entries)
                pool_k = replace(
                    pool,
                    scores=tuple(r[0] for r in rows),
                    weights=tuple(weight_of[r[1]] for r in rows),
                    api_names=tuple(r[1] for r in rows),
                    sigma=0.0,          # tinh lai theo diem cua huong (xem __post_init__)
                )
            out[key] = build_advice(slot_views(plan_ranking), rerolls, pool_k, tuning, state.stage_number)
        return out

    def _offered_tier(self, ranking: Ranking) -> int:
        """Bac dang duoc chao. Ca ba the mot chang cung mot bac (da doi chieu
        tren frame Set 18 that o 3-2), nhung van lay da so phong khi mot the
        khong co trong bang dac trung."""
        counts: dict[int, int] = {}
        for entry in ranking.entries:
            feature = self.features.get(entry.api_name)
            if feature and feature.tier:
                counts[feature.tier] = counts.get(feature.tier, 0) + 1
        if not counts:
            return 2
        return max(counts.items(), key=lambda kv: (kv[1], -kv[0]))[0]

    # -- trinh bay ---------------------------------------------------------

    def explain(self, ranking: Ranking) -> str:
        """Ket xuat dang van ban - dung cho CLI demo va log."""
        lines: list[str] = []
        caveats: list[str] = []
        for i, entry in enumerate(ranking, 1):
            flag = "  [KHÔNG PHÂN BIỆT ĐƯỢC]" if entry.ambiguous else ""
            lines.append(f"{i}. {entry.name}  ({entry.total:.3f}){flag}")
            for reason in entry.reasons:
                lines.append(f"     - {reason}")
            base = entry.components.get("base")
            caveat = str((base.detail or {}).get("caveat") or "") if base else ""
            if caveat and caveat not in caveats:
                caveats.append(caveat)
        # Xuat xu giong het nhau tren moi the nen in MOT lan o cuoi - nhung
        # van phai in: duong headless khong duoc mat rao chan trung thuc.
        lines.extend(f"({c})" for c in caveats)
        return "\n".join(lines)


def _as_choice(item: AugmentChoice | MatchResult | str) -> AugmentChoice:
    if isinstance(item, AugmentChoice):
        return item
    if isinstance(item, MatchResult):
        return AugmentChoice.from_match(item)
    return AugmentChoice([str(item)])


# --- CLI demo --------------------------------------------------------------


def _demo_state() -> GameState:
    """Mot the co that de doc: HP thap, stage 4-2, board AD, thieu trang bi."""
    from ..game_state.models import Champion

    return GameState(
        gold=32,
        level=7,
        hp=28,
        stage="4-2",
        board=[
            Champion(name="Carry", cost=4, star_level=2, items=["BFSword", "RecurveBow"],
                     position=(3, 3), traits=["Ravager"]),
            Champion(name="Tank", cost=2, star_level=2, items=["ChainVest"],
                     position=(0, 1), traits=["Vanguard"]),
        ],
        item_components=["BFSword"],
        active_traits={"Ravager": 3, "Vanguard": 2},
    )


def _force_utf8_stdout() -> None:
    """Ep stdout/stderr sang UTF-8 neu console dang dung codec hep hon."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    # Console Windows mac dinh la cp1252 -> moi reason string tieng Viet co
    # dau deu lam script chet bang UnicodeEncodeError. Reason string la san
    # pham chinh cua module nay, nen khong in duoc no la hong that.
    _force_utf8_stdout()

    ap = argparse.ArgumentParser(description="Demo Augment Advisor khong can game")
    ap.add_argument("--features", default="data/augment_features.json")
    ap.add_argument("--weights", default="config/scoring_weights.yaml")
    ap.add_argument("--stats-csv", default="data/augment_stats.csv")
    ap.add_argument("--tiers", default="data/augment_tiers.json")
    ap.add_argument("--augments", nargs="*", help="danh sach apiName can xep hang")
    ap.add_argument("--json", action="store_true", help="in JSON thay vi van ban")
    args = ap.parse_args(argv)

    from ..knowledge.stats_provider import default_provider

    features = (
        FeatureTable.load(args.features)
        if Path(args.features).exists()
        else FeatureTable.empty()
    )
    if not Path(args.weights).exists():
        raise FileNotFoundError(f"thiếu {args.weights}: không dùng trọng số mặc định cũ trong code")
    config = ScoringConfig.load(args.weights)
    advisor = AugmentAdvisor(
        features, default_provider(args.stats_csv, args.tiers), config
    )

    state = _demo_state()
    picks = args.augments or _pick_demo_augments(features)
    ranking = advisor.rank(picks, state)

    if args.json:
        print(json.dumps(ranking.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(f"Tình huống: {state.stage}, Máu {state.hp}, {state.gold} vàng, "
              f"tộc/hệ {state.active_traits}")
        print(advisor.explain(ranking))
    return 0


def _pick_demo_augments(features: FeatureTable, n: int = 3) -> list[str]:
    """Chon 3 augment khac loai de demo cho thay cac thanh phan tach nhau ra."""
    wanted = ["econ", "combat", "item"]
    picked: list[str] = []
    for category in wanted:
        for api, feat in sorted(features.features.items()):
            # So nhan CHINH (categories[0]) de 3 augment demo khac loai that su
            if feat.category == category and api not in picked:
                picked.append(api)
                break
    return picked[:n] or sorted(features.features)[:n]


if __name__ == "__main__":
    raise SystemExit(main())
