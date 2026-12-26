"""Thanh phan w4 - ItemFit: component duoc tang vs item dang thieu (SPEC 3.5.4).

Hai tin hieu nhan nhau:

    1. Augment tang bao nhieu do, quy ra manh (do da ghep / An = 2, manh = 1), nhan
       he so "dung duoc" theo kieu tra (duoc chon / co dinh / ngau nhien).
    2. Dang thieu hay du do so voi muc dien hinh cua stage.

Nguoi choi 2026-12-14 (audit-scoring cau 4): An la do (Xeng + manh) nen tinh nhu do
da ghep; de (anvil) = duoc chon; bo luat "ghep ngay voi manh cung loai dang le"
(trong game hai manh bat ky deu ghep duoc).

Bang tier (w1) da tinh gia tri mon do loi tang trong mot van DIEN HINH, nen
ItemFit chi cham phan LECH khoi muc do dien hinh cua stage (2026-12-12): it do
hon thi cong, nhieu do hon thi tru, dung muc thi trung tinh. Truoc do moi loi
tang do deu duoc cong (san 0.4) - tinh trung voi bac tier.
"""

from __future__ import annotations

from collections import Counter
from typing import Literal

from ...game_state.models import GameState
from ...knowledge import augment_phrasing, item_grants, vi_names
from ...knowledge.augment_features import CHOSEN_COMPONENT_GRANTS, GRANT_KIND, AugmentFeature
from ...knowledge.item_grants import ItemGrantTable
from .. import level_pace
from ..ideas import line, part
from .board_fit import component_key
from .econ_fit import DEFAULT_CURVE as ECON_STAGE_CURVE
from .types import ComponentScore, ScoringConfig, clamp01, neutral

NAME = "item_fit"


# De do da ghep/Artifact: nguoi choi chon mot trong vai mon (q = chosen), nhu de manh.
CHOSEN_COMPLETED_GRANTS = ("CompletedAnvil", "ArtifactAnvil")

# Kieu tra -> khoa he so "dung duoc" trong config `item_fit.usability`.
Usability = Literal["chosen", "fixed", "random_component", "random_completed", "random_emblem"]

# Truong `GameState.unread` khi chua doc duoc do: ItemFit trung tinh.
ITEMS_UNREAD = "items"
# Doc duoc do nhung con o khong nhan ra (ItemTracker.uncertain > 0): diem giu nguyen,
# cau chu KHONG ke so mon vi so do co the thieu.
ITEMS_PARTIAL = "items_partial"

DEFAULT_AMOUNT = {"component": 1.0, "completed": 2.0, "emblem": 2.0}
# Gia dinh cua nguoi choi (chua do): ngau nhien lap cho thieu kem hon do duoc chon.
DEFAULT_USABILITY = {"chosen": 1.0, "fixed": 1.0, "random_component": 0.9,
                     "random_completed": 0.8, "random_emblem": 0.8}


def grant_shape(grant: str, feature: AugmentFeature) -> tuple[str, Usability]:
    """(loai mon, kieu tra) cua mot key `item_grants`.

    Manh cu the (BFSword...) la co dinh; An gan toc/he cua chinh loi la co dinh, An khac la ngau nhien.
    """
    kind = GRANT_KIND.get(grant, "component")
    if grant in CHOSEN_COMPONENT_GRANTS or grant in CHOSEN_COMPLETED_GRANTS:
        return kind, "chosen"
    if grant not in GRANT_KIND:
        return "component", "fixed"
    if kind == "emblem":
        return kind, "fixed" if feature.trait_affinity else "random_emblem"
    return kind, "random_completed" if kind == "completed" else "random_component"


# Do dang cam dien hinh theo stage, tinh bang manh (do da ghep = 2). Trung vi
# 9 video dev doc bang bo doc that (2026-12-12): 2-1 ~3, 3-2 ~6, 4-2 ~12.
DEFAULT_TYPICAL_OWNED = {2: 3.0, 3: 6.0, 4: 12.0}


