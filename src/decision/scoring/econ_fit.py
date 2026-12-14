"""Thanh phan w3 - EconFit: gia tri kinh te x do hop thoi diem (SPEC 3.5.4).

Mot augment kinh te khong co gia tri co dinh: gia tri phu thuoc vao con bao
nhieu vong de dung phan no cho. Cung mot augment cho 10 gold o 2-1 va o 5-1 la
hai thu khac han nhau. Do la toan bo noi dung cua thanh phan nay, va cung la ly
do no khong the la mot cot trong bang stats tinh.

CHU (audit-econ-fit.md, 2026-12-14): khong noi "hoan von" - phan lon loi cho vang
ngay, khong bo von. Ly do lay som la vang ve ngay day so vang som cham 50 de an du
5 lai (lai = 1 vang / 10 vang, toi da 5). Loi Kinh nghiem / luot lam moi / tuong co
cau rieng; loi tra deu moi vong / tra sau co cau theo `augment_phrasing`. Diem khong doi.

Tu M3, thanh phan nay con doc TIEN va CHUOI - truoc do hai truong nay duoc doc
tu man hinh roi vut di (do duoc: doc HUD dung hay sai thi xep hang khong doi).
Hai dieu chinh, deu la LUA CHON chua fit tren du lieu, va deu tat duoc bang
config de ablation:

  - Da kich tran lai (>= `interest_cap_gold`): mot augment sinh vang bot gia
    tri, vi phan lon gia tri cua no la day ban toi moc lai tiep theo.
  - Dang thua lien tiep ma HP con chiu duoc: gia tri kinh te tang, vi day dung
    la luc mot the "lose streak" doi lay von.
"""

from __future__ import annotations

from ...game_state.models import GameState
from ...knowledge import augment_phrasing
from ...knowledge.augment_features import AugmentFeature
from ..ideas import Part, line, part
from .plan_fit import ECON_WORDS as TYPE_WORDS, main_value, minor_eco, minor_econ_what
from .types import ComponentScore, ScoringConfig, clamp01, neutral

NAME = "econ_fit"

DEFAULT_CURVE = [1.0, 1.0, 0.8, 0.5, 0.25, 0.1]
DEFAULT_INTEREST_CAP = 50      # vang: tu day tro len la lai da kich tran
DEFAULT_POOR_GOLD = 20
DEFAULT_GOLD_SWING = 0.10      # bien do dieu chinh theo tien
DEFAULT_LOSS_STREAK = 3        # thua lien tiep tu day tro len
DEFAULT_STREAK_BONUS = 0.08
DEFAULT_STREAK_MIN_HP = 40     # HP duoi muc nay thi khong con "doi mau lay von"
# econ_value (1-3) -> chu trong cau ly do.
ECON_WORDS = {1: "nhẹ", 2: "vừa", 3: "mạnh"}
# Giua van: phan kinh te them dung vao dau (theo thu loi cho).
MID_USE = {"vàng": "vàng thêm chủ yếu dùng để lên cấp và làm mới cửa hàng",
           "Kinh nghiệm": "Kinh nghiệm thêm giúp lên cấp sớm hơn",
           "lượt làm mới": "lượt làm mới thêm giúp tìm tướng",
           "tướng": "tướng thêm giúp nâng sao đội hình"}
SOURCE_WORDS = {"gold": "vàng", "xp": "Kinh nghiệm", "reroll": "lượt làm mới", "dupe_lesser": "bản sao tướng"}


def gives(api_name: str, feature: AugmentFeature) -> list[str]:
    """Loi kinh te cho gi (chu client VN): tu `why` cua gold_now, khong co thi tu econ_type. Chi de chon cau."""
    found = augment_phrasing.gold_sources(api_name)
    if found:
        return found
    return [SOURCE_WORDS[t] for t in feature.econ_type if t in SOURCE_WORDS]


