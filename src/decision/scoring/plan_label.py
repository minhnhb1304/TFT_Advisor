"""Nhan huong tren THE, theo ban chat loi (docs/directional-augment/plan-labels.md, sua 2026-12-04).

Khong lien quan toi diem: `rank_by_plan()` van cham tung huong nhu cu. Ham o day chi tra loi
"loi nay thuoc nhom nhan nao" de AugmentAdvisor chon the nao hien nhan nao.

LUAT NAM O MOT CHO: `auto_group` (theo hinh thai kinh te) + bang `labels` trong
data/augment_plan_labels.json (ghi de theo api_name, dung cho loi co DIEU KIEN ep di fast va loi
tien ich; gia tri co the doi theo stage). Doi luat = sua hai cho nay, khong dong den engine.

Luat chung hien tai (loi lai eco + combat xet theo PHAN ECO, nen vang + combat -> khong nhan):
  - co XP                                -> Fast8/9
  - co luot roll (khong XP)              -> Reroll
  - chi vang, hoac khong ghi hinh thai   -> khong nhan (bai nao cung dung vang / lai suat)
  - combat khong dieu kien               -> khong nhan
  - loi co dieu kien ep fast (ham > 50 vang, nang tran lai, ngung mua tuong, vd Dau Tu+) -> bang ghi de
  - loi co dieu kien ep len cap 9 (vd Birthday Reunion) -> Fast9 (chi huong fast9)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from ...knowledge.augment_features import AugmentFeature
from .plan_fit import is_eco

FAST9 = "fast9"
FAST = "fast89"
REROLL = "reroll"
GROUPS = (FAST9, FAST, REROLL)
# Nhan tren the, viet du chu (khong dung token ngan F9/F8/R).
GROUP_LABELS = {FAST9: "Fast9", FAST: "Fast8/9", REROLL: "Reroll"}
# Huong nao cho diem cua nhom: tong cua nhom = tong cao nhat trong cac huong nay.
# Fast9 chi thuoc huong fast9 (loi ep len cap 9); Fast8/9 gom ca fast9 va fast8.
GROUP_PLANS = {FAST9: ("fast9",), FAST: ("fast9", "fast8"), REROLL: ("reroll",)}
# Nhom hiem: chi hien khi co the THUOC VE no, khong muon the khac (buoc 3 cua luat hien the khong ap dung).
# Ten thanh phan ghi vao `components` khi phat lech huong duoc ap (chi khi co phat).
OFF_PLAN = "off_plan"
# Cac huong co the bi phat. Huong "cash" ($, thieu kinh te) la ghi chu trang thai, khong phai huong: KHONG BAO GIO phat.
PENALTY_PLANS = ("fast9", "fast8", "reroll")
NATIVE_ONLY = frozenset({FAST9})

_VALUES = {"fast9": FAST9, "fast": FAST, "reroll": REROLL, "none": None}
VALUE_KEYS = tuple(_VALUES)
# Khoa cua dang day du {"group": .., "off_plan_penalty": .., "penalty_by_plan": {..}, "note": ..}; dang cu chi co "default"/so stage.
_EXTENDED_KEYS = ("group", "off_plan_penalty", "penalty_by_plan", "note")


def auto_group(feature: AugmentFeature | None) -> str | None:
    """Luat chung theo hinh thai kinh te (khong xet dieu kien cua tung loi - cai do o bang ghi de)."""
    if feature is None or not is_eco(feature):
        return None
    types = set(feature.econ_type)
    if "xp" in types:
        return FAST
    if "reroll" in types:
        return REROLL
    return None


def _steps(raw: Any, api: str) -> dict[int, str | None]:
    """Gia tri nhan (chuoi, hoac {"default": v, "4": v2}) -> {stage bat dau: nhom}."""
    steps = raw if isinstance(raw, dict) else {"default": raw}
    bad = [v for v in steps.values() if v not in _VALUES]
    if bad:
        raise ValueError(f"augment_plan_labels: {api}: giá trị không hợp lệ {bad}")
    return {0 if k == "default" else int(k): _VALUES[v] for k, v in steps.items()}


def parse_penalty(raw: Any, api: str = "") -> float | None:
    """Phat hop le nam trong [0, 1) (phan bi tru khoi tong); rong/None = khong co."""
    if raw is None or raw == "":
        return None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not 0 <= raw < 1:
        raise ValueError(f"augment_plan_labels: {api}: phạt phải trong [0, 1), gặp {raw!r}")
    return float(raw)


def parse_plan_penalties(raw: Any, api: str = "") -> dict[str, float]:
    """`penalty_by_plan` = {"fast9": p, "fast8": p, "reroll": p}; bo qua o rong."""
    if raw is None or raw == {}:
        return {}
    if not isinstance(raw, dict):
        raise ValueError(f"augment_plan_labels: {api}: penalty_by_plan phải là object, gặp {raw!r}")
    bad = [k for k in raw if k not in PENALTY_PLANS]
    if bad:
        raise ValueError(f"augment_plan_labels: {api}: penalty_by_plan có hướng lạ {bad}")
    out = {}
    for plan, value in raw.items():
        p = parse_penalty(value, api)
        if p is not None:
            out[plan] = p
    return out


class PlanLabelTable:
    """Bang gan tay api_name -> nhom nhan (+ he so lech huong). Rong = chi dung `auto_group`.

    Gia tri trong file, mot trong ba dang (dang cu van doc duoc):
      "fast9" | "fast" | "reroll" | "none"                 nhan, moi stage nhu nhau
      {"default": v, "4": v2}                              doi nhan tu stage 4 tro di
      {"group": <hai dang tren>, "off_plan_penalty": 0.4, "penalty_by_plan": {"fast8": 0.25}, "note": ".."}
                                                           dang day du, moi truong tuy chon
    `off_plan_penalty` [0, 1): phan BI TRU cua tong (tong *= 1 - phat) o moi huong KHONG thuoc nhom cua loi
    (xem `GROUP_PLANS`); loi khong nhan (nhom None) thi phat chung khong co tac dung.
    `penalty_by_plan`: phat rieng tung huong (fast9/fast8/reroll), uu tien hon phat chung, dung duoc ca khi
    khong co nhom. Thieu `group` trong dang day du = nhom theo luat chung (`auto_group`).
    Huong "cash" ($) khong bao gio bi phat.
    """

    def __init__(self, data: Mapping[str, Any] | None = None) -> None:
        self.overrides: dict[str, dict[int, str | None]] = {}
        self.penalties: dict[str, float] = {}
        self.plan_penalties: dict[str, dict[str, float]] = {}
        self.notes: dict[str, str] = {}
        for api, raw in dict((data or {}).get("labels") or {}).items():
            if isinstance(raw, dict) and any(k in raw for k in _EXTENDED_KEYS):
                if raw.get("group") is not None:
                    self.overrides[api] = _steps(raw["group"], api)
                penalty = parse_penalty(raw.get("off_plan_penalty"), api)
                if penalty is not None:
                    self.penalties[api] = penalty
                by_plan = parse_plan_penalties(raw.get("penalty_by_plan"), api)
                if by_plan:
                    self.plan_penalties[api] = by_plan
                if raw.get("note"):
                    self.notes[api] = str(raw["note"])
            else:
                self.overrides[api] = _steps(raw, api)

    @classmethod
    def load(cls, path: Path) -> "PlanLabelTable":
        if not path.is_file():
            return cls()
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def group(self, api_name: str, feature: AugmentFeature | None, stage: int = 0) -> str | None:
        """Nhom nhan cua loi: FAST9 / FAST / REROLL / None (khong nhan)."""
        steps = self.overrides.get(api_name)
        if steps is None:
            return auto_group(feature)
        start = max((k for k in steps if k <= stage), default=min(steps))
        return steps[start]

    def off_plan_penalties(self, api_name: str, feature: AugmentFeature | None, stage: int = 0) -> dict[str, float] | None:
        """{huong: phat} (> 0) cho cac huong bi phat, hoac None khi loi khong co phat nao.

        Moi huong: `penalty_by_plan[huong]` neu co, khong thi phat chung neu huong KHONG thuoc nhom cua loi, khong thi 0.
        """
        general = self.penalties.get(api_name)
        by_plan = self.plan_penalties.get(api_name, {})
        if general is None and not by_plan:
            return None
        group = self.group(api_name, feature, stage)
        in_group = GROUP_PLANS[group] if group is not None else None
        out = {}
        for plan in PENALTY_PLANS:
            if plan in by_plan:
                p = by_plan[plan]
            elif general is not None and in_group is not None and plan not in in_group:
                p = general
            else:
                continue
            if p > 0:
                out[plan] = p
        return out or None
