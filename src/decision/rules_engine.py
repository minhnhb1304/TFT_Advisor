"""Rules Engine - kinh te, len cap, roll (SPEC 3.5.1).

Cac moc trong file nay la CHUAN NHIEU SET, chua verify lai voi 18.1. Chung
duoc giu o dang hang so co ten va co nhan `confidence` de phan biet ro voi
nhung thu da do duoc (tier ladder, dac trung augment).

Interest, streak va thu nhap co ban thi khac: lay tu lolchess.gg/guide/exp
(Set 18, patch 18.2) va co the kiem chung ngay trong van bang cach doc gold.
tests/test_lolchess_guide.py so cac hang so nay voi data/lolchess_guide.json.

Ban cu ghi chuoi 2/3/4+ -> +1/+2/+3 theo "chuan nhieu set". Set 18 la
2/3/4 -> +1, 5 -> +2, 6+ -> +3: thua 3 van lien tiep chi duoc +1, khong phai +2.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..game_state.models import GameState
from .ideas import part
from . import level_pace

# Nguong interest: moi 10 gold duoc +1, toi da +5.
INTEREST_STEP = 10
INTEREST_CAP = 5

# Streak (thang hoac thua lien tiep) -> gold thuong. Tu 6 tro len: STREAK_MAX_BONUS.
STREAK_BONUS = {2: 1, 3: 1, 4: 1, 5: 2}
STREAK_MAX_BONUS = 3

# Thu nhap co ban theo vong. Vong khong co trong bang (tu 2-2): BASE_INCOME_DEFAULT.
BASE_INCOME = {"1-1": 0, "1-2": 2, "1-3": 2, "1-4": 3, "2-1": 4}
BASE_INCOME_DEFAULT = 5

# Thang mot vong PvP duoc them vang. Khong cong vao du kien vi chua biet ket qua.
PVP_WIN_GOLD = 1

# Mua XP: 4 vang -> 4 XP. Moi vong duoc them XP tu nhien.
XP_PER_BUY = 4
GOLD_PER_BUY = 4
PASSIVE_XP_PER_ROUND = 2
MAX_LEVEL = 10
REROLL_COST = 2

# Nguong gold nen giu de an du interest.
ECON_TARGET = 50

# Nhip len cap: MOT nguon o config (tempo_fit.level_ups, xem level_pace.py). Loi khuyen len cap chi
# nhac tu giai doan 2 den 5 (giai doan 6 chua co loi khuyen). Ghi chu them cho mot vong len cap:
UP_NOTE = {(2, 1): "bấm mua kinh nghiệm 1 lần"}


# HP duoi muc nay thi phai uu tien suc manh ngay thay vi tich luy.
DANGER_HP = 50
CRITICAL_HP = 30


@dataclass
class Advice:
    """Mot loi khuyen kem ly do va do tin cay cua chinh loi khuyen do."""

    topic: str
    message: str
    reason: str
    confidence: str = "quy uoc nhieu set"   # hoac "do duoc"
    priority: int = 5                        # 1 = gap nhat

    def to_dict(self) -> dict[str, str | int]:
        return {
            "topic": self.topic,
            "message": self.message,
            "reason": self.reason,
            "confidence": self.confidence,
            "priority": self.priority,
        }


def interest_income(gold: int) -> int:
    """Lai theo gold dang giu. Do duoc ngay trong game bang cach doc gold."""
    return min(max(gold, 0) // INTEREST_STEP, INTEREST_CAP)


def streak_income(streak: int) -> int:
    """Thuong chuoi thang/thua. `streak` la do dai chuoi, khong phan biet dau."""
    length = abs(int(streak))
    if length < 2:
        return 0
    return STREAK_BONUS.get(length, STREAK_MAX_BONUS)


def base_income(stage: str) -> int:
    """Thu nhap co ban cua mot vong theo bang Set 18."""
    return BASE_INCOME.get(stage.replace(" ", ""), BASE_INCOME_DEFAULT)


def gold_for_xp(xp: int) -> int:
    """Vang de mua du `xp` XP (mua theo goi 4)."""
    return math.ceil(xp / XP_PER_BUY) * GOLD_PER_BUY if xp > 0 else 0


def xp_advice(state: GameState) -> Advice | None:
    """Tinh tu thanh XP "hien_co/can". Khong doc duoc mau so -> khong khuyen."""
    if not state.xp_needed or state.level >= MAX_LEVEL:
        return None
    remaining = state.xp_needed - state.xp
    nxt = state.level + 1
    bar = f"thanh Kinh nghiệm {state.xp}/{state.xp_needed}"
    if remaining <= PASSIVE_XP_PER_ROUND:
        return Advice(
            "xp",
            part("advice_xp_passive",
                 f"Vòng sau tự lên cấp {nxt} nhờ {PASSIVE_XP_PER_ROUND} Kinh nghiệm mỗi vòng, không cần mua",
                 level=nxt, xp=PASSIVE_XP_PER_ROUND),
            bar,
            confidence="đo được",
            priority=5,
        )

    gold = gold_for_xp(remaining)
    reasons = [
        bar,
        f"hoặc tự lên sau {math.ceil(remaining / PASSIVE_XP_PER_ROUND)} vòng",
    ]
    # "Le XP": goi 4 XP vuot qua so can -> vang du, 2 vang = 1 luot roll.
    waste = gold - remaining
    if waste:
        rolls = waste // REROLL_COST
        reasons.append(
            f"mua ngay sẽ dư {waste} Kinh nghiệm, phí {waste} vàng"
            + (f", bằng {rolls} lần làm mới" if rolls else "")
        )
    after_passive = gold_for_xp(remaining - PASSIVE_XP_PER_ROUND)
    if after_passive < gold:
        reasons.append(f"chờ qua vòng sau thì chỉ cần {after_passive} vàng")
    if gold > state.gold:
        reasons.append(f"đang có {state.gold} vàng, thiếu {gold - state.gold}")
    else:
        lost = interest_income(state.gold) - interest_income(state.gold - gold)
        if lost > 0:
            reasons.append(f"mua ngay sẽ mất {lost} vàng lãi vòng tới")
    return Advice(
        "xp",
        part("advice_xp_buy",
             f"Còn {remaining} Kinh nghiệm lên cấp {nxt}: {gold} vàng, {gold // GOLD_PER_BUY} lần mua",
             xp=remaining, level=nxt, gold=gold, buys=gold // GOLD_PER_BUY),
        " · ".join(reasons),
        confidence="đo được",
        priority=5,
    )


def projected_income(state: GameState, base: int | None = None) -> int:
    """Thu nhap du kien vong toi: co ban + lai + chuoi (chua tinh vang thang PvP)."""
    base = base_income(state.stage) if base is None else base
    return base + interest_income(state.gold) + streak_income(state.streak)


@dataclass
class EconomyRules:
    """Sinh loi khuyen kinh te theo stage va tinh trang mau."""

    econ_target: int = ECON_TARGET

    def evaluate(self, state: GameState) -> list[Advice]:
        advice: list[Advice] = []
        stage = state.stage_number

        advice.append(
            Advice(
                "income",
                part("advice_income", f"Vòng tới dự kiến +{projected_income(state)} vàng",
                     gold=projected_income(state)),
                f"cơ bản {base_income(state.stage)} + lãi {interest_income(state.gold)} + "
                f"chuỗi {streak_income(state.streak)}, thêm {PVP_WIN_GOLD} nếu thắng giao tranh",
                confidence="đo được",
                priority=6,
            )
        )

        if state.hp <= CRITICAL_HP:
            advice.append(
                Advice(
                    "tempo",
                    part("advice_tempo_all_in", "Dồn toàn bộ vàng để mạnh ngay vòng này"),
                    f"còn {state.hp} Máu, giữ vàng lúc này dễ bị loại trước khi kịp dùng",
                    priority=1,
                )
            )
        elif state.hp <= DANGER_HP and stage >= 4:
            advice.append(
                Advice(
                    "tempo",
                    part("advice_tempo_stabilize", "Cân nhắc dùng vàng làm mới để ổn định đội hình"),
                    f"còn {state.hp} Máu ở giai đoạn {stage}, mất Máu nhanh hơn tốc độ tích lũy",
                    priority=2,
                )
            )
        elif state.gold < self.econ_target:
            advice.append(
                Advice(
                    "econ",
                    part("advice_econ_hold", f"Giữ vàng tới mốc {self.econ_target} để ăn đủ lãi",
                         gold=self.econ_target),
                    f"đang có {state.gold} vàng, còn thiếu {self.econ_target - state.gold}",
                    priority=4,
                )
            )
        else:
            advice.append(
                Advice(
                    "econ",
                    part("advice_econ_capped", "Đã đủ lãi tối đa, vàng dư nên dùng để lên cấp hoặc làm mới"),
                    f"đang có {state.gold} vàng, lãi đã tối đa",
                    priority=4,
                )
            )

        advice.append(self._level_advice(state))
        xp = xp_advice(state)
        if xp:
            advice.append(xp)
        return sorted(advice, key=lambda a: a.priority)

    @staticmethod
    def _level_advice(state: GameState) -> Advice:
        """Nhip len cap cua huong Fast (level_pace.py): len cap nao TRONG vong nay, han muon nhat, hoac dang cham."""
        stage, rnd = state.stage_number, state.round_number
        if not 2 <= stage <= 5:
            return Advice(
                "level",
                part("advice_level_none", "Chưa tới vòng lên cấp quy ước"),
                f"đang ở vòng {state.stage}",
                priority=7,
            )
        if "level" in state.unread:
            # Cap chua doc duoc (mac dinh 1): khong so voi nhip, tranh bao "dang cham" sai (audit B3).
            return Advice("level", part("advice_level_unread", "Chưa đọc được cấp, chưa so được với nhịp lên cấp"),
                          f"đang ở vòng {state.stage}", priority=7)
        reason = f"đang cấp {state.level} ở vòng {state.stage}"
        up = level_pace.level_up_at(stage, rnd)
        if up and state.level < up.level:
            note = UP_NOTE.get((stage, rnd), "")
            text = f"Nên lên cấp {up.level} ở vòng này" + (f", giữ {up.gold} vàng" if up.gold else "")
            text += f" ({note})" if note else ""
            return Advice("level", part("advice_level_up", text, level=up.level, gold=up.gold, note=note),
                          reason, priority=3)
        dl = level_pace.deadline_pending(stage, rnd, state.level)
        if dl:
            moment = f"{dl.round[0]}-{dl.round[1]}"
            return Advice(
                "level",
                part("advice_level_deadline",
                     f"Muộn nhất {moment} phải lên cấp {dl.level} và còn {dl.gold} vàng",
                     moment=moment, level=dl.level, gold=dl.gold),
                reason, priority=3)
        start = level_pace.round_start_level(stage, rnd)
        if state.level < start:
            return Advice(
                "level",
                part("advice_level_catchup", f"Đang chậm nhịp, nên lên tới cấp {start} sớm nhất có thể",
                     level=start),
                reason, priority=3)
        return Advice(
            "level",
            part("advice_level_ok", f"Cấp {state.level} đã đúng hoặc nhanh hơn nhịp vòng {state.stage}",
                 level=state.level, moment=state.stage),
            f"nhịp thường đầu vòng {state.stage} là cấp {start}",
            priority=6,
        )
