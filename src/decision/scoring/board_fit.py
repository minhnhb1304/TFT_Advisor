"""Thanh phan w2 - BoardFit: augment co khop board dang co khong (SPEC 3.5.4).

Day la thanh phan lam nen su khac biet giua du an nay va mot bang stats tinh.
No cong hai tin hieu:

    1. TRAIT  - trait_affinity cua augment cat voi state.active_traits.
    2. CARRY  - carry_type cua augment so voi loai carry SUY RA tu item tren board.

Vi sao carry type phai suy ra tu ITEM chu khong tu tuong: du lieu CDragon
khong noi tuong nao danh AD hay AP. Nhung item thi noi: mot con dang cam hai
B.F. Sword la carry AD, khong can biet ten no la gi. Day la suy luan tu du lieu
CO THAT thay vi mot bang tra cuu tu bia ra.
"""

from __future__ import annotations

import json
import logging
import re
from functools import lru_cache
from pathlib import Path

from ...game_state.models import GameState
from ...knowledge import vi_names
from ...knowledge.augment_features import LEGACY_CARRY_TANK, AugmentFeature
from ..ideas import line, part
from .types import ComponentScore, ScoringConfig, clamp01, neutral

NAME = "board_fit"

# Component -> loai carry ma no phuc vu. Ban do nay la kien thuc TFT on dinh
# qua nhieu set (BF Sword luon la AD), khong phai so lieu can verify moi patch.
# Muc "tank" giu lai cho position_advisor/comp_signals (nhan dien tuong do don);
# infer_carry_type KHONG dem no la huong carry tru khi bat legacy_tank_direction.
COMPONENT_CARRY_TYPE: dict[str, str] = {
    "BFSword": "AD",
    "RecurveBow": "AD",
    "NeedlesslyLargeRod": "AP",
    "TearOfTheGoddess": "AP",
    "ChainVest": "tank",
    "NegatronCloak": "tank",
    "GiantsBelt": "tank",
}

# Nhan tieng Anh/tieng Viet thuong gap tren item da ghep, dung de doan loai
# carry khi chi doc duoc ten item hoan chinh.
COMPLETED_ITEM_HINTS: dict[str, list[str]] = {
    "AD": [r"blade", r"bow", r"sword", r"kiem", r"cung", r"deathblade", r"bloodthirster"],
    "AP": [r"rabadon", r"archangel", r"jeweled", r"gauntlet", r"phap", r"trung"],
    "tank": [r"warmog", r"bramble", r"dragon", r"sunfire", r"giap", r"khien"],
}


# Loai sat thuong -> chu cho cau ly do (khong dung "AD/AP/carry").
DAMAGE_WORDS = {"AD": "sát thương vật lý", "AP": "sát thương phép", "tank": "đỡ đòn"}


def component_key(component: str) -> str:
    """`DA_Component_BFSword` / `TFT_Item_BFSword` / `BFSword` -> `BFSword`.

    Bo doc do tra apiName CDragon, con feature table va map o tren dung ten
    ngan - khong chuan hoa thi khong bao gio khop.
    """
    return re.sub(r"^(DA_Component_|TFT_Item_)", "", str(component))


def trait_key(trait: str) -> str:
    """Chuan hoa dinh danh trait de so sanh duoc giua cac cach viet.

    `DA_18_Ravager`, `DA_Ravager18`, `Ravager` va `ravager` deu phai ve mot
    khoa. Reader doc trait tu overlay se cho ra ten hien thi, con feature table
    giu apiName - hai dau khac nhau nen phai chuan hoa truoc khi cat.
    """
    key = re.sub(r"^DA[_-]?", "", str(trait), flags=re.I)
    key = re.sub(r"\d+", "", key)
    return re.sub(r"[^a-z]", "", key.lower())


TRAIT_BREAKPOINTS_FILE = Path(__file__).resolve().parents[3] / "data" / "trait_breakpoints.json"


@lru_cache(maxsize=1)
def trait_breakpoints() -> dict[str, int]:
    """{trait_key: so tuong cua moc kich DAU TIEN} (data/trait_breakpoints.json, scripts/build_trait_breakpoints.py).

    Thieu file -> {} (moi toc dung `active_trait_min_units`): day la du lieu trinh bay diem, khong bao loi.
    """
    try:
        raw = json.loads(TRAIT_BREAKPOINTS_FILE.read_text(encoding="utf-8")).get("first_breakpoint") or {}
    except (OSError, ValueError):
        # lru_cache -> chi canh bao mot lan: moi trait se bi coi la 2 tuong
        logging.getLogger(__name__).warning("không đọc được %s: mọi tộc dùng ngưỡng mặc định", TRAIT_BREAKPOINTS_FILE)
        return {}
    return {trait_key(api): int(n) for api, n in raw.items()}


