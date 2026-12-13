"""Vi sao lua chon dau bang hon lua chon ke? (buoc A2, moc M4)

Panel da noi "hon lua chon ke +0.12" tu truoc, nhung khong noi HON O DAU.
Buoi test 2026-09-16: ba cot ly do gan giong nhau, nguoi choi doc het van
khong biet vi sao #1 lai la #1 - va do la cau hoi duy nhat ho thuc su hoi.

`total = sum(w_c * s_c)` (xem `AugmentAdvisor.score_one`) nen chenh lech giua
hai the tach duoc CHINH XAC theo tung thanh phan:

    gap = total_1 - total_2 = sum_c  w_c * (s1_c - s2_c)

Day khong phai uoc luong ma la mot dang thuc: tong cac phan bang dung con so
`delta` panel dang hien. Neu mot ngay nao do `total` khong con la to hop
tuyen tinh nua thi `compare()` phai doi theo, va `test_margin.py` se do.

Danh doi phai noi ca hai chieu. Mot the co the DAN chung cuoc ma van KEM o
mot thanh phan; im lang ve chuyen do la cach nhanh nhat de mat tin cay, vi
nguoi choi nhin bang diem thanh phan la thay ngay.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Ten hien cho nguoi choi doc. Khoa trung voi `ScoringConfig.COMPONENTS`;
# thanh phan la nao khong co trong day thi dung nguyen khoa - thieu mot dong
# o day khong duoc phep lam mat mot cau giai thich.
LABELS = {
    "base": "bậc",
    "board_fit": "độ hợp đội hình",
    "econ_fit": "kinh tế",
    "item_fit": "trang bị",
    "tempo_fit": "nhịp độ",
}

# Duoi nguong nay thi phan dong gop khong dang goi ten. Cung thang do voi
# `state_effect.min_delta`: sd(Score) tren mot bac chi ~0.05.
MIN_PART = 0.01
MIN_TRADE = 0.02
# Dai chu cua chenh lech (trung config/ui_bands.yaml: close / far). Cau cho nguoi
# choi dung CHU theo dai nay, khong in so diem (so chi o cot Diem / tab Chi tiet).
CLOSE_GAP = 0.02
FAR_GAP = 0.10

# Khi #1 dan nho mot phan ma khong co cau cua chinh the do: cau chung theo phan.
LEAD_FALLBACK = {
    "base": "được chuyên gia xếp bậc cao hơn",
    "board_fit": "hợp đội hình hơn",
    "econ_fit": "lợi kinh tế hơn",
    "item_fit": "trang bị có lợi hơn",
    "tempo_fit": "hợp nhịp độ ván đấu hơn",
    "plan": "hợp hướng đang chọn hơn",
    "core": "hợp trang bị của tướng chủ lực hơn",
    "other": "nhỉnh hơn ở nhiều mặt nhỏ",
}
# Ten ngan cua phan khi noi "du kem hon ve ...".
TRADE_WORDS = {**LABELS, "plan": "độ hợp hướng", "core": "trang bị cho tướng chủ lực",
               "off_damage": "loại sát thương", "off_plan": "hướng"}


@dataclass
class Margin:
    """Chenh lech giua #1 va #2, da tach ve tung thanh phan cham diem."""

    winner: str = ""                                   # apiName cua #1
    runner_up: str = ""                                # apiName cua #2
    gap: float = 0.0
    parts: dict[str, float] = field(default_factory=dict)   # component -> w*(s1-s2)

    @property
    def leading(self) -> tuple[str, float] | None:
        """Thanh phan keo #1 len nhieu nhat, hoac None neu khong co phan duong."""
        gains = {k: v for k, v in self.parts.items() if v > 0}
        if not gains:
            return None
        key = max(gains, key=lambda k: gains[k])
        return key, gains[key]

    @property
    def trailing(self) -> tuple[str, float] | None:
        """Thanh phan ma #1 KEM #2 nhieu nhat, hoac None neu khong kem o dau."""
        losses = {k: v for k, v in self.parts.items() if v < 0}
        if not losses:
            return None
        key = min(losses, key=lambda k: losses[k])
        return key, losses[key]


def compare(ranking: Any) -> Margin | None:
    """Tach chenh lech #1 vs #2 cua mot `Ranking`. None neu chua co du hai the."""
    entries = list(getattr(ranking, "entries", []) or [])
    if len(entries) < 2:
        return None
    first, second = entries[0], entries[1]
    weights = dict(getattr(ranking, "weights", {}) or {})

    parts: dict[str, float] = {}
    for name, comp in first.components.items():
        other = second.components.get(name)
        if other is None:
            continue
        delta = weights.get(name, 0.0) * (comp.score - other.score)
        if abs(delta) >= MIN_PART:
            parts[name] = round(delta, 4)

    return Margin(
        winner=first.api_name,
        runner_up=second.api_name,
        gap=round(first.total - second.total, 4),
        parts=parts,
    )


