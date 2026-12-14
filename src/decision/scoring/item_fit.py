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
from ...knowledge import augment_phrasing, vi_names
from ...knowledge.augment_features import GRANT_KIND, AugmentFeature
from ..ideas import line, part
from .board_fit import component_key
from .types import ComponentScore, ScoringConfig, clamp01, neutral

NAME = "item_fit"

GENERIC_GRANTS = {k for k, kind in GRANT_KIND.items() if kind in ("component", "emblem")}
COMPLETED_GRANTS = {k for k, kind in GRANT_KIND.items() if kind == "completed"}

# Truong `GameState.unread` khi chua doc duoc do: ItemFit trung tinh.
ITEMS_UNREAD = "items"
# Doc duoc do nhung con o khong nhan ra (ItemTracker.uncertain > 0): diem giu nguyen,
# cau chu KHONG ke so mon vi so do co the thieu.
ITEMS_PARTIAL = "items_partial"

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
            return neutral(NAME, part("no_feature", "Không có dữ liệu về lõi này"))
        if not feature.item_grants:
            return neutral(NAME, part("item_no_grant", "Không tặng trang bị"))
        if ITEMS_UNREAD in state.unread:
            return neutral(NAME, part("items_unread", "Chưa đọc được trang bị"))

        held = Counter(component_key(c) for c in state.item_components)
        best_value = 0.0
        best_reason = ""

        # Ten cu the thay cho loai mon chung (#15, #16): chi doi chu, item_grants giu nguyen cho diem.
        named = augment_phrasing.of(api_name).grant
        for grant in feature.item_grants:
            if grant in COMPLETED_GRANTS or grant in GENERIC_GRANTS:
                value = self.completed if grant in COMPLETED_GRANTS else self.generic
                shown = named or vi_names.item(grant)
                reason = part("item_grant", f"Tặng {shown}", item=shown)
            elif held.get(component_key(grant), 0) % 2 == 1:
                # Dang le loi mot cai - them cai nua la ghep duoc ngay.
                value = self.exact
                reason = part("item_grant_pairs", f"Tặng {vi_names.item(grant)}, ghép ngay với cái đang lẻ",
                              item=vi_names.item(grant))
            else:
                value = self.exact * 0.75
                reason = part("item_grant", f"Tặng {vi_names.item(grant)}", item=vi_names.item(grant))

            if value > best_value:
                best_value, best_reason = value, reason

        deviation = self.deviation(state)
        scales = api_name in self.scales_with_items
        if scales:
            deviation = max(self.min_deviation, -deviation)
        score = clamp01(0.5 + 0.5 * best_value * deviation)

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
                f"item_have_{have}", f"bạn {word} ({done} hoàn chỉnh, {parts} thành phần)",
                completed=done, components=parts), sep=", ")
        return ComponentScore(
            NAME,
            score,
            best_reason,
            {
                "grants": feature.item_grants,
                "deviation": round(deviation, 3),
                "components_held": dict(held),
            },
        )
