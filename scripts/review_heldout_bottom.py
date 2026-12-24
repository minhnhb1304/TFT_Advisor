"""Duyet tay 12 man held-out ma "bat huong" xep BET loi nguoi choi chon.

    .venv\\Scripts\\python scripts\\heldout_bottom_pack.py      # dung goi (mot lan; doc video)
    .venv\\Scripts\\python scripts\\review_heldout_bottom.py    # mo http://127.0.0.1:8781

Trang chi DOC goi (data/eval/heldout_bottom_review/pack.json) va ghi danh gia cua nguoi duyet
vao data/eval/heldout_bottom_review/review.json sau MOI lan doi. Khong dong den nhan, engine hay
ban ghi cham: day la phan tich sau khi cham, khong doi so held-out.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.admin_hub.server import Feature, atomic_write_json, serve_feature  # noqa: E402

PAGE = Path(__file__).with_suffix(".html")
OUT = ROOT / "data" / "eval" / "heldout_bottom_review"
PACK = OUT / "pack.json"
REVIEW = OUT / "review.json"

VERDICTS = {
    "system": "Gợi ý hệ thống hợp lý hơn",
    "equal": "Hai lựa chọn ngang nhau",
    "player": "Lựa chọn người chơi tốt hơn rõ",
    "bad_label": "Nhãn sai (plan/picked)",
    "personal": "Quyết định cá nhân/ngữ cảnh - máy khó đoán",
}
TAGS = {
    "item_bias": "thiên lõi trang bị",
    "no_utility": "bỏ lõi tiện ích",
    "random_reward": "lõi thưởng ngẫu nhiên",
    "wrong_plan": "sai hướng/plan",
    "board_info": "thiếu thông tin bàn cờ",
    "tier_skew": "tier list lệch",
    "personal_route": "lựa chọn cá nhân (đường ra trận)",
    "comp_conditional": "lõi kén bài - người chơi đã chốt bài hợp",
    "other": "khác",
}
NOTE_MAX = 4000


def empty_review() -> dict:
    return {"meta": {"pack": "data/eval/heldout_bottom_review/pack.json",
                     "verdicts": VERDICTS, "tags": TAGS}, "reviews": {}}


def load_review(path: Path = REVIEW) -> dict:
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        data.setdefault("reviews", {})
        return data
    return empty_review()


def parse_entry(row: dict) -> tuple[dict, list[str]]:
    errors = []
    verdict = row.get("verdict") or None
    if verdict is not None and verdict not in VERDICTS:
        errors.append(f"verdict lạ: {verdict}")
    tags = list(dict.fromkeys(row.get("tags") or []))
    bad = [t for t in tags if t not in TAGS]
    if bad:
        errors.append(f"tag lạ: {bad}")
    note = str(row.get("note") or "")
    if len(note) > NOTE_MAX:
        errors.append(f"ghi chú quá {NOTE_MAX} ký tự")
    return {"verdict": verdict, "tags": [t for t in TAGS if t in tags], "note": note}, errors


class HeldoutBottomFeature(Feature):
    name = "heldout-bottom"
    title = "Duyệt màn bật hướng xếp bét (held-out)"
    page = PAGE
    file_suffixes = (".jpg", ".png")

    def __init__(self, pack: Path = PACK, review: Path = REVIEW) -> None:
        super().__init__()
        self.pack_path, self.review_path = pack, review

    def pack(self) -> dict:
        if not self.pack_path.is_file():
            raise FileNotFoundError(f"chưa có {self.pack_path} — chạy scripts/heldout_bottom_pack.py trước")
        return json.loads(self.pack_path.read_text(encoding="utf-8"))

    def state(self) -> dict:
        pack = self.pack()
        base = self.pack_path.parent.relative_to(ROOT).as_posix()
        for r in pack["rounds"]:
            for f in r.get("frames", []):
                f["src"] = f"{base}/{f['path']}"
        review = load_review(self.review_path)
        return {"meta": pack["meta"], "rounds": pack["rounds"], "reviews": review["reviews"],
                "verdicts": VERDICTS, "tags": TAGS}

    def save(self, payload) -> dict:
        keys = {r["key"] for r in self.pack()["rounds"]}
        rows = (payload or {}).get("reviews") or {}
        errors: list[str] = []
        parsed = {}
        for key, row in rows.items():
            if key not in keys:
                errors.append(f"màn không có trong gói: {key}")
                continue
            entry, errs = parse_entry(row or {})
            errors.extend(f"{key}: {e}" for e in errs)
            parsed[key] = entry
        if errors:
            return {"ok": False, "errors": errors}
        review = load_review(self.review_path)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for key, entry in parsed.items():
            review["reviews"][key] = {**entry, "updated_utc": now}
        atomic_write_json(self.review_path, review, indent=1)
        done = sum(1 for k in keys if (review["reviews"].get(k) or {}).get("verdict"))
        return {"ok": True, "message": f"Đã lưu · {done}/{len(keys)} màn có kết luận", "reviews": review["reviews"]}


def make_feature() -> HeldoutBottomFeature:
    return HeldoutBottomFeature()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Duyệt các màn held-out bật hướng xếp bét lõi người chơi chọn")
    ap.add_argument("--port", type=int, default=8781)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args(argv)
    if not PACK.is_file():
        print(f"Chưa có {PACK} — chạy: .venv\\Scripts\\python scripts\\heldout_bottom_pack.py", file=sys.stderr)
        return 1
    return serve_feature(make_feature(), args.port, "Mở {url} để duyệt 12 màn bật xếp bét. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
