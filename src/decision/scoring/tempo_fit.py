"""Thanh phan w5 - TempoFit: do tham lam theo mau (SPEC 3.5.4).

Mot augment "scaling" o 20 HP co the la mot lua chon CHET: khong con du vong
de no lon. Cung augment do o 90 HP lai la lua chon tot nhat ban co. HP la bien
duy nhat trong game noi cho ta biet con bao nhieu thoi gian.

Phat khong doi xung, co chu y: scaling luc sap chet bi phat NANG hon la
immediate luc con day mau duoc thuong. Ly do la hai sai lam khong cung gia:
chon scaling khi sap chet thi thua luon, con chon immediate khi con day mau
chi la kem toi uu.

Tu M3 co them NHIP LEN CAP: HP khong phai bien duy nhat noi ve thoi gian. Cham
nhip mot-hai cap so voi stage nghia la sap phai danh voi doi hinh yeu hon, va
mot augment cong don se khong kip. Cham nhip duoc coi nhu mot phan cua do cap
bach - he so `pace_weight`, tat duoc bang config de ablation.
"""

from __future__ import annotations

from ...game_state.models import GameState
from ...knowledge import augment_phrasing
from ...knowledge.augment_features import AugmentFeature
from ..ideas import Part, line, part
from ..level_pace import DEFAULT_PROFILE, pace_gap, parse, shipped_level_ups
from .types import ComponentScore, ScoringConfig, clamp01, neutral

NAME = "tempo_fit"

# Nhip len cap "dung nhip" doc tu MOT nguon (config tuning.tempo_fit.level_ups, level_pace.py).
DEFAULT_PACE_WEIGHT = 0.15
MAX_PACE_STEPS = 2
# Loi co nhan chinh nay la loi suc manh: "cho suc manh ngay". Con lai (kinh te, reroll, tien ich): "tra ngay".
POWER_MAIN = frozenset({"combat", "item", "trait"})


def tempo_score(tempo: str, urgency: float) -> float:
    """Diem tempo theo do cap bach: immediate 0.5 -> 1.0, cong don 0.5 -> 0.3.

    Nhieu Mau (urgency 0) thi TRUNG TINH cho moi loi (nguoi choi 2026-12-16, local_docs/research/261216-tft-tempo.md):
    Mau la ngan sach / quyen phu quyet, nhieu Mau thi kinh te hay suc manh deu khong sai, tuy huong nguoi
    choi chon. Truoc day loi cong don duoc 1.0 luc nhieu Mau ("nhieu Mau thi tham") - khong nguon nao noi vay.
    """
    return 0.5 + 0.5 * urgency if tempo == "immediate" else 0.5 - 0.2 * urgency


