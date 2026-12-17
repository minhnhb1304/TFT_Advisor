"""Trang duyet nhan huong tren the (docs/directional-augment/plan-labels.md): gan tay nhan + he so lech huong.

    .venv\\Scripts\\python scripts\\review_plan_labels.py            # mo http://127.0.0.1:8771

Moi dong la mot loi: toan bo loi kinh te dang chay (~130) + loi combat CO DIEU KIEN (tim bang heuristic:
board_condition / trait_count_reward, hoac mo ta nhac cap, "sao"...). Loi combat con lai chi hien khi bat
loc "hien moi loi combat". Sua nhan / he so / ghi chu roi Luu: chi dong DA SUA duoc ghi vao
data/augment_plan_labels.json (ghi nguyen tu); muc khac trong file giu nguyen. Dong khop nhan tu dong
va khong co he so/ghi chu thi khong can muc nao (muc cu bi go khi nguoi duyet dua ve "= tu dong").
Engine doc file nay luc khoi dong: sua xong phai mo lai app / replay.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from review_augment_features import load_datatft, render_desc  # noqa: E402
from src.admin_hub.server import Feature, atomic_write_json, serve_feature  # noqa: E402
from src.decision.scoring.plan_label import GROUP_LABELS, VALUE_KEYS, PENALTY_PLANS, PlanLabelTable, auto_group, require_gold_now_file, is_gold_now_econ, parse_gold_now, parse_penalty, parse_plan_penalties  # noqa: E402
from src.knowledge.augment_features import OFFER_ROUNDS, AugmentFeature, FeatureTable  # noqa: E402
from src.knowledge.cdragon_client import apply_overrides  # noqa: E402
from src.utils.settings import DEFAULT_PATH, Settings  # noqa: E402

PAGE = Path(__file__).with_suffix(".html")
LABELS = ROOT / "data/augment_plan_labels.json"
STAGE_KEY = "4"                         # trang chi sua moc doi nhan tu stage 4 (khoa khac trong file duoc giu)
VALUE_NAMES = {"fast9": GROUP_LABELS["fast9"], "fast": GROUP_LABELS["fast89"], "reroll": GROUP_LABELS["reroll"],
               "none": "không nhãn"}
GROUP_TO_VALUE = {"fast9": "fast9", "fast89": "fast", "reroll": "reroll"}
# Loi combat "co dieu kien": mo ta nhac cap/sao/moc thang cap (EN hoac VN). Heuristic, nguoi duyet quyet.
RE_CONDITION = re.compile(
    r"\b(?:at|reach(?:ing)?|hit(?:ting)?|on)\s+level\b|\blevel\s+\d|\blevel\s*up\b|\bstar\b|-star|"
    r"lên cấp|ở cấp|đạt cấp|cấp\s*\d|\d\s*sao\b", re.IGNORECASE)


def combat_reasons(feature: dict, desc_en: str, desc_vi: str) -> list[str]:
    """Ly do loi combat nay NEN duoc xem (rong = khong nghi la co dieu kien)."""
    out = []
    if feature.get("board_condition"):
        out.append(f"điều kiện bàn: {feature['board_condition']}")
    if feature.get("trait_count_reward"):
        out.append("thưởng theo số tộc/hệ")
    if RE_CONDITION.search(desc_en) or RE_CONDITION.search(desc_vi):
        out.append("mô tả nhắc cấp / sao")
    return out


def round_rank(rounds: list[str]) -> int:
    return OFFER_ROUNDS.index(rounds[0]) if rounds and rounds[0] in OFFER_ROUNDS else len(OFFER_ROUNDS)


def build_rows(features: dict[str, AugmentFeature], en_items: list[dict], vi_items: list[dict], datatft: dict,
               icons_dir: Path, gold_auto: dict | None = None) -> list[dict]:
    """Moi loi dang chay (live) mot dong, da xep: kinh te (econ_type rong truoc) -> combat nghi co dieu kien -> con lai.

    `gold_auto` = {api: {"value", "why"}} tu data/augment_gold_now.json (scripts/gen_augment_gold_now.py).
    """
    en = {str(i.get("apiName")): i for i in en_items if i.get("isAugment")}
    vi = {str(i.get("apiName")): i for i in vi_items if i.get("isAugment")}
    rows = []
    for api, feature in features.items():
        f = feature.to_dict()
        if not f.get("live"):
            continue
        econ = "econ" in (f.get("categories") or [])
        d_en = render_desc(en.get(api, {}).get("desc", ""), en.get(api, {}).get("effects", {}))
        d_vi = render_desc(vi.get(api, {}).get("desc", ""), vi.get(api, {}).get("effects", {}))
        reasons = [] if econ else combat_reasons(f, d_en, d_vi)
        rounds = list(f.get("offer_rounds") or []) or [
            r for r in OFFER_ROUNDS if r in (datatft.get(api) or {}).get("rounds", [])]
        icon = icons_dir / f"{api}.png"
        rows.append({
            "api_name": api,
            "name_vi": vi.get(api, {}).get("name") or f.get("name") or api,
            "name_en": en.get(api, {}).get("name") or f.get("name") or api,
            "rounds": rounds,
            "desc_vi": d_vi, "desc_en": d_en,
            "econ_type": list(f.get("econ_type") or []),
            "categories": list(f.get("categories") or []),
            "kind": "econ" if econ else "combat",
            "candidate": bool(reasons), "reasons": reasons,
            "icon": icon.relative_to(ROOT).as_posix() if icon.is_file() and ROOT in icon.parents else None,
            "auto": GROUP_TO_VALUE.get(auto_group(feature) or ""),
            # "Vang ngay": chi loi kinh te moi co o duyet
            "econ_ctl": is_gold_now_econ(feature),
            "gold_now_auto": int((gold_auto or {}).get(api, {}).get("value", 0)),
            "gold_now_why": (gold_auto or {}).get(api, {}).get("why", ""),
        })

    def order(r: dict) -> tuple:
        tier = 0 if r["kind"] == "econ" else (1 if r["candidate"] else 2)
        return (tier, bool(r["econ_type"]) if tier == 0 else False, round_rank(r["rounds"]), r["name_vi"].lower())

    rows.sort(key=order)
    return rows


def split_entry(raw) -> dict:
    """Muc trong file -> {"label", "stage4", "penalty", "by_plan", "note", "gold_now", "extra"} cho trang (rong = "= tu dong")."""
    out = {"label": "", "stage4": "", "penalty": None, "by_plan": {}, "note": "", "gold_now": None, "extra": {}}
    group = raw
    if isinstance(raw, dict) and any(k in raw for k in ("group", "off_plan_penalty", "penalty_by_plan", "note", "gold_now")):
        group = raw.get("group")
        out["gold_now"] = raw.get("gold_now")
        out["penalty"] = raw.get("off_plan_penalty")
        out["by_plan"] = dict(raw.get("penalty_by_plan") or {})
        out["note"] = raw.get("note") or ""
    if isinstance(group, dict):
        out["label"] = group.get("default") or ""
        out["stage4"] = group.get(STAGE_KEY) or ""
        out["extra"] = {k: v for k, v in group.items() if k not in ("default", STAGE_KEY)}
    elif isinstance(group, str):
        out["label"] = group
    return out


def _group_of(value: str) -> str | None:
    return PlanLabelTable({"labels": {"x": value}}).overrides["x"][0]


def make_entry(label: str, stage4: str, penalty: float | None, by_plan: dict, note: str, extra: dict, auto: str | None,
               gold_now: int | None = None, auto_gold: int = 0):
    """Nguoc lai `split_entry`: gia tri de ghi vao file, hoac None neu khong can muc nao."""
    group = None
    if stage4 or extra:
        group = {"default": label or auto or "none", **({STAGE_KEY: stage4} if stage4 else {}), **extra}
    elif label and _group_of(label) != _group_of(auto or "none"):
        group = label
    if gold_now == auto_gold:
        gold_now = None                       # trung gia tri tu dong: khong ghi
    if penalty is None and not by_plan and not note and gold_now is None:
        return group
    entry: dict = {}
    if group is not None:
        entry["group"] = group
    if penalty is not None:
        entry["off_plan_penalty"] = penalty
    if by_plan:
        entry["penalty_by_plan"] = by_plan
    if note:
        entry["note"] = note
    if gold_now is not None:
        entry["gold_now"] = gold_now
    return entry


def clean_penalty(raw) -> float | None:
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if isinstance(raw, str):
        try:
            raw = float(raw.strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"phạt không phải số: {raw!r}") from None
    return parse_penalty(raw)


def clean_gold_now(raw) -> int | None:
    """Trang gui "" (tu dong) | so nguyen >= 0 (chuoi hoac so); gia tri khac -> loi."""
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return None
    if isinstance(raw, str):
        if not raw.strip().isdigit():
            raise ValueError(f"Vàng ngay phải là số nguyên >= 0, gặp {raw!r}")
        raw = int(raw.strip())
    return parse_gold_now(raw)


def clean_by_plan(raw) -> dict:
    """{"fast9": "", "fast8": "0,1", ..} -> {"fast8": 0.1}: o trong = roi ve phat chung."""
    raw = raw or {}
    return parse_plan_penalties({k: clean_penalty(raw.get(k)) for k in PENALTY_PLANS if clean_penalty(raw.get(k)) is not None})


class PlanLabelsFeature(Feature):
    name = "plan-labels"
    knowledge = True
    title = "Nhãn hướng"
    page = PAGE
    file_suffixes = (".png",)

    def __init__(self, rows: list[dict], labels_path: Path = LABELS) -> None:
        super().__init__()
        self.rows = rows
        self.labels_path = labels_path
        self.by_api = {r["api_name"]: r for r in rows}

    def load(self) -> dict:
        if self.labels_path.is_file():
            return json.loads(self.labels_path.read_text(encoding="utf-8"))
        return {"meta": {}, "labels": {}}

    def state(self) -> dict:
        labels = self.load().get("labels") or {}
        rows = [{**r, "current": split_entry(labels[r["api_name"]]) if r["api_name"] in labels else None}
                for r in self.rows]
        try:
            shown = self.labels_path.relative_to(ROOT).as_posix()
        except ValueError:
            shown = str(self.labels_path)
        return {"rows": rows, "values": [{"value": k, "text": VALUE_NAMES[k]} for k in VALUE_KEYS],
                "path": shown}

    def summary(self) -> dict:
        labels = self.load().get("labels") or {}
        return {"done": sum(1 for r in self.rows if r["api_name"] in labels), "total": len(self.rows),
                "unit": "lõi đã gắn tay"}

    def save(self, payload) -> dict:
        """payload = {"rows": {api: {"label", "stage4", "penalty", "by_plan", "note", "gold_now"}}}: chi cac dong da sua."""
        edits = (payload or {}).get("rows") or {}
        errors: list[str] = []
        data = self.load()
        labels = dict(data.get("labels") or {})
        for api, edit in edits.items():
            row = self.by_api.get(api)
            if row is None:
                errors.append(f"{api}: không có trong danh sách lõi")
                continue
            label, stage4 = str(edit.get("label") or ""), str(edit.get("stage4") or "")
            bad = [v for v in (label, stage4) if v and v not in VALUE_KEYS]
            if bad:
                errors.append(f"{api}: nhãn không hợp lệ {bad}")
                continue
            try:
                penalty = clean_penalty(edit.get("penalty"))
                by_plan = clean_by_plan(edit.get("by_plan"))
                current = split_entry(labels[api]) if api in labels else split_entry(None)
                # Dong khong gui khoa `gold_now` -> giu ghi de dang luu (khong xoa ngam).
                gold_now = clean_gold_now(edit["gold_now"]) if "gold_now" in edit else current["gold_now"]
                if gold_now is not None and not row["econ_ctl"] and gold_now != current["gold_now"]:
                    raise ValueError("lõi không phải lõi kinh tế, không có cột Vàng ngay")
            except ValueError as exc:
                errors.append(f"{api}: {exc}")
                continue
            extra = current["extra"]
            entry = make_entry(label, stage4, penalty, by_plan, str(edit.get("note") or "").strip(), extra, row["auto"],
                               gold_now, row["gold_now_auto"])
            if entry is None:
                labels.pop(api, None)
            else:
                labels[api] = entry
        if errors:
            return {"ok": False, "errors": errors[:20]}
        data["labels"] = labels
        atomic_write_json(self.labels_path, data, indent=2)
        message = f"đã lưu {len(edits)} dòng; file có {len(labels)} mục"
        print(message, flush=True)
        return {"ok": True, "message": message}


def make_feature() -> PlanLabelsFeature:
    features = FeatureTable.load(ROOT / "data/augment_features.json").features
    cache = ROOT / "data/cdragon_cache"
    en = apply_overrides(json.loads((cache / "en_us.json").read_text(encoding="utf-8")), "en_us")
    vi = apply_overrides(json.loads((cache / "vi_vn.json").read_text(encoding="utf-8")), "vi_vn")
    gold_auto = json.loads(require_gold_now_file(Settings.load(ROOT / DEFAULT_PATH).path("augment_gold_now"))
                           .read_text(encoding="utf-8")).get("augments", {})
    rows = build_rows(features, en.get("items", []), vi.get("items", []),
                      load_datatft(ROOT / "data/augment_rounds.datatft.json"), ROOT / "data/augment_icons", gold_auto)
    return PlanLabelsFeature(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8771)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    feature = make_feature()
    return serve_feature(feature, args.port, f"Mở {{url}} để gắn nhãn hướng cho {len(feature.rows)} lõi. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
