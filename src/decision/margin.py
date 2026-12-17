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

from ..replay.bands import thresholds
from .ideas import Line, Part, chunks, part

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
# Dai chu cua chenh lech (doc tu config/ui_bands.yaml: close / far; thieu file thi bao loi). Cau cho nguoi
# choi dung CHU theo dai nay, khong in so diem (so chi o cot Diem / tab Chi tiet).
CLOSE_GAP = thresholds().close
FAR_GAP = thresholds().far

# Khi #1 dan nho mot phan ma khong co cau cua chinh the do: cau chung theo phan. Phan khong co cau co
# noi dung (tempo_fit / plan khong nhan / other: "hợp nhịp độ", "nhỉnh hơn ở nhiều mặt nhỏ") -> bo ve "vì".
LEAD_FALLBACK = {
    "base": "được chuyên gia xếp bậc cao hơn",
    "board_fit": "hợp đội hình hơn",
    "econ_fit": "lợi kinh tế hơn",
    "item_fit": "trang bị có lợi hơn",
    "core": "hợp trang bị của tướng chủ lực hơn",
}
# Ten ngan cua phan khi noi "du kem ve ...". "nhịp độ" la ten thanh phan cham diem, nguoi choi khong hieu.
TRADE_WORDS = {**LABELS, "tempo_fit": "độ hợp với Máu và cấp", "plan": "độ hợp hướng",
               "core": "trang bị cho tướng chủ lực", "off_damage": "loại sát thương", "off_plan": "hướng"}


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
    return join_compare(compare_parts(ranking, gap, parts, plan_label=plan_label, min_trade=min_trade,
                                      close=close, far=far))


def join_compare(parts: list[Part]) -> Line:
    """Ghep cac y cua cau so sanh: "Hơn X" + " vì <ly do>" + ", dù kém về <phan>"."""
    text = "".join((" vì " if p.kind.startswith("edge_why") else
                    ", dù kém về " if p.kind.startswith("edge_trade") else "") + p for p in parts)
    return Line(parts, " ", text)


def compare_parts(ranking: Any, gap: float, parts: dict[str, float], *, plan_label: str = "",
                  min_trade: float = MIN_TRADE, close: float = CLOSE_GAP,
                  far: float = FAR_GAP) -> list[Part]:
    """Cac y cua cau so sanh (kind `edge_*`); `join_compare` ghep lai dung chu cu. Rong khi chua du hai the."""
    entries = list(getattr(ranking, "entries", []) or [])
    if len(entries) < 2:
        return []
    first, second = entries[0], entries[1]
    runner = display_name(second)
    if gap < close:
        if _hp_tradeoff(first, second):
            return [part("edge_close_tradeoff", f"Gần ngang {runner} — còn nhiều Máu, mạnh ngay hay tích lũy đều được",
                         runner=runner)]
        return [part("edge_close", f"Gần ngang {runner} — tùy đội hình", runner=runner)]
    far_lead = gap >= far
    out = [part("edge_lead_far" if far_lead else "edge_lead_near", f"{'Hơn hẳn' if far_lead else 'Hơn'} {runner}",
                runner=runner)]
    gains = {k: v for k, v in parts.items() if v >= MIN_PART}
    if gains:
        lead = max(gains, key=lambda k: gains[k])
        why = _lead_reason(lead, first, second, runner, plan_label)
        if why:
            out.append(why)
    losses = [(k, v) for k, v in parts.items() if v <= -min_trade and k in TRADE_WORDS]
    if losses:
        worst = min(losses, key=lambda kv: kv[1])[0]
        out.append(part(f"edge_trade_{worst}", TRADE_WORDS[worst]))
    return out


def _hp_tradeoff(first: Any, second: Any) -> bool:
    """Hai the sat diem, nhieu Mau (tempo khong cap bach, Mau doc duoc) va mot the cho ngay, mot the cong don:
    khong lua chon nao sai, tuy tham vong / huong (nguoi choi 2026-12-16). Diem lech thi van noi theo diem."""
    tempos = []
    for entry in (first, second):
        comp = entry.components.get("tempo_fit")
        if comp is None or comp.detail.get("urgency", 1.0) > 0:
            return False
        if not any(p.kind == "tempo_hp" for p in getattr(comp.reason, "parts", ())):
            return False
        tempos.append(comp.detail.get("tempo") == "immediate")
    return tempos[0] != tempos[1]


