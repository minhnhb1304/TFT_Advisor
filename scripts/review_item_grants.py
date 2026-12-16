"""Trang duyet SO LUONG va THOI DIEM do ma tung loi tang (audit-scoring B), cho thanh phan item_fit.

    .venv\\Scripts\\python scripts\\review_item_grants.py --seed     # tao data/augment_item_grants.json tu ban nhap
    .venv\\Scripts\\python scripts\\review_item_grants.py            # mo http://127.0.0.1:8776
    (hoac trong admin hub: /review/item-grants/)

Ban nhap: local_docs/audit-scoring/b-so-luong-do.draft.json. File duyet: data/augment_item_grants.json (ghi nguyen
tu, giu khoa ghi cua Feature). Moi dong: kind comp|done|emblem, qty, delay (so tran dau sau khi chon loi; null =
ngay), how chosen|fixed|random. v = min(1, tong amount*qty*q*discount / muc chuan theo bac). Trang tinh v moi tai cho
bang hang so trong meta.rules. KHONG doi diem: engine chua doc file nay. Chi 127.0.0.1.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.admin_hub.server import Feature, atomic_write_json, serve_feature  # noqa: E402
from src.decision.scoring.item_fit import DEFAULT_AMOUNT, DEFAULT_USABILITY, grant_shape  # noqa: E402
from src.knowledge import vi_names  # noqa: E402
from src.knowledge.augment_features import AugmentFeature  # noqa: E402

PAGE = Path(__file__).with_suffix(".html")
FEATURES = ROOT / "data" / "augment_features.json"
GRANTS = ROOT / "data" / "augment_item_grants.json"
DRAFT = ROOT / "local_docs" / "audit-scoring" / "b-so-luong-do.draft.json"

KINDS = ("comp", "done", "emblem", "artifact", "radiant")
HOWS = ("chosen", "fixed", "random")
GROUPS = ("", "dk", "cap", "?")
STATUSES = ("todo", "ok", "edit")
TIERS = {1: "Bạc", 2: "Vàng", 3: "KC"}
RULES = {
    # nguoi choi 2026-12-16: Tao Tac ~ 3 manh, do Anh Sang ~ 4 manh
    "amount": {"comp": 1.0, "done": 2.0, "emblem": 2.0, "artifact": 3.0, "radiant": 4.0},
    # q theo how roi kind: chosen / fixed = 1; random thieu kem hon do duoc chon
    "q": {"chosen": {"comp": 1.0, "done": 1.0, "emblem": 1.0, "artifact": 1.0, "radiant": 1.0},
          "fixed": {"comp": 1.0, "done": 1.0, "emblem": 1.0, "artifact": 1.0, "radiant": 1.0},
          # Tao Tac / Anh Sang ngau nhien: nguoi choi 2026-12-16 = 0.85
          "random": {"comp": 0.9, "done": 0.8, "emblem": 0.8, "artifact": 0.85, "radiant": 0.85}},
    # discount theo so tran dau d: [[d toi da, he so]], qua moc cuoi = `beyond`; null (ngay) = 1.0
    "delay": {"steps": [[2, 1.0], [6, 0.8], [12, 0.6]], "beyond": 0.4},
    "cap": {"1": 2.0, "2": 3.0, "3": 4.0},
    "group": {"dk": "điều kiện giao tranh", "cap": "theo cấp", "?": "chưa chắc"},
}


def discount(delay, rules: dict = RULES) -> float:
    if delay is None:
        return 1.0
    for limit, factor in rules["delay"]["steps"]:
        if delay <= limit:
            return float(factor)
    return float(rules["delay"]["beyond"])


def v_new(grants: list[dict], tier: int, rules: dict = RULES) -> float:
    total = sum(rules["amount"][g["kind"]] * g["qty"] * rules["q"][g["how"]][g["kind"]] * discount(g["delay"], rules)
                for g in grants)
    return min(1.0, total / rules["cap"][str(tier)])


def v_old(feature: AugmentFeature) -> float:
    """Gia tri engine dang dung: moi key item_grants mot lan, tran 2."""
    total = sum(DEFAULT_AMOUNT.get(k, 1.0) * DEFAULT_USABILITY.get(h, 1.0)
                for k, h in (grant_shape(g, feature) for g in feature.item_grants))
    return min(1.0, total / 2.0)


def load_features() -> dict[str, dict]:
    return json.loads(FEATURES.read_text(encoding="utf-8"))["augments"]


def graded_apis(features: dict[str, dict]) -> list[str]:
    return [a for a, f in features.items() if f.get("item_grants") and f.get("live") is not False]


def seed(path: Path = GRANTS, draft: Path = DRAFT, force: bool = False) -> int:
    """Tao file duyet tu ban nhap, status todo. Co file roi thi tu choi (tru khi --force)."""
    if path.exists() and not force:
        raise SystemExit(f"{path} đã có; dùng --force để ghi đè (mất mọi bản duyệt).")
    rows = json.loads(draft.read_text(encoding="utf-8"))
    features = load_features()
    unknown = [a for a in rows if a not in features]
    missing = [a for a in graded_apis(features) if a not in rows]
    if unknown or missing:
        raise SystemExit(f"bản nháp lệch augment_features: không có trong features {unknown}, thiếu {missing}")
    data = {"meta": {"purpose": "So luong va thoi diem do moi loi tang (scripts/review_item_grants.py). Engine item_fit "
                                "se doc file nay sau; v = min(1, tong amount*qty*q*discount / muc chuan theo bac).",
                     "rules": RULES},
            "augments": {a: {**rows[a], "status": "todo", "comment": ""} for a in sorted(rows)}}
    atomic_write_json(path, data, indent=1)
    print(f"đã tạo {path} với {len(rows)} lõi")
    return len(rows)


def validate_row(api: str, row, known: set[str]) -> list[str]:
    """Loi cua mot dong (rong = hop le)."""
    if api not in known:
        return [f"{api}: không phải lõi có item_grants"]
    if not isinstance(row, dict):
        return [f"{api}: dữ liệu không phải object"]
    grants = row.get("grants")
    if not isinstance(grants, list):
        return [f"{api}: grants phải là danh sách"]
    errors = []
    for i, g in enumerate(grants, 1):
        where = f"{api} dòng {i}"
        if not isinstance(g, dict):
            errors.append(f"{where}: không phải object")
            continue
        if g.get("kind") not in KINDS:
            errors.append(f"{where}: kind lạ {g.get('kind')!r}")
        if g.get("how") not in HOWS:
            errors.append(f"{where}: how lạ {g.get('how')!r}")
        qty, delay = g.get("qty"), g.get("delay")
        if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
            errors.append(f"{where}: qty phải là số nguyên >= 1 (nhận {qty!r})")
        if delay is not None and (isinstance(delay, bool) or not isinstance(delay, int) or delay < 0):
            errors.append(f"{where}: delay phải trống hoặc số nguyên >= 0 (nhận {delay!r})")
    if row.get("group", "") not in GROUPS:
        errors.append(f"{api}: group lạ {row.get('group')!r}")
    if row.get("status") not in STATUSES:
        errors.append(f"{api}: status lạ {row.get('status')!r}")
    return errors


class ItemGrantsFeature(Feature):
    name = "item-grants"
    title = "Số lượng đồ lõi tặng"
    page = PAGE

    def __init__(self, features: dict[str, dict], path: Path = GRANTS, descs: dict | None = None) -> None:
        super().__init__()
        self.features = features
        self.path = path
        self.descs = descs or {}
        self.apis = set(graded_apis(features))

    def load(self) -> dict:
        if not self.path.is_file():
            raise FileNotFoundError(f"chưa có {self.path}; chạy: .venv\\Scripts\\python scripts\\review_item_grants.py --seed")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        data.setdefault("meta", {}).setdefault("rules", RULES)
        data.setdefault("augments", {})
        return data

    def state(self) -> dict:
        data = self.load()
        rules = data["meta"]["rules"]
        order = sorted(self.apis, key=lambda a: (self.features[a].get("tier", 0),
                                                 vi_names.augment(a, self.features[a].get("name", ""))))
        rows = []
        for api in order:
            f = self.features[api]
            rev = data["augments"].get(api) or {"grants": [], "group": "", "note": "", "status": "todo", "comment": ""}
            rows.append({"api": api, "name": vi_names.augment(api, f.get("name", "")), "tier": f.get("tier", 0),
                         "tier_name": TIERS.get(f.get("tier", 0), "?"), "offer_rounds": f.get("offer_rounds", []),
                         "item_grants": f.get("item_grants", []), "desc_en": self.descs.get(api, {}).get("en", ""),
                         "desc_vi": self.descs.get(api, {}).get("vi", ""), "grants": rev.get("grants", []),
                         "group": rev.get("group", ""), "note": rev.get("note", ""), "status": rev.get("status", "todo"),
                         "comment": rev.get("comment", ""), "v_old": round(v_old(AugmentFeature(**f)), 4)})
        try:
            shown = self.path.relative_to(ROOT).as_posix()
        except ValueError:
            shown = str(self.path)
        return {"rows": rows, "rules": rules, "path": shown, "kinds": list(KINDS), "hows": list(HOWS),
                "groups": list(GROUPS)}

    def summary(self) -> dict:
        data = self.load()
        done = sum(1 for a in self.apis if (data["augments"].get(a) or {}).get("status") in ("ok", "edit"))
        return {"done": done, "total": len(self.apis), "unit": "lõi đã duyệt"}

    def save(self, payload) -> dict:
        """payload = {"augments": {api: {"grants", "group", "note", "status", "comment"}}}."""
        edits = (payload or {}).get("augments") if isinstance(payload, dict) else None
        if not isinstance(edits, dict):
            return {"ok": False, "errors": ["thiếu khoá augments"]}
        errors: list[str] = []
        for api, row in edits.items():
            errors += validate_row(api, row, self.apis)
        if errors:
            return {"ok": False, "errors": errors[:20]}
        data = self.load()
        for api, row in edits.items():
            data["augments"][api] = {
                "grants": [{"kind": g["kind"], "qty": g["qty"], "delay": g["delay"], "how": g["how"]}
                           for g in row["grants"]],
                "group": row.get("group", ""), "note": str(row.get("note") or "").strip(), "status": row["status"],
                "comment": str(row.get("comment") or "").strip()}
        atomic_write_json(self.path, data, indent=1)
        done = sum(1 for a in self.apis if data["augments"].get(a, {}).get("status") in ("ok", "edit"))
        message = f"đã lưu; {done}/{len(self.apis)} lõi đã duyệt"
        print(message, flush=True)
        return {"ok": True, "message": message}


def make_feature(path: Path = GRANTS) -> ItemGrantsFeature:
    from review_reason_kinds import descriptions  # noqa: PLC0415

    return ItemGrantsFeature(load_features(), path, descriptions())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8776)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--seed", action="store_true", help="tao data/augment_item_grants.json tu ban nhap roi thoat")
    ap.add_argument("--force", action="store_true", help="--seed: ghi de file da co")
    args = ap.parse_args(argv)
    if args.seed:
        seed(force=args.force)
        return 0
    feature = make_feature()
    return serve_feature(feature, args.port, f"Mở {{url}} để duyệt {len(feature.apis)} lõi. Ctrl+C để dừng.",
                         no_browser=args.no_browser)


if __name__ == "__main__":
    raise SystemExit(main())
