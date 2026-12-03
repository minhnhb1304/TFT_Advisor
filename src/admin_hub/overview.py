"""Du lieu cho tab Tong quan cua admin hub (docs/admin-hub/overview.md, UC-07/UC-08).

Ham thuan, chi doc file: phien ban, meta tung file data/, split dev/held-out, nguon nhan
cua bang dac trung, verdict file duyet, va canh bao. Bao cao "ap ban duyet" tinh o
scripts/admin_hub.py (can scripts/apply_manual_review.py) roi truyen vao `warnings`.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

DATE_KEYS = ("generated_at", "built_at", "fetched_at", "imported_at", "updated_at", "detected_at", "date")
SOURCE_KEYS = ("provider", "rated_by", "source", "source_file")

# Lenh cap nhat du lieu: chi hien de sao chep, hub khong chay (du lieu da chot 18.6).
UPDATE_COMMANDS = [
    {"label": "Sinh lại bảng đặc trưng lõi", "cmd": r".venv\Scripts\python scripts\build_augment_features.py --write"},
    {"label": "Áp bản duyệt tay (chạy thử)", "cmd": r".venv\Scripts\python scripts\apply_manual_review.py"},
    {"label": "Sinh lại bảng đồ core", "cmd": r".venv\Scripts\python scripts\build_core_items.py"},
]

# Tab Cap nhat du lieu: lenh tuong duong cac nut, de chay tay khi can (vd --only mot buoc).
REFRESH_COMMANDS = [
    {"label": "Kiểm độ tươi (offline)", "cmd": r".venv\Scripts\python scripts\refresh_data.py --check"},
    {"label": "Dò patch + kế hoạch, không ghi", "cmd": r".venv\Scripts\python scripts\refresh_data.py --preview"},
    {"label": "Chỉ chạy một bước", "cmd": r".venv\Scripts\python scripts\refresh_data.py --only crawl_metatft_tiers"},
    {"label": "Hoàn tác dữ liệu sau khi cập nhật", "cmd": "git checkout -- data config/data_sources.yaml"},
]
STALE_STATUSES = ("stale", "missing", "unreadable")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def file_meta(path: Path, root: Path) -> dict:
    """Mot dong cua bang file du lieu. File khong co meta van co dong (cot ngay de trong)."""
    row: dict[str, Any] = {"file": path.relative_to(root).as_posix(), "size_kb": round(path.stat().st_size / 1024, 1),
                           "date": None, "patch": None, "source": None, "error": None}
    try:
        data = load_json(path)
    except (OSError, ValueError) as exc:
        row["error"] = str(exc)
        return row
    meta = {}
    if isinstance(data, dict):
        meta = data.get("meta") or data.get("_meta") or data
    if not isinstance(meta, dict):
        return row
    row["date"] = next((str(meta[k]) for k in DATE_KEYS if meta.get(k)), None)
    patch = meta.get("patch") or meta.get("current_patch")
    row["patch"] = str(patch) if patch is not None else None
    row["source"] = next((str(meta[k]) for k in SOURCE_KEYS if meta.get(k)), None)
    return row


def source_kind(method: str) -> str:
    """Nhom nguon nhan cua mot loi: duyet tay / LLM / luat (giong origin_kind cua apply_manual_review)."""
    if method.startswith("manual-audit:"):
        return "manual"
    return "llm" if method.startswith("llm:") else "rule"


def playtest_summary(path: Path) -> dict:
    data = load_json(path)
    screens = data.get("screens") or []
    return {"stem": path.stem, "screens": len(screens),
            "verified": sum(1 for s in screens if s.get("status") == "verified"),
            "placement": data.get("final_placement")}


def build_overview(root: Path, review_report: dict | None = None, freshness: list[dict] | None = None) -> dict:
    """Toan bo tab Tong quan. `review_report`: dem tu apply_review (applied/unsure/...);
    `freshness`: dong cua check_all (dataset/status/detail)."""
    data_dir = root / "data"
    files = [file_meta(p, root) for p in sorted(data_dir.glob("*.json"))]

    patch_path = data_dir / "patch_state.json"
    patch = load_json(patch_path).get("current_patch") if patch_path.is_file() else None

    split_path = data_dir / "eval" / "split.json"
    videos = load_json(split_path).get("videos", []) if split_path.is_file() else []
    roles = Counter(v.get("role") for v in videos)
    by_patch = Counter(v.get("game_patch") for v in videos)

    play_dir = data_dir / "eval" / "playtest"
    playtests = [playtest_summary(p) for p in sorted(play_dir.glob("*.json"))] if play_dir.is_dir() else []

    feat_path = data_dir / "augment_features.json"
    features = load_json(feat_path) if feat_path.is_file() else {"meta": {}, "augments": {}}
    rows = features.get("augments") or {}
    kinds = Counter(source_kind(str(r.get("extraction_method", ""))) for r in rows.values())

    review_path = data_dir / "eval" / "augment_feature_review.json"
    reviews = load_json(review_path).get("reviews", {}) if review_path.is_file() else {}
    verdicts = Counter(r.get("verdict") or "chưa duyệt" for r in reviews.values())

    return {
        "patch": patch,
        "features_meta": features.get("meta") or {},
        "videos": {"total": len(videos), "development": roles.get("development", 0),
                   "heldout": roles.get("heldout", 0), "by_patch": dict(sorted(by_patch.items()))},
        "playtests": playtests,
        "features": {"total": len(rows), "by_source": {k: kinds.get(k, 0) for k in ("manual", "llm", "rule")},
                     "not_live": sum(1 for r in rows.values() if r.get("live") is False)},
        "verdicts": dict(verdicts),
        "files": files,
        "warnings": warnings(files, playtests, rows, reviews, review_report, freshness or []),
        "commands": UPDATE_COMMANDS,
    }


def warnings(files: list[dict], playtests: list[dict], rows: dict, reviews: dict,
             review_report: dict | None, freshness: list[dict] = ()) -> list[dict]:
    """Moi canh bao: level (warn/bad), text, va tab dan toi cho xu ly."""
    out: list[dict] = []
    for f in files:
        if f["error"]:
            out.append({"level": "bad", "text": f"{f['file']} không đọc được: {f['error']}", "tab": "overview"})
    if review_report:
        if review_report.get("invalid"):
            out.append({"level": "bad", "tab": "review",
                        "text": f"{review_report['invalid']} lõi vi phạm bất biến nếu áp bản duyệt"})
        if review_report.get("identity"):
            out.append({"level": "bad", "tab": "review",
                        "text": f"{review_report['identity']} lõi sửa trait_affinity, bảng không nhận sửa tay"})
        if review_report.get("applied"):
            out.append({"level": "warn", "tab": "review",
                        "text": f"{review_report['applied']} lõi có bản duyệt chưa áp vào bảng đặc trưng"})
    stale = [f"{r['dataset']} ({r['detail']})" for r in freshness if r.get("status") in STALE_STATUSES]
    if stale:
        out.append({"level": "warn", "tab": "update",
                    "text": f"{len(stale)} bảng cũ hơn patch đang lưu: {'; '.join(stale)}"})
    unreviewed = [a for a in rows if a not in reviews]
    if unreviewed:
        out.append({"level": "warn", "tab": "review", "text": f"{len(unreviewed)} lõi chưa được duyệt"})
    unsure = sum(1 for r in reviews.values() if r.get("verdict") == "unsure")
    if unsure:
        out.append({"level": "warn", "tab": "review", "text": f"{unsure} lõi đánh dấu \"chưa chắc\", giữ nhãn máy"})
    drafts = [p["stem"] for p in playtests if p["screens"] and p["verified"] < p["screens"]]
    if drafts:
        out.append({"level": "warn", "tab": "review",
                    "text": f"{len(drafts)} file nhãn video còn màn chưa duyệt: {', '.join(drafts)}"})
    return out