class TempoFitScorer:
    """Cham diem tempo cua augment theo HP hien tai."""

    def __init__(self, config: ScoringConfig) -> None:
        tune = config.tune(NAME)
        self.low_hp = float(tune.get("low_hp", 35))
        self.high_hp = float(tune.get("high_hp", 70))
        raw = (tune.get("level_ups") or {}).get(DEFAULT_PROFILE)
        self.level_ups = parse(raw) if raw else shipped_level_ups()[DEFAULT_PROFILE]
        self.pace_weight = float(tune.get("pace_weight", DEFAULT_PACE_WEIGHT))

    def pace_urgency(self, state: GameState) -> tuple[float, str]:
        """Cham nhip len cap -> cap bach hon. Tra ve (do lech, ly do)."""
        # Cap chua doc duoc thi `level` la mac dinh 1, khong phai cham nhip (audit B3).
        if self.pace_weight <= 0 or not state.level or "level" in state.unread:
            return 0.0, ""
        # Diem va chu cung dung mot so lech: cap dau vong chuan - cap that (level_pace.py).
        gap = pace_gap(state.stage_number, state.round_number, state.level, table=self.level_ups)
        if gap <= 0:
            return 0.0, ""
        return self.pace_weight * min(gap, MAX_PACE_STEPS), part("tempo_pace", f"đang chậm {gap} cấp", gap=gap)

    @staticmethod
    def tail(api_name: str, feature: AugmentFeature, urgency: float, hp_known: bool) -> Part:
        """Ve ket cua cau tempo, theo HIEU UNG cua loi (augment_phrasing), khong chi theo nhan `tempo`.

        immediate: loi suc manh "cho sức mạnh ngay"; loi kinh te / tien ich "trả ngay" (#3).
        scaling: stack "tích lũy dần"; per_round "trả đều <khi>"; later "phần thưởng chính đến <khi>";
        utility "tiện ích dùng <khi>" (#4). Chua co payoff -> cau tich luy cu.
        """
        urgent = urgency >= 0.6
        mode = "urgent" if urgent else ("time" if hp_known else "nohp")
        if feature.tempo == "immediate":
            if feature.category in POWER_MAIN:
                return {"urgent": part("tempo_now_urgent", "cần sức mạnh ngay và lõi này cho ngay"),
                        "time": part("tempo_now_safe", "lõi cho sức mạnh ngay là lựa chọn an toàn"),
                        "nohp": part("tempo_now_nohp", "lõi cho sức mạnh ngay")}[mode]
            return {"urgent": part("tempo_pay_now_urgent", "cần thứ dùng được ngay và lõi này trả ngay"),
                    "time": part("tempo_pay_now_safe", "lõi trả ngay, không phải chờ"),
                    "nohp": part("tempo_pay_now_nohp", "lõi trả ngay")}[mode]
        info = augment_phrasing.of(api_name)
        when = info.when
        if info.payoff == "per_round" and when:
            return {"urgent": part("tempo_round_urgent", f"lõi trả đều {when}, khó kịp nhận đủ", when=when),
                    "time": part("tempo_round_time", f"lõi trả đều {when}, lấy sớm thì nhận được nhiều lần hơn",
                                 when=when),
                    "nohp": part("tempo_round_nohp", f"lõi trả đều {when}", when=when)}[mode]
        if info.payoff == "later" and when:
            return {"urgent": part("tempo_later_urgent", f"phần thưởng chính đến {when}, khó kịp", when=when),
                    "time": part("tempo_later_time", f"phần nhận ngay ít, phần thưởng chính đến {when}",
                                 when=when),
                    "nohp": part("tempo_later_nohp", f"phần thưởng chính đến {when}", when=when)}[mode]
        if info.payoff == "utility" and when:
            return {"urgent": part("tempo_utility_urgent", f"lõi tiện ích dùng {when}, không thêm sức mạnh ngay",
                                   when=when),
                    "time": part("tempo_utility_time", f"lõi tiện ích dùng {when}, lấy sớm thì dùng được lâu hơn",
                                 when=when),
                    "nohp": part("tempo_utility_nohp", f"lõi tiện ích dùng {when}", when=when)}[mode]
        return {"urgent": part("tempo_stack_urgent", "lõi tích lũy dần khó kịp phát huy"),
                # Khong biet Mau thi khong ket luan "du thoi gian": chi ta loai loi.
                "time": part("tempo_stack_time", "đủ thời gian để lõi tích lũy dần phát huy"),
                "nohp": part("tempo_stack_nohp", "lõi tích lũy dần cần thời gian để phát huy")}[mode]

    def urgency(self, state: GameState) -> float:
        """Do cap bach: 1.0 khi HP <= low_hp, 0.0 khi HP >= high_hp."""
        span = self.high_hp - self.low_hp
        if span <= 0:
            return 0.0 if state.hp >= self.high_hp else 1.0
        return clamp01((self.high_hp - state.hp) / span)

    def __call__(
        self, api_name: str, feature: AugmentFeature | None, state: GameState, ignore_pace: bool = False
    ) -> ComponentScore:
        """`ignore_pace`: bo phan cham nhip len cap (huong Reroll giu cap thap co y, khong phai cham)."""
        if feature is None:
            return neutral(NAME, part("no_feature", "Không có dữ liệu về lõi này"))

        urgency = self.urgency(state)
        pace_delta, pace_reason = (0.0, "") if ignore_pace else self.pace_urgency(state)
        urgency = clamp01(urgency + pace_delta)

        score = tempo_score(feature.tempo, urgency)
        # Mau chua doc duoc thi GameState giu mac dinh 100: khong duoc noi "con nhieu Mau".
        # Diem van tinh nhu cu; chi cau chu bo ve Mau.
        hp = part("tempo_hp", f"Còn {state.hp} Máu", hp=state.hp) if "hp" not in state.unread else ""
        tail = self.tail(api_name, feature, urgency, bool(hp))
        # Ve "cham cap" nguoc chieu voi ket luan "du thoi gian" -> noi bang "dù", dat cuoi cau.
        against = pace_reason and urgency < 0.6 and feature.tempo != "immediate"
        if against:
            pace_reason = Part(pace_reason.kind, f"dù {pace_reason}", pace_reason.slots)
            reason = line(hp, tail, pace_reason, sep=", ")
        else:
            reason = line(hp, pace_reason, tail, sep=", ")
        first = reason.parts[0]      # viet hoa chu dau cau (y dau giu nguyen kind + slot)
        reason = line(*([Part(first.kind, first[:1].upper() + first[1:], first.slots)] + list(reason.items[1:])),
                      sep=", ")

        return ComponentScore(
            NAME,
            clamp01(score),
            reason,
            {
                "tempo": feature.tempo,
                "hp": state.hp,
                "level": state.level,
                "urgency": round(urgency, 3),
                "pace_delta": round(pace_delta, 3),
            },
        )