def explain(margin: Margin | None, ranking: Any, *, min_trade: float = MIN_TRADE,
            close: float = CLOSE_GAP, far: float = FAR_GAP) -> str:
    """Mot cau cho nguoi choi, hoac chuoi rong khi khong noi duoc gi that.

    Rong khi chua du hai the. Sat nut (chenh < `close`) -> dong dau noi ro "gan ngang"
    (explainability.md: dong dau phai noi la hoa). Con lai: "Hon <ten the kia> vi <ly do
    chinh>" bang chu, khong so diem.
    """
    if margin is None:
        return ""
    entries = list(getattr(ranking, "entries", []) or [])
    if len(entries) < 2:
        return ""
    return compare_sentence(ranking, margin.gap, dict(margin.parts), min_trade=min_trade,
                            close=close, far=far)


def display_name(entry: Any) -> str:
    """Ten tieng Viet cua loi (name_index), roi moi toi ten CDragon."""
    from ..knowledge import vi_names      # import tre: decision khong keo data khi chi can so
    return vi_names.augment(entry.api_name, getattr(entry, "name", "") or entry.api_name)


def compare_sentence(ranking: Any, gap: float, parts: dict[str, float], *, plan_label: str = "",
                     min_trade: float = MIN_TRADE, close: float = CLOSE_GAP,
                     far: float = FAR_GAP) -> str:
    """Cau so sanh #1 voi #2 tu cac phan chenh lech (khoa: thanh phan / plan / core /
    off_damage / off_plan / other). Dung chung cho xep hang chung va xep hang theo huong."""
    entries = list(getattr(ranking, "entries", []) or [])
    if len(entries) < 2:
        return ""
    first, second = entries[0], entries[1]
    runner = display_name(second)
    if gap < close:
        return f"Gần ngang {runner} — chọn theo đội hình của bạn"
    head = "Hơn hẳn" if gap >= far else "Hơn"
    gains = {k: v for k, v in parts.items() if v >= MIN_PART}
    why = ""
    if gains:
        lead = max(gains, key=lambda k: gains[k])
        why = _lead_reason(lead, first, second, runner, plan_label)
    text = f"{head} {runner}" + (f" vì {why}" if why else "")
    losses = [(k, v) for k, v in parts.items() if v <= -min_trade and k in TRADE_WORDS]
    if losses:
        worst = min(losses, key=lambda kv: kv[1])[0]
        text += f", dù kém hơn về {TRADE_WORDS[worst]}"
    return text


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:] if text else text


def _first_idea(entry: Any, key: str) -> str:
    """Y dau cua cau thanh phan, bo phan trong ngoac (so mon...) cho dong "vi sao" gon."""
    comp = entry.components.get(key)
    if comp is None or comp.is_neutral or not comp.reason:
        return ""
    return re.sub(r"\s*\([^)]*\)", "", comp.reason.split(" · ")[0]).strip()


def _strip_plan(text: str) -> str:
    """"Hop Fast 9: cho Kiem B.F." -> "lõi cho Kiếm B.F."; cau khong hop -> rong."""
    if not text.startswith("Hợp ") or ": " not in text:
        return ""
    rest = text.split(": ", 1)[1]
    return f"lõi {rest}" if rest.startswith("cho ") else rest


def _lead_reason(lead: str, first: Any, second: Any, runner: str, plan_label: str) -> str:
    if lead == "base":
        t1 = str((first.components.get("base").detail or {}).get("tier") or "")             if first.components.get("base") else ""
        t2 = str((second.components.get("base").detail or {}).get("tier") or "")             if second.components.get("base") else ""
        if t1 and t2 and t1 != t2:
            return f"bậc cao hơn ({t1} so với {t2})"
        return LEAD_FALLBACK["base"]
    if lead == "off_damage":
        return f"{runner} không hợp loại sát thương của đội hình"
    if lead == "off_plan":
        return f"{runner} dành cho hướng khác"
    if lead == "plan":
        idea = _strip_plan(_first_idea(first, "plan_fit"))
        return idea or (f"hợp {plan_label} hơn" if plan_label else LEAD_FALLBACK["plan"])
    if lead == "core":
        return _strip_plan(_first_idea(first, "core_fit")) or LEAD_FALLBACK["core"]
    idea = _first_idea(first, lead)
    return _lower_first(idea) if idea else LEAD_FALLBACK.get(lead, LEAD_FALLBACK["other"])