class ItemFitScorer:
    """Cham diem augment tang trang bi theo tinh trang item hien tai."""

    def __init__(self, config: ScoringConfig, grants: ItemGrantTable | None = None) -> None:
        tune = config.tune(NAME)
        # Bang so luong/thoi diem do da duyet (data/augment_item_grants.json). Loi co trong bang: v = luong do
        # sau he so tre / muc chuan theo bac (src/knowledge/item_grants.py); loi ngoai bang: cach cu ben duoi.
        self.grants = grants
        # Nhip len cap lay tu config da nap (cung nguon voi TempoFit); thieu -> bang trong config mac dinh.
        raw_ups = (config.tune("tempo_fit").get("level_ups") or {}).get("fast")
        self.level_ups = level_pace.parse(raw_ups) if raw_ups else None
        self.amount = {**DEFAULT_AMOUNT, **{k: float(v) for k, v in (tune.get("grant_amount") or {}).items()}}
        self.usability = {**DEFAULT_USABILITY, **{k: float(v) for k, v in (tune.get("usability") or {}).items()}}
        # Luong do (quy ra manh, da nhan q) de v = 1: mot do ghep hoac hai manh.
        self.full_amount = float(tune.get("full_value_amount", 2.0))
        typical = tune.get("typical_owned") or DEFAULT_TYPICAL_OWNED
        self.typical_owned = {int(k): float(v) for k, v in typical.items()}
        # Nhieu do hon dien hinh van con gia tri, nen muc tru toi da nho hon muc cong.
        self.min_deviation = float(tune.get("min_deviation", -0.5))
        # Phan "gia tri dien hinh theo stage" giong EconFit (2026-12-25, bien the b2): EconFit cong khoan co dinh
        # theo duong stage cho loi kinh te, nen loi tang do cung phai cong nhu vay, neu khong kinh te duoc dem
        # hai lan (tier + EconFit) con do chi mot lan. Nhan w_econ/w_item de dong gop vao diem cuoi bang EconFit.
        self.stage_curve = [float(x) for x in (config.tune("econ_fit").get("stage_curve") or ECON_STAGE_CURVE)]
        w_econ, w_item = config.weights.get("econ_fit"), config.weights.get("item_fit")
        # Tat EconFit (ablation) -> tat luon phan nay: no chi de can voi EconFit.
        self.stage_scale = (w_econ or 0.0) / w_item if w_item else 0.0
        # Loi manh len theo so do dang cam (Sweet Treats...): dao dau do lech.
        self.scales_with_items = set(tune.get("scales_with_items") or ())

    def typical(self, state: GameState) -> float:
        """Do dien hinh cua stage; stage ngoai bang lay stage gan nhat."""
        stage = state.stage_number
        nearest = min(self.typical_owned, key=lambda s: abs(s - stage))
        return self.typical_owned[nearest]

    def deviation(self, state: GameState) -> float:
        """Thieu do so voi dien hinh: 1.0 trang tay, 0 dung muc, am khi du hon.

        Item da ghep tinh bang 2 component vi no dung 2 component that.
        """
        owned = len(state.item_components) + 2 * len(state.completed_items)
        typical = self.typical(state)
        return max(self.min_deviation, min(1.0, (typical - owned) / typical))

    def stage_coefficient(self, state: GameState) -> float:
        """He so stage cua EconFit (cung duong cong), dung cho phan gia tri dien hinh."""
        return self.stage_curve[min(max(state.stage_number - 1, 0), len(self.stage_curve) - 1)]

    def reviewed_value(self, api_name: str, feature: AugmentFeature, state: GameState, reroll: bool) -> float | None:
        """v tu bang da duyet, chon loi o vong hien tai; None khi loi khong co trong bang."""
        rows = self.grants.get(api_name) if self.grants is not None else None
        if rows is None:
            return None
        rules = self.grants.rules
        pick = (state.stage_number, state.round_number)

        def level_delay(level: int) -> int | None:
            # Nhom "cap": nhan khi len `level` theo nhip Fast (bang level_ups); khong co moc -> khong nhan.
            at = level_pace.reach_round(level, "fast", self.level_ups)
            if at is None:
                return None
            return max(0, item_grants.pick_index(at, rules) - item_grants.pick_index(pick, rules))

        cap = float(rules["cap"].get(str(feature.tier), rules["cap"]["2"]))
        return min(1.0, item_grants.total(rows, pick, rules, level_delay=level_delay, reroll=reroll) / cap)

    def __call__(
        self, api_name: str, feature: AugmentFeature | None, state: GameState, reroll: bool = False
    ) -> ComponentScore:
        if feature is None:
            return neutral(NAME, part("no_feature", "Không có dữ liệu về lõi này"))
        if not feature.item_grants:
            return neutral(NAME, part("item_no_grant", "Không tặng trang bị"))
        if ITEMS_UNREAD in state.unread:
            return neutral(NAME, part("items_unread", "Chưa đọc được trang bị"))

        held = Counter(component_key(c) for c in state.item_components)
        total = 0.0
        best_part = 0.0
        best_reason = ""

        # Ten cu the thay cho loai mon chung (#15, #16): chi doi chu, item_grants giu nguyen cho diem.
        named = augment_phrasing.of(api_name).grant
        for grant in feature.item_grants:
            kind, how = grant_shape(grant, feature)
            amount = self.amount.get(kind, 1.0) * self.usability.get(how, 1.0)
            total += amount
            shown = (named or vi_names.item(grant)) if grant in GRANT_KIND else vi_names.item(grant)
            if amount > best_part:
                best_part, best_reason = amount, part("item_grant", f"Tặng {shown}", item=shown)
        # v = luong do quy ra manh / 2, chan 1: mot do ghep hoac hai manh = 1, mot manh = 0.5.
        best_value = min(1.0, total / self.full_amount) if self.full_amount else 0.0
        reviewed = self.reviewed_value(api_name, feature, state, reroll)
        if reviewed is not None:
            best_value = reviewed

        deviation = self.deviation(state)
        scales = api_name in self.scales_with_items
        if scales:
            deviation = max(self.min_deviation, -deviation)
        typical_part = self.stage_scale * best_value * (self.stage_coefficient(state) - 0.5)
        score = clamp01(0.5 + typical_part + 0.5 * best_value * deviation)

        if scales:
            best_reason = line(best_reason, part("item_scales", "mạnh lên theo số trang bị đang có"), sep=", ")
        elif ITEMS_PARTIAL not in state.unread:
            # Chi noi so mon khi do doc duoc tron ven; lech dien hinh noi bang chu, khong "~12".
            done, parts = len(state.completed_items), len(state.item_components)
            raw = self.deviation(state)
            # "đã dư" nghe nhu lang phi (#13): noi "nhiều hơn thường lệ".
            word, have = ("đang thiếu trang bị", "short") if raw >= 0.25 else (
                ("đang nhiều trang bị hơn thường lệ", "surplus") if raw <= -0.25 else ("đang đủ trang bị", "enough"))
            best_reason = line(best_reason, part(
                f"item_have_{have}", f"{word} ({done} hoàn chỉnh, {parts} thành phần)",
                completed=done, components=parts), sep=", ")
        return ComponentScore(
            NAME,
            score,
            best_reason,
            {
                "grants": feature.item_grants,
                "value": round(best_value, 3),
                "reviewed": reviewed is not None,
                "deviation": round(deviation, 3),
                "components_held": dict(held),
            },
        )
