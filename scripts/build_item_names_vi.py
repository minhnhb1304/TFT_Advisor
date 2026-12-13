"""Sinh data/item_names_vi.json - ten tieng Viet cua trang bi (khong gom loi).

Cau ly do tren overlay phai dung ten client tieng Viet ("Kiem B.F.", "Nuoc Mat
Nu Than"), khong phai ma CDragon (`TearOfTheGoddess`). data/cdragon_cache/ khong
duoc commit, nen bang ten trang bi duoc sinh ra va commit giong name_index.json.

    python scripts/fetch_locale.py          # mot lan, keo locale ve cache
    python scripts/build_item_names_vi.py   # sinh bang
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.settings import Settings  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "item_names_vi.json"


def build(cache_dir: Path) -> dict:
    # Doc thang file cache, khong qua CDragonClient.load_locale: patch 18.6 la patch cuoi cua
    # de tai nen locale dong bang co chu y, va rao "cu hon 30 ngay" chi danh cho du lieu song.
    locale = json.loads((cache_dir / "vi_vn.json").read_text(encoding="utf-8"))
    names = {
        str(i["apiName"]): str(i["name"]).strip()
        for i in locale.get("items", [])
        if str(i.get("apiName", "")).startswith("DA_") and not i.get("isAugment") and i.get("name")
    }
    return {
        "meta": {"source": "cdragon:vi_vn", "count": len(names),
                 "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "items": dict(sorted(names.items())),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache-dir", default=None)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    cache = Path(args.cache_dir) if args.cache_dir else Settings.load().path("cdragon_cache")
    data = build(cache)
    Path(args.out).write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{args.out}: {data['meta']['count']} items")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