class EconFitScorer:
    """Cham diem augment kinh te theo stage hien tai."""

    def __init__(self, config: ScoringConfig) -> None:
        tune = config.tune(NAME)
        curve = tune.get("stage_curve") or DEFAULT_CURVE
        self.curve = [float(x) for x in curve]
        self.interest_cap = float(tune.get("interest_cap_gold", DEFAULT_INTEREST_CAP))
        self.poor_gold = float(tune.get("poor_gold", DEFAULT_POOR_GOLD))
        self.gold_swing = float(tune.get("gold_swing", DEFAULT_GOLD_SWING))
        self.loss_streak = int(tune.get("loss_streak", DEFAULT_LOSS_STREAK))
        self.streak_bonus = float(tune.get("loss_streak_bonus", DEFAULT_STREAK_BONUS))
        self.streak_min_hp = float(tune.get("loss_streak_min_hp", DEFAULT_STREAK_MIN_HP))

    def gold_zone(self, state: GameState) -> str:
        """"capped" (>= tran lai) / "poor" (<= poor_gold) / "below" (giua hai moc) / "" (tat dieu chinh)."""
        if self.gold_swing <= 0:
            return ""
        if state.gold >= self.interest_cap:
            return "capped"
        return "poor" if state.gold <= self.poor_gold else "below"

    def gold_adjustment(self, state: GameState, gold_kind: bool = True) -> tuple[float, str]:
        """Dieu chinh theo tien dang giu. Tra ve (do lech diem, ly do). `gold_kind`: loi cho vang (chi doi chu)."""
        zone = self.gold_zone(state)
        g = state.gold
        if zone == "capped":
            text = (f"nhưng đang {g} vàng, đã đủ 5 lãi nên vàng thêm không sinh thêm lãi" if gold_kind
                    else f"nhưng đang {g} vàng, đã đủ 5 lãi")
            return -self.gold_swing, part("econ_gold_capped", text, gold=g)
        if zone == "poor":
            text = (f"đang chỉ {g} vàng, lúc này mỗi vàng thêm đẩy lãi lên nhanh nhất" if gold_kind
                    else f"đang chỉ {g} vàng, lúc này giữ được vàng đẩy lãi lên nhanh nhất")
            return self.gold_swing, part("econ_gold_poor", text, gold=g)
        if zone == "below":
            # Diem khong doi (delta 0); chi noi vi tri so voi moc 50 (audit-econ-fit #7).
            return 0.0, part("econ_gold_below_cap", f"đang {g} vàng, chưa đủ 5 lãi", gold=g)
        return 0.0, ""

    def streak_adjustment(self, state: GameState) -> tuple[float, str]:
        """Thua lien tiep ma con chiu duoc mau -> dang la luc doi von."""
        if self.streak_bonus <= 0 or state.streak > -self.loss_streak:
            return 0.0, ""
        if state.hp < self.streak_min_hp:
            return 0.0, ""
        return self.streak_bonus, part("econ_loss_streak",
                                       f"đang thua {abs(state.streak)} trận liền mà còn đủ Máu, chuỗi thua vẫn cho "
                                       f"thêm vàng mỗi trận nên gom kinh tế là hợp", streak=abs(state.streak))

    def stage_coefficient(self, state: GameState) -> float:
        """He so thoi diem: 1.0 o dau van, tien ve 0 khi van dau sap ket thuc."""
        idx = min(max(state.stage_number - 1, 0), len(self.curve) - 1)
        return self.curve[idx]

    @staticmethod
    def head(api: str, feature: AugmentFeature, when: str, got: list[str], capped: bool, state: GameState) -> Part:
        """Y dau: loi kinh te manh/vua/nhe + vi sao lay luc nay (theo thu loi cho va luc tra)."""
        level = ECON_WORDS.get(feature.econ_value, "")
        head = f"Lõi kinh tế {level}".rstrip()
        slots = {"strength": feature.econ_value, "stage": state.stage}
        typed = [TYPE_WORDS[t] for t in feature.econ_type if t in TYPE_WORDS]
        what = augment_phrasing.join_words(typed or got)
        if when == "mid":
            use = next((MID_USE[w] for w in got if w in MID_USE),
                       "phần kinh tế thêm giúp lên cấp hoặc làm mới cửa hàng")
            return part("econ_mid", f"{head}, giữa ván {use}", **slots)
        if when == "late":
            late = what or "phần kinh tế"
            return part("econ_late", f"{head}, đã muộn nên {late} thêm không còn mấy vòng để dùng", **slots)
        if feature.tempo == "immediate":
            if "vàng" in got:
                text = f"{head}, vàng về ngay" if capped else f"{head}, vàng về ngay giúp sớm chạm 50 để ăn đủ 5 lãi"
                return part("econ_early_gold", text, **slots)
            if got:
                free = augment_phrasing.join_words(got)
                return part("econ_early_free", f"{head}, cho {free} ngay nên giữ được vàng để ăn lãi",
                            free=free, **slots)
            return part("econ_early", f"{head}, lấy sớm thì dùng được nhiều vòng hơn", **slots)
        info = augment_phrasing.of(api)
        if info.payoff == "per_round" and info.when:
            # Phan tra deu: theo econ_type / `gives` (phan nhan ngay trong gold_now co the la thu khac).
            what = info.gives or augment_phrasing.join_words(typed)
            text = (f"{head}, trả {what} {info.when}, còn sớm nên nhận được nhiều lần" if what
                    else f"{head}, trả đều {info.when}, còn sớm nên nhận được nhiều lần")
            return part("econ_early_round", text, when=info.when, **slots)
        if info.payoff == "later" and info.when:
            return part("econ_early_later", f"{head}, nhưng phần lớn giá trị đến {info.when}",
                        when=info.when, **slots)
        if what and info.payoff != "utility":
            return part("econ_early_stack", f"{head}, còn nhiều vòng để {what} cộng dồn", what=what, **slots)
        return part("econ_early", f"{head}, lấy sớm thì dùng được nhiều vòng hơn", **slots)

    @staticmethod
    def minor_head(feature: AugmentFeature, when: str, state: GameState) -> Part:
        """Loi suc manh chi kem it kinh te: noi gia tri chinh truoc, khong goi la "loi kinh te"."""
        what, main = minor_econ_what(feature.econ_type), main_value(feature)
        slots = {"what": what, "main": main, "stage": state.stage}
        if when == "early":
            tail = ", có ích nhất khi vàng đang sát mốc lãi" if what == "vàng" else ""
            return part("econ_minor_early", f"Chủ yếu cho {main}, chỉ kèm ít {what}{tail}", **slots)
        if when == "mid":
            return part("econ_minor_mid",
                        f"Chủ yếu cho {main}, phần {what} kèm theo giúp lên cấp hoặc làm mới thêm chút", **slots)
        return part("econ_minor_late", f"Chủ yếu cho {main}, phần {what} kèm theo đến muộn nên ít tác dụng", **slots)

    def __call__(
        self, api_name: str, feature: AugmentFeature | None, state: GameState
    ) -> ComponentScore:
        if feature is None:
            return neutral(NAME, part("no_feature", "Không có dữ liệu về lõi này"))

        if feature.econ_value <= 0:
            return neutral(
                NAME,
                part("econ_not_eco", "Không phải lõi kinh tế"),
                econ_value=0,
            )

        coeff = self.stage_coefficient(state)
        strength = feature.econ_value / 3.0

        # Diem lech khoi trung tinh theo CA hai chieu: econ manh o stage som
        # keo len, chinh no o stage muon keo xuong. Neu chi cong duong thi
        # advisor se khuyen an econ o 5-2, va do la loi khuyen sai that.
        score = 0.5 + strength * (coeff - 0.5)
        got = gives(api_name, feature)
        gold_delta, gold_reason = self.gold_adjustment(state, "vàng" in got)
        streak_delta, streak_reason = self.streak_adjustment(state)
        score = clamp01(score + gold_delta + streak_delta)

        when = "early" if coeff >= 0.8 else ("mid" if coeff >= 0.5 else "late")
        # Vang chua doc duoc (mac dinh 0) -> khong ke so vang; diem giu nguyen.
        gold_read = "gold" not in state.unread
        if not gold_read:
            gold_reason = ""
        capped = gold_read and self.gold_zone(state) == "capped"
        if minor_eco(feature):
            first = self.minor_head(feature, when, state)
        else:
            first = self.head(api_name, feature, when, got, capped, state)
        if isinstance(gold_reason, Part) and gold_reason.kind == "econ_gold_below_cap" \
                and first.kind == "econ_early_gold":
            # Cau dau da noi moc 50: chi them so vang dang co.
            gold_reason = part("econ_gold_below_cap", f"đang {state.gold} vàng", gold=state.gold)
        extra = [x for x in (gold_reason, streak_reason) if x]
        reason = line(first, *extra, sep=", ")
        return ComponentScore(
            NAME,
            score,
            reason,
            {
                "econ_value": feature.econ_value,
                "stage": state.stage,
                "stage_coefficient": coeff,
                "gold": state.gold,
                "streak": state.streak,
                "gold_delta": round(gold_delta, 3),
                "streak_delta": round(streak_delta, 3),
            },
        )
