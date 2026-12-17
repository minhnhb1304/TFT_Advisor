"""Trang duyet CHU ly do theo kind (audit-reason-text, dot 0.2): moi kind 3-6 loi that, nguoi choi bam Dung / Sai / Sua.

    .venv\\Scripts\\python scripts\\review_reason_kinds.py      # mo http://127.0.0.1:8775
    (hoac trong admin hub: /review/reason-kinds/)

Doc data/reason_kind_matrix.json (scripts/reason_kind_matrix.py sinh) va data/augment_phrasing.json (bang `payoff`
cua loi tra dan). Ghi data/reason_review.json (ghi nguyen tu, giu khoa ghi cua Feature): moi mau luu kind, loi,
cau, `hash` cua cau. Cau doi (hash khac) -> mau ve "chua duyet" (tests/test_reason_review.py). Chi 127.0.0.1.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.admin_hub.server import Feature, atomic_write_json, serve_feature  # noqa: E402
from src.knowledge.augment_phrasing import PAYOFFS  # noqa: E402

PAGE = Path(__file__).with_suffix(".html")
MATRIX = ROOT / "data" / "reason_kind_matrix.json"
REVIEW = ROOT / "data" / "reason_review.json"
PHRASING = ROOT / "data" / "augment_phrasing.json"
STATUSES = ("ok", "wrong", "edit")
# Khong buoc nao dua cau de xuat / payoff sua vao engine: trang chi nhan Dung/Sai + ghi chu.
NO_TEXT_EDIT = "câu do code sinh; sửa ở mẫu code (trang này chỉ ghi Đúng/Sai + ghi chú)"
# Kind can nguoi dung xac nhan ve game (bang-loi.md, cot [XN]) - hien truoc tren trang.
XN_KINDS = {
    "tempo_pace": "#1 mốc cấp theo vòng", "state_note_lower": "#1/#10 câu trạng thái",
    "state_note_higher": "#1/#10 câu trạng thái", "core_off_damage": "#2 loại sát thương của lõi",
    "tempo_stack_time": "#4 lõi trả dần", "tempo_round_time": "#4 lõi trả dần", "tempo_later_time": "#4 lõi trả dần",
    "econ_early_round": "#4 lõi trả dần", "econ_early_later": "#4 lõi trả dần",
    "combo_triad": "#9 lõi lai", "board_trait_one": "#17 tướng lõi tặng", "board_trait_none": "#17 tướng lõi tặng",
    "fit_turn_hp_power": "#18 luật 4-2 trên 70 Máu", "fit_no_unwanted_xp": "#19 Reroll và Kinh nghiệm",
    "fit_no_needs_power": "#20 Fast 8 lấy kinh tế ở 2-1", "verdict_depletion": "#22 lõi đã hiện",
    "combo_pair": "#23 cờ chống chịu",
}


def load_json(path: Path, default: dict) -> dict:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def empty_review() -> dict:
    return {"meta": {"purpose": "Duyet chu ly do theo kind (scripts/review_reason_kinds.py). Moi mau: kind, loi, "
                                "cau, hash cua cau, trang thai ok/wrong/edit, cau de xuat. Hash khac cau hien tai = "
                                "chua duyet lai."},
            "reviews": {}, "payoff": {}}


def descriptions() -> dict[str, dict[str, str]]:
    """apiName -> {"vi", "en", "name_vi", "name_en"}: mo ta da thay so (review_augment_features.render_desc) + ten."""
    from review_augment_features import render_desc  # noqa: PLC0415
    from src.knowledge.cdragon_client import apply_overrides  # noqa: PLC0415

    cache = ROOT / "data" / "cdragon_cache"
    out: dict[str, dict[str, str]] = {}
    for lang, key in (("en_us", "en"), ("vi_vn", "vi")):
        path = cache / f"{lang}.json"
        if not path.is_file():
            continue
        items = apply_overrides(json.loads(path.read_text(encoding="utf-8")), lang).get("items", [])
        for item in items:
            if item.get("isAugment"):
                row = out.setdefault(str(item.get("apiName")), {})
                row[key] = render_desc(item.get("desc", ""), item.get("effects", {}))
                row[f"name_{key}"] = str(item.get("name") or "")
    return out


class ReasonKindsFeature(Feature):
    name = "reason-kinds"
    knowledge = True
    title = "Chữ lý do theo kind"
    page = PAGE

    def __init__(self, matrix: dict, phrasing: dict, review_path: Path = REVIEW,
                 descs: dict[str, dict[str, str]] | None = None) -> None:
        super().__init__()
        self.matrix = matrix
        self.phrasing = phrasing
        self.review_path = review_path
        self.descs = descs or {}
        # Kind khoa (chu chep nguyen, khong gui LLM) khong can duyet chu.
        self.samples = {s["id"]: s for k in matrix.get("kinds", {}).values() if not k.get("locked")
                        for s in k.get("samples", [])}

    def load(self) -> dict:
        data = load_json(self.review_path, empty_review())
        data.setdefault("reviews", {})
        data.setdefault("payoff", {})
        return data

    @staticmethod
    def status_of(sample: dict, review: dict | None) -> str:
        """"" chua duyet | ok / wrong / edit | "stale" (da duyet cau CU, cau da doi)."""
        if not review or review.get("status") not in STATUSES:
            return ""
        return review["status"] if review.get("hash") == sample["hash"] else "stale"

    def state(self) -> dict:
        data = self.load()
        reviews = data["reviews"]
        kinds = []
        for kind, info in self.matrix.get("kinds", {}).items():
            if info.get("locked"):
                continue
            samples = [{**s, "status": self.status_of(s, reviews.get(s["id"])),
                        "suggestion": (reviews.get(s["id"]) or {}).get("suggestion", ""),
                        "note": (reviews.get(s["id"]) or {}).get("note", "")} for s in info.get("samples", [])]
            kinds.append({"kind": kind, "xn": XN_KINDS.get(kind, ""), "criteria": info.get("criteria", []),
                          "polarity": info.get("polarity", ""), "n_aug": len(info.get("augments", [])),
                          "augments": [a["name"] for a in info.get("augments", [])][:60],
                          "texts": info.get("texts", 0), "samples": samples})
        kinds.sort(key=lambda k: (not k["xn"], not k["samples"], k["kind"]))
        payoff = []
        for api, row in (self.phrasing.get("augments") or {}).items():
            if not row.get("payoff"):
                continue
            rev = data["payoff"].get(api) or {}
            payoff.append({"api": api, "name_vi": self.descs.get(api, {}).get("name_vi", ""),
                           "payoff": row["payoff"], "when": row.get("when", ""),
                           "desc_vi": self.descs.get(api, {}).get("vi", ""), "desc_en": self.descs.get(api, {}).get("en", ""),
                           "status": rev.get("status", ""), "fix_payoff": rev.get("payoff", ""),
                           "fix_when": rev.get("when", ""), "note": rev.get("note", "")})
        try:
            shown = self.review_path.relative_to(ROOT).as_posix()
        except ValueError:
            shown = str(self.review_path)
        return {"kinds": kinds, "payoff": payoff, "payoffs": list(PAYOFFS), "path": shown,
                "missing": self.matrix.get("meta", {}).get("kinds_without_sample", [])}

    def summary(self) -> dict:
        reviews = self.load()["reviews"]
        done = sum(1 for sid, s in self.samples.items() if self.status_of(s, reviews.get(sid)) in STATUSES)
        return {"done": done, "total": len(self.samples), "unit": "mẫu câu đã duyệt"}

    def save(self, payload) -> dict:
        """payload = {"reviews": {id: {"status", "suggestion", "note"}}, "payoff": {api: {"status", "payoff", "when", "note"}}}."""
        payload = payload or {}
        errors: list[str] = []
        data = self.load()
        reviews, payoff = dict(data["reviews"]), dict(data["payoff"])
        today = date.today().isoformat()
        for sid, edit in (payload.get("reviews") or {}).items():
            sample = self.samples.get(sid)
            if sample is None:
                errors.append(f"{sid}: không có mẫu này trong ma trận")
                continue
            status = str((edit or {}).get("status") or "")
            if status and status not in STATUSES:
                errors.append(f"{sid}: trạng thái lạ {status!r}")
                continue
            suggestion = str((edit or {}).get("suggestion") or "").strip()
            old = reviews.get(sid) or {}
            # Chi giu nguyen "Sua cau" cu (neu co), khong nhan sua cau moi
            if (status == "edit" or suggestion) and (old.get("status"), old.get("suggestion", "")) != (status, suggestion):
                errors.append(f"{sid}: {NO_TEXT_EDIT}")
                continue
            if not status:
                reviews.pop(sid, None)
                continue
            reviews[sid] = {"kind": sample["kind"], "api": sample.get("api", ""), "text": sample["text"],
                            "hash": sample["hash"], "status": status, "suggestion": suggestion,
                            "note": str((edit or {}).get("note") or "").strip(), "at": today}
        known = {a for a, r in (self.phrasing.get("augments") or {}).items() if r.get("payoff")}
        for api, edit in (payload.get("payoff") or {}).items():
            if api not in known:
                errors.append(f"{api}: không có trong bảng payoff")
                continue
            status = str((edit or {}).get("status") or "")
            fix = str((edit or {}).get("payoff") or "")
            if status not in ("", "ok", "wrong") or (fix and fix not in PAYOFFS):
                errors.append(f"{api}: giá trị lạ")
                continue
            when = str((edit or {}).get("when") or "").strip()
            old = payoff.get(api) or {}
            if (fix, when) != (old.get("payoff", ""), old.get("when", "")):
                errors.append(f"{api}: {NO_TEXT_EDIT}")
                continue
            if not status:
                payoff.pop(api, None)
                continue
            payoff[api] = {"status": status, "payoff": fix, "when": when,
                           "note": str((edit or {}).get("note") or "").strip(), "at": today}
        if errors:
            return {"ok": False, "errors": errors[:20]}
        data["reviews"], data["payoff"] = reviews, payoff
        atomic_write_json(self.review_path, data, indent=1)
        message = f"đã lưu; file có {len(reviews)} mẫu câu và {len(payoff)} dòng payoff đã duyệt"
        print(message, flush=True)
        return {"ok": True, "message": message}


def make_feature() -> ReasonKindsFeature:
    matrix = load_json(MATRIX, {"meta": {}, "kinds": {}})
    return ReasonKindsFeature(matrix, load_json(PHRASING, {"augments": {}}), REVIEW, descriptions())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8775)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    feature = make_feature()
    return serve_feature(feature, args.port, f"Mở {{url}} để duyệt {len(feature.samples)} mẫu câu. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