def with_subject(name: str, edge: str) -> str:
    """"<ten the dung dau> <cau so sanh viet thuong chu dau>"; giu cac y neu `edge` co y."""
    low = f"{edge[:1].lower()}{edge[1:]}"
    if not isinstance(edge, Line) or not edge.parts:
        return f"{name} {low}"
    first = edge.parts[0]
    body = Line([Part(first.kind, first[:1].lower() + first[1:], first.slots), *edge.parts[1:]], " ", low)
    return Line([part("edge_subject", name, name=name), body], " ", f"{name} {low}")


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:] if text else text


def _first_idea(entry: Any, key: str) -> str:
    """Y dau cua cau thanh phan, bo phan trong ngoac (so mon...) cho dong "vi sao" gon.

    Nguoi dung 2026-12-17: chuoi ", " (vd econ_fit) chi lay Y DAU; cac y sau van hien tren the."""
    comp = entry.components.get(key)
    if comp is None or comp.is_neutral or not comp.reason:
        return ""
    reason = comp.reason
    if isinstance(reason, (Part, Line)):
        head = chunks(reason)[0]
        text = str(head.parts[0]) if head.parts else str(head)
    else:
        text = str(reason).split(" · ")[0]
    return re.sub(r"\s*\([^)]*\)", "", text).strip()


def _strip_plan(text: str) -> str:
    """"Hop Fast 9: cho Kiem B.F." -> "lõi cho Kiếm B.F."; cau khong hop -> rong."""
    if not text.startswith("Hợp ") or ": " not in text:
        return ""
    rest = text.split(": ", 1)[1]
    return f"lõi {rest}" if rest.startswith("cho ") else rest


def _lead_reason(lead: str, first: Any, second: Any, runner: str, plan_label: str) -> Part | None:
    """Ly do chinh #1 dan: cau cua chinh the (`*_idea`, slot `idea` chep nguyen) hoac cau chung theo phan."""
    if lead == "base":
        t1 = str((first.components.get("base").detail or {}).get("tier") or "")             if first.components.get("base") else ""
        t2 = str((second.components.get("base").detail or {}).get("tier") or "")             if second.components.get("base") else ""
        if t1 and t2 and t1 != t2:
            return part("edge_why_base_tier", f"bậc cao hơn ({t1} so với {t2})", tier=t1, other_tier=t2)
        return part("edge_why_base", LEAD_FALLBACK["base"])
    if lead == "off_damage":
        return part("edge_why_off_damage", f"{runner} không hợp loại sát thương của đội hình", runner=runner)
    if lead == "off_plan":
        off = second.components.get("off_plan")
        if off is not None and (off.detail or {}).get("flex"):
            return part("edge_why_off_plan", f"{runner} là lõi ngẫu nhiên, hợp khi chưa chốt bài", runner=runner)
        return part("edge_why_off_plan", f"{runner} dành cho hướng khác", runner=runner)
    if lead == "plan":
        idea = _strip_plan(_first_idea(first, "plan_fit"))
        if idea:
            return part("edge_why_plan_idea", idea, idea=idea)
        if plan_label:
            return part("edge_why_plan_label", f"hợp {plan_label} hơn", plan=plan_label)
        return None
    if lead == "core":
        idea = _strip_plan(_first_idea(first, "core_fit"))
        return part("edge_why_core_idea", idea, idea=idea) if idea else part("edge_why_core", LEAD_FALLBACK["core"])
    idea = _first_idea(first, lead)
    if idea:
        return part(f"edge_why_{lead}_idea", _lower_first(idea), idea=_lower_first(idea))
    fallback = LEAD_FALLBACK.get(lead)
    return part(f"edge_why_{lead}", fallback) if fallback else None
