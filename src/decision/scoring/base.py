"""Thanh phan w1 - Base: so lieu thong ke tinh (SPEC 3.5.4).

Day la thanh phan DUY NHAT khong nhin vao board. Chinh vi the no la baseline
cua ablation study: cau hinh "chi w1" tuong duong mot bang stats tinh, va delta
giua no voi mo hinh day du la cau tra loi dinh luong cho cau hoi "vi sao phai
lam advisor dong".
"""

from __future__ import annotations

from ...game_state.models import GameState
from ...knowledge.augment_features import AugmentFeature
from ...knowledge.stats_provider import AugmentStatsProvider
from ..ideas import part
from .types import ComponentScore, ScoringConfig, clamp01


def readable_source(source: str) -> str:
    """`expert-tierlist:TFT Academy (..)/patch=18.3,...` -> `TFT Academy (..), patch 18.3`: dai nguon khong in ma tho.

    Giu ten + tac gia + patch tung bang (bat bien xuat xu); bo tien to loai nguon va bang lap.
    """
    import re  # noqa: PLC0415
    out: list[str] = []
    for chunk in str(source).split(","):
        name = re.sub(r"^[\w-]+:", "", chunk.strip())
        m = re.search(r"/patch=([\w.]+)(.*)$", name)
        name = name[: m.start()].strip() if m else name
        # Giu duoi sau patch, vd "(bậc kế thừa từ DA_X)": suy dien phai noi ro (stats_provider).
        text = f"{name}, patch {m.group(1)}{m.group(2)}" if m and name else name
        if text and text not in out:
            out.append(text)
    return "; ".join(out) or str(source)

NAME = "base"


def full_reason(component: ComponentScore) -> str:
    """Toan bo chu ve thanh phan `base` ma nguoi choi doc duoc, ghep lai.

    Hai manh nam o hai cho vi chung LAP khac nhau: `reason` khac nhau tung
    the nen o lai tung cot; `caveat` giong het nhau tren moi the nen hien
    MOT lan (dai trang thai o panel, mot dong cuoi o CLI).

    Bat bien SPEC 3.4.2 - "chuoi hien len phai tu to cao xuat xu cua no" -
    dat tren chuoi GHEP nay, khong dat tren rieng `reason`. Tach hai manh ma
    khong co ham nay thi bat bien mat cho de kiem.
    """
    caveat = str((component.detail or {}).get("caveat") or "")
    return f"{component.reason} ({caveat})" if caveat else component.reason


# Bac -> cau ngan: the bac thap noi no YEU O DAU, khong chi ghi bac.
TIER_WORDS = {
    "S": "Bậc S theo chuyên gia",
    "A": "Bậc A theo chuyên gia",
    "B": "Chỉ bậc B theo chuyên gia, dưới S và A",
    "C": "Chỉ bậc C theo chuyên gia, lõi yếu",
}


def tier_reason(tier: str) -> str:
    text = TIER_WORDS.get(str(tier).upper())
    if text:
        return part(f"base_tier_{str(tier).lower()}", text)
    return part("base_tier_other", f"Bậc {tier} theo chuyên gia", tier=str(tier))


class BaseScorer:
    """Chuan hoa avg placement thanh diem [0, 1], co xet co mau."""

    def __init__(self, provider: AugmentStatsProvider, config: ScoringConfig) -> None:
        self.provider = provider
        tune = config.tune(NAME)
        self.best_place = float(tune.get("best_place", 3.5))
        self.worst_place = float(tune.get("worst_place", 5.0))
        self.min_sample_n = int(tune.get("min_sample_n", 200))
        # Muc tin toi da cho mot tin hieu THU TU (bang tier do nguoi xep).
        # Khong the suy tu co mau vi bang tier khong co co mau - day la mot
        # phan xet doan, va no phai nam trong file config de ablation thay
        # duoc no dang dong gop bao nhieu.
        self.ordinal_trust = clamp01(float(tune.get("ordinal_trust", 0.8)))
        # Diem cho loi chua biet / chua co data/tier list chinh xac.
        # 0.30: duoi bac B (0.34 voi ordinal_trust 0.8) de phat rui ro thieu thong tin, tao dong co reroll.
        self.unknown_score = clamp01(float(tune.get("unknown_score", 0.30)))

    def __call__(
        self, api_name: str, feature: AugmentFeature | None, state: GameState
    ) -> ComponentScore:
        stats = self.provider.get(api_name)
        if stats is None:
            return ComponentScore(
                NAME,
                self.unknown_score,
                part("base_unknown", "Chuyên gia chưa xếp bậc, đánh giá thận trọng"),
                {
                    "avg_place": None,
                    "top4_rate": 0.0,
                    "sample_n": 0,
                    "source": getattr(self.provider, "name", "unknown"),
                    "tier": "",
                    "is_ordinal": False,
                    "trust": 0.0,
                    "is_unknown": True,
                    "caveat": f"đã tra {getattr(self.provider, 'name', 'unknown')} — không có lõi này",
                },
            )

        # Placement thap = tot, nen dao chieu khi chuan hoa.
        span = self.worst_place - self.best_place
        raw = clamp01((self.worst_place - stats.avg_place) / span) if span else 0.5

        if stats.is_ordinal:
            # Bang tier khong co co mau, nen cong thuc shrinkage theo n khong
            # ap dung duoc: no se cho trust = 0 va tin hieu bien mat hoan toan.
            # Thay bang mot tran co dinh, doc tu config. Ly do phai hien thi
            # khac han: day la THU TU do nguoi xep, khong phai so do duoc.
            trust = self.ordinal_trust
            # Menh de xuat xu GIONG HET NHAU tren moi the co bac, nen de no
            # trong `reason` la tu tay tao ra cau lap: do duoc 10/33 o tren
            # nhan playtest (A3). No di sang `caveat` de cac tang hien chi noi
            # MOT lan - bo di thi khong duoc, day la rao chan trung thuc.
            reason = tier_reason(stats.tier)
            caveat = f"bậc: {readable_source(stats.source)} — xếp hạng chủ quan, KHÔNG phải số đo"
        else:
            # Co mau nho thi keo diem ve trung tinh thay vi tin han vao no. Day la
            # shrinkage co chu y: mot augment 12 tran khong duoc phep dieu khien
            # xep hang chi vi tinh co dep so.
            trust = clamp01(stats.sample_n / self.min_sample_n) if self.min_sample_n else 1.0
            evidence = "" if stats.is_evidence else ", ít ván nên chưa chắc"
            # Con so o day KHAC nhau tung augment nen `reason` khong lap; chi
            # ten nguon la chung, va no di theo `caveat` nhu nhanh tren.
            reason = part(
                "base_measured" if stats.is_evidence else "base_measured_thin",
                f"Hạng trung bình {stats.avg_place:.2f}".replace(".", ",") + f" qua {stats.sample_n} ván" + evidence,
                avg_place=round(stats.avg_place, 2), sample_n=stats.sample_n)
            caveat = f"số đo lấy từ {stats.source}"

        score = 0.5 + (raw - 0.5) * trust
        return ComponentScore(
            NAME,
            score,
            reason,
            {
                "avg_place": stats.avg_place,
                "top4_rate": stats.top4_rate,
                "sample_n": stats.sample_n,
                "source": stats.source,
                "tier": stats.tier,
                "is_ordinal": stats.is_ordinal,
                "trust": round(trust, 3),
                "caveat": caveat,
            },
        )