def infer_carry_type(state: GameState, legacy_tank: bool = False) -> tuple[str, str]:
    """Suy ra loai carry cua board tu item dang mang.

    Chi AD/AP la HUONG carry. Do tank (ChainVest, Warmog, ...) va role TANK
    KHONG bo phieu: doi nao cung can tank, nen mot board co tank cam do khong
    noi gi ve huong sat thuong (xem config/scoring_weights.yaml muc item_type).

    Args:
        legacy_tank: True = hanh vi cu (do tank/role tank bo phieu "tank"),
            chi de ablation so sanh bat/tat (`board_fit.legacy_tank_direction`).

    Returns:
        (loai carry, bang chung dang chuoi). Loai la "unknown" khi board chua
        co item nao - va "unknown" phai duoc doi xu nhu THIEU TIN HIEU, khong
        phai nhu mot loai carry that.
    """
    votes: dict[str, int] = {"AD": 0, "AP": 0}
    if legacy_tank:
        votes[LEGACY_CARRY_TANK] = 0
    evidence: list[str] = []

    for champ in state.carries:
        for item in champ.items:
            direct = COMPONENT_CARRY_TYPE.get(component_key(item))
            if direct:
                # Map van giu "tank" cho position_advisor/comp_signals; o day bo qua
                if direct in votes:
                    votes[direct] += 1
                    evidence.append(item)
                continue
            for carry_type, hints in COMPLETED_ITEM_HINTS.items():
                if any(re.search(h, item, re.I) for h in hints):
                    if carry_type in votes:
                        votes[carry_type] += 1
                        evidence.append(item)
                    break

    best = max(votes.values())
    if best == 0:
        # Fallback tu vai tro tuong (Riot champion roles: ADCarry, APCaster,...)
        # khi board chua co trang bi va Riot da cap nhat truong role vao CDragon.
        role_votes: dict[str, int] = dict.fromkeys(votes, 0)
        role_ev: list[str] = []
        for champ in state.carries:
            r = getattr(champ, "role", None)
            if not r:
                continue
            r_upper = r.upper()
            if "TANK" in r_upper:
                # Role tank khong phai huong carry - chi dem o che do legacy
                if legacy_tank:
                    role_votes[LEGACY_CARRY_TANK] += 1
                    role_ev.append(f"{champ.name} ({r})")
            elif r_upper.startswith("AD"):
                role_votes["AD"] += 1
                role_ev.append(f"{champ.name} ({r})")
            elif r_upper.startswith("AP"):
                role_votes["AP"] += 1
                role_ev.append(f"{champ.name} ({r})")
        r_best = max(role_votes.values(), default=0)
        if r_best > 0:
            r_winners = [k for k, v in role_votes.items() if v == r_best]
            if len(r_winners) == 1:
                return r_winners[0], f"vai trò tướng: {', '.join(role_ev)}"
        return "unknown", ""
    winners = [k for k, v in votes.items() if v == best]
    if len(winners) > 1:
        return "unknown", ", ".join(evidence)
    return winners[0], ", ".join(evidence)


