"""Dung data/patches/<patch>/ tu ban luu Wayback Machine cua API bang tier.

    python scripts/build_patch_from_wayback.py --patch 18.3 \
        --academy research/261217-tft-patch-sources/wayback/tftacademy_augments_20260926155327.json \
        --metatft research/261217-tft-patch-sources/wayback/metatft_augments_tiers_20260926171746.json \
        --released-at 2026-09-23 --overwrite

VI SAO
    Video quay o patch 18.3 (minh_04..minh_10) tung phai cham bang du lieu 18.2 vi khong
    crawl kip bang tier 18.3. web.archive.org con luu nguyen payload API cua TFT Academy
    (`/api/tierlist/augments?set=18`) va MetaTFT (`/tft-stat-api/augments_tiers`) ngay 26/09.
    Bang tier lay tu ban luu (parse bang chinh ham cua crawler song). Doi hinh meta, so lieu
    va item stats KHONG co ban luu dung endpoint -> chep nguyen tu `--base-patch`, meta giu
    patch goc nen data_freshness van bao "cu" (trung thuc).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.knowledge import metatft, tftacademy  # noqa: E402

WAYBACK = "https://web.archive.org/web/{ts}/{url}"
ACADEMY_API = "https://tftacademy.com/api/tierlist/augments?set=18"
METATFT_API = "https://api-hc.metatft.com/tft-stat-api/augments_tiers"
# File chep nguyen tu patch goc (khong co ban luu): ten file trong data/patches/<patch>/.
COPIED = ("augment_stats.csv", "meta_comps.metatft.json", "meta_comps.tftacademy.json", "tactics_tools_stats.json")


def snapshot_ts(path: Path) -> str:
    """Moc thoi gian Wayback nam cuoi ten file (..._20260926155327.json)."""
    return path.stem.rsplit("_", 1)[-1]


def tier_file(module, payload: dict, patch: str, rated_by: str, api: str, ts: str) -> dict:
    parse = module.parse_tierlist_augments
    tiers = parse(payload, stage="All") if module is tftacademy else parse(payload)
    url = WAYBACK.format(ts=ts, url=api)
    out = module.build_tierlist_payload(tiers, {"rated_by": rated_by, "patch": patch, "stage": "All", "source_url": url})
    out["meta"]["wayback_snapshot"] = ts
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--patch", required=True)
    ap.add_argument("--academy", required=True, type=Path)
    ap.add_argument("--metatft", required=True, type=Path)
    ap.add_argument("--base-patch", default="18.2")
    ap.add_argument("--released-at", required=True, help="ngay patch ra (YYYY-MM-DD)")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args(argv)

    out = ROOT / "data/patches" / args.patch
    base = ROOT / "data/patches" / args.base_patch
    if out.exists() and not args.overwrite:
        print(f"{out} da ton tai. Them --overwrite.", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)

    academy = json.loads(args.academy.read_text(encoding="utf-8"))
    meta = json.loads(args.metatft.read_text(encoding="utf-8"))
    files = {
        "augment_tiers.json": tier_file(tftacademy, academy, args.patch, "TFT Academy (Dishsoap & Frodan)",
                                        ACADEMY_API, snapshot_ts(args.academy)),
        "augment_tiers.metatft.json": tier_file(metatft, meta, args.patch, "MetaTFT (META Spencer)",
                                                METATFT_API, snapshot_ts(args.metatft)),
        "patch_state.json": {"current_patch": args.patch, "released_at": f"{args.released_at}T07:00:00+00:00",
                             "released_at_source": "patch notes Riot",
                             "note": f"dung tu ban luu Wayback; doi hinh/so lieu chep tu {args.base_patch}"},
    }
    for name, payload in files.items():
        (out / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in COPIED:
        shutil.copyfile(base / name, out / name)
    tiers = {k: sum(len(v) for v in files[k]["tiers"].values()) for k in ("augment_tiers.json", "augment_tiers.metatft.json")}
    print(f"Da ghi {out}: {tiers}; chep tu {args.base_patch}: {', '.join(COPIED)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
