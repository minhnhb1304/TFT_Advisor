"""Thanh phan w4 - ItemFit: component duoc tang vs item dang thieu (SPEC 3.5.4).

Hai tin hieu nhan nhau:

    1. Augment tang thu gi (component cu the / component bat ky / item hoan chinh).
    2. Board dang doi kem den dau - va DAC BIET la co component nao dang le loi
       cho du mot cai nua de ghep thanh item hay khong.

Y thu hai la thu mot bang stats tinh khong bao gio noi duoc: gia tri cua "mot
Kiem" phu thuoc vao viec ban da co san mot Kiem hay chua.

Bang tier (w1) da tinh gia tri mon do loi tang trong mot van DIEN HINH, nen
ItemFit chi cham phan LECH khoi muc do dien hinh cua stage (2026-12-12): it do
hon thi cong, nhieu do hon thi tru, dung muc thi trung tinh. Truoc do moi loi
tang do deu duoc cong (san 0.4) - tinh trung voi bac tier.
"""

from __future__ import annotations

from collections import Counter

from ...game_state.models import GameState
from ...knowledge.augment_features import GRANT_KIND, AugmentFeature
from .board_fit import component_key
from .types import ComponentScore, ScoringConfig, clamp01, neutral

NAME = "item_fit"

GENERIC_GRANTS = {k for k, kind in GRANT_KIND.items() if kind in ("component", "emblem")}
COMPLETED_GRANTS = {k for k, kind in GRANT_KIND.items() if kind == "completed"}

# Truong `GameState.unread` khi chua doc duoc do: ItemFit trung tinh.
ITEMS_UNREAD = "items"

# Do dang cam dien hinh theo stage, tinh bang manh (do da ghep = 2). Trung vi
# 9 video dev doc bang bo doc that (2026-12-12): 2-1 ~3, 3-2 ~6, 4-2 ~12.
DEFAULT_TYPICAL_OWNED = {2: 3.0, 3: 6.0, 4: 12.0}


class ItemFitScorer:
    """Cham diem augment tang trang bi theo tinh trang item hien tai."""

    def __init__(self, config: ScoringConfig) -> None:
        tune = config.tune(NAME)
        self.exact = float(tune.get("exact_component", 1.0))
        self.generic = float(tune.get("generic_component", 0.6))
        self.completed = float(tune.get("completed_item", 0.8))
        typical = tune.get("typical_owned") or DEFAULT_TYPICAL_OWNED
        self.typical_owned = {int(k): float(v) for k, v in typical.items()}
        # Nhieu do hon dien hinh van con gia tri, nen muc tru toi da nho hon muc cong.
        self.min_deviation = float(tune.get("min_deviation", -0.5))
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

    def __call__(
        self, api_name: str, feature: AugmentFeature | None, state: GameState
    ) -> ComponentScore:
        if feature is None:
            return neutral(NAME, "Không có dữ liệu đặc trưng cho augment này")
        if not feature.item_grants:
            return neutral(NAME, "Không tặng trang bị — không tính điểm trang bị")
        if ITEMS_UNREAD in state.unread:
            return neutral(NAME, "Chưa đọc được đồ — không tính điểm trang bị")

        held = Counter(component_key(c) for c in state.item_components)
        best_value = 0.0
        best_reason = ""

        for grant in feature.item_grants:
            if grant in COMPLETED_GRANTS:
                value, reason = self.completed, "Tặng item hoàn chỉnh"
            elif grant in GENERIC_GRANTS:
                value, reason = self.generic, f"Tặng trang bị dạng {grant}"
            elif held.get(component_key(grant), 0) % 2 == 1:
                # Dang le loi mot cai - them cai nua la ghep duoc ngay.
                value = self.exact
                reason = f"Tặng {grant} — đang lẻ đúng 1 cái, ghép được ngay"
            else:
                value = self.exact * 0.75
                reason = f"Tặng {grant} — component cụ thể, dùng được"

            if value > best_value:
                best_value, best_reason = value, reason

        deviation = self.deviation(state)
        if api_name in self.scales_with_items:
            deviation = max(self.min_deviation, -deviation)
            best_reason += " — mạnh lên theo số đồ đang cầm"
        score = clamp01(0.5 + 0.5 * best_value * deviation)

        context = (
            f"đang có {len(state.item_components)} mảnh + "
            f"{len(state.completed_items)} item hoàn chỉnh, "
            f"điển hình ở stage {state.stage_number} ~{self.typical(state):g} mảnh"
        )
        return ComponentScore(
            NAME,
            score,
            f"{best_reason} ({context})",
            {
                "grants": feature.item_grants,
                "deviation": round(deviation, 3),
                "components_held": dict(held),
            },
        )