class BoardFitScorer:
    """Cham diem do khop giua augment va board hien tai."""

    def __init__(self, config: ScoringConfig) -> None:
        tune = config.tune(NAME)
        self.trait_weight = float(tune.get("trait_weight", 0.6))
        self.carry_weight = float(tune.get("carry_weight", 0.0))
        # Mac dinh khi khong biet moc dau cua toc; toc biet moc thi dung moc that (Hoa Linh 3).
        self.min_units = int(tune.get("active_trait_min_units", 2))
        self.breakpoints = trait_breakpoints()
        # Diem khi augment carry_type "both" gap board AD hoac AP. Mac dinh 0.8:
        # tren 0.5 vi loi phuc vu dung huong sat thuong cua board (tin hieu that),
        # duoi 1.0 vi gia tri cua no chia cho ca hai huong, con loi dung loai
        # don tron vao mot huong. Khong duoc vuot exact match (1.0).
        self.both_match = min(float(tune.get("both_match", 0.8)), 1.0)
        # True = tai hien hanh vi cu de ablation: frontline duoc coi la carry
        # "tank" va do tank bo phieu huong board (gay phat 0.2 cho loi tank).
        self.legacy_tank = bool(tune.get("legacy_tank_direction", False))

    def __call__(
        self, api_name: str, feature: AugmentFeature | None, state: GameState
    ) -> ComponentScore:
        if feature is None:
            return neutral(NAME, part("no_feature", "Không có dữ liệu về lõi này"))

        trait_score, trait_reason, trait_detail = self._trait_part(feature, state)
        # carry_weight 0 (audit-scoring cau 1): khong doc ban co nen bo han nua loai sat thuong - ca diem lan cau.
        carry_score, carry_reason, carry_detail = (
            self._carry_part(feature, state) if self.carry_weight > 0 else (0.5, "", {}))

        total = self.trait_weight + self.carry_weight
        score = (
            (trait_score * self.trait_weight + carry_score * self.carry_weight) / total
            if total
            else 0.5
        )

        return ComponentScore(
            NAME,
            clamp01(score),
            line(trait_reason, carry_reason)
            or part("board_no_axis", "Lõi không gắn tộc/hệ hay loại sát thương nào"),
            {**trait_detail, **carry_detail},
        )

    # -- hai nua cua diem --------------------------------------------------

    def _trait_part(
        self, feature: AugmentFeature, state: GameState
    ) -> tuple[float, str, dict]:
        if not feature.trait_affinity:
            return 0.5, "", {}

        active = {trait_key(k): v for k, v in state.active_traits.items()}
        hits: list[tuple[str, int]] = []
        for trait in feature.trait_affinity:
            units = active.get(trait_key(trait), 0)
            hits.append((trait, units))

        # Loi toc/he duoc cong khi toc DANG KICH (>= moc dau; nguoi choi 2026-12-16), khong phai 2 tuong chung.
        on = [(t, u) for t, u in hits if u >= self.breakpoints.get(trait_key(t), self.min_units)]
        best_units = max((u for _, u in on or hits), default=0)
        best_trait = next((t for t, u in on or hits if u == best_units), "")

        if on:
            score = 1.0
            reason = part("board_trait_match", f"Hợp tộc/hệ {vi_names.trait(best_trait)}, đang có {best_units} tướng",
                          trait=vi_names.trait(best_trait), units=best_units)
        elif best_units == 1:
            score = 0.65
            reason = part("board_trait_one", f"Mới có 1 tướng {vi_names.trait(best_trait)}, cần thêm mới phát huy",
                          trait=vi_names.trait(best_trait))
        else:
            # 0 tuong -> trung tinh (audit-scoring cau 2, 2026-12-14): moi loi toc/he tu kich duoc moc nho nhat
            # (tang tuong/An; Mat Troi va Mat Trang dem tuong Mat Troi da tang), va "0" thuong chi la chua doc ban co.
            return 0.5, "", {"trait_hits": hits}

        return score, reason, {"trait_hits": hits}

    def _carry_part(
        self, feature: AugmentFeature, state: GameState
    ) -> tuple[float, str, dict]:
        board_type, evidence = infer_carry_type(state, legacy_tank=self.legacy_tank)
        carry = feature.carry_type
        if self.legacy_tank and carry == "none" and feature.frontline:
            carry = LEGACY_CARRY_TANK

        # none = khong co huong carry; frontline khong anh huong nua carry
        if carry == "none":
            return 0.5, "", {"board_carry_type": board_type}
        if board_type == "unknown":
            return (
                0.5,
                part("board_damage_unknown", "Chưa rõ đội hình theo sát thương vật lý hay phép"),
                {"board_carry_type": board_type},
            )
        if board_type == carry:
            return (
                1.0,
                part("board_damage_match", f"Hợp loại {DAMAGE_WORDS.get(board_type, board_type)} của tướng chủ lực",
                     damage=board_type),
                {"board_carry_type": board_type, "evidence": evidence},
            )
        if carry == "both" and board_type in ("AD", "AP"):
            return (
                self.both_match,
                part("board_damage_both", "Dùng được cho cả sát thương vật lý lẫn phép"),
                {"board_carry_type": board_type, "evidence": evidence},
            )
        # s = do manh lech (carry_lean). Doi xung quanh 0.5: lech 0.2 -> 0.5 - s*(0.5 - 0.2); lean 1.0 giu 0.2.
        s = feature.carry_strength if carry in ("AD", "AP") else 1.0
        words = DAMAGE_WORDS.get(carry, carry)
        board_words = DAMAGE_WORDS.get(board_type, board_type)
        kind, lead = (("board_damage_mismatch", f"Lõi thiên {words}") if s >= 1.0
                      else ("board_damage_mismatch_mild", f"Lõi hơi thiên {words}"))
        return (
            0.2 if s >= 1.0 else 0.5 - s * (0.5 - 0.2),
            part(kind, f"{lead} nhưng đội hình đang theo {board_words}",
                 augment_damage=carry, board_damage=board_type),
            {"board_carry_type": board_type, "evidence": evidence},
        )
