"""Sinh data/trait_breakpoints.json - moc kich dau tien (minUnits) cua tung toc/he Set 18.

BoardFit cong diem loi toc/he khi toc DANG KICH (>= moc dau, nguoi choi 2026-12-16): Hoa Linh 3, Ravager 2, toc duy nhat 1
Nguon: setData cua locale CDragon day du (python scripts/fetch_locale.py truoc). Toc khong khai minUnits
(vd Eclipse) khong co trong bang -> BoardFit dung `active_trait_min_units`.

    python scripts/build_trait_breakpoints.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.knowledge.cdragon_client import select_set_data  # noqa: E402

LOCALE = ROOT / "data" / "cdragon_cache" / "en_us.json"
OUT = ROOT / "data" / "trait_breakpoints.json"


def first_breakpoints(locale: dict) -> dict[str, int]:
    out: dict[str, int] = {}
    for trait in select_set_data(locale).get("traits") or []:
        mins = [int(e["minUnits"]) for e in trait.get("effects") or [] if e.get("minUnits")]
        if mins:
            out[str(trait["apiName"])] = min(mins)
    return dict(sorted(out.items()))


def main() -> int:
    locale = json.loads(LOCALE.read_text(encoding="utf-8"))
    table = first_breakpoints(locale)
    payload = {"meta": {"purpose": "Moc kich dau tien (minUnits) cua tung toc/he, cho BoardFit.",
                        "source": "cdragon:en_us setData TFTSet18", "n": len(table)},
               "first_breakpoint": table}
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"đã ghi {OUT.relative_to(ROOT).as_posix()}: {len(table)} tộc/hệ")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
