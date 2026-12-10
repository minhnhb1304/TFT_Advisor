"""Bu icon loi cho giao dien replay web vao data/augment_icons_web/<apiName>.png.

    python scripts/fetch_web_icons.py            # chi bu loi con thieu
    python scripts/fetch_web_icons.py --force    # lam lai het

CHI de hien thi. Bo nhan dien loi da cam (src/vision/held_augments.py) van chi doc
data/augment_icons, nen script nay khong doi so nao. Thu tu nguon, loi nao co truoc thi lay:

1. CDragon (truong `icon` trong data/cdragon_cache/en_us.json, bo icon giu cho `missing-t*`).
2. Data Dragon (`tft-augments.json` cac ban gan nhat). Ddragon cung co anh giu cho: anh trung
   nhau o >= 2 loi khac ten goc, hoac trung md5 giu cho da biet, thi bo.
3. MetaTFT CDN (`cdn.metatft.com/file/metatft/augments/<api viet thuong>.png`).
4. Cat tu khung hinh nhan (data/eval/playtest/*.json, `offers[].snapshot` + o the), dung
   `card_icon` nhu pipeline. >= 2 anh thi lay anh giong cac anh con lai nhat; giong nhau qua it
   (nhan OCR nhap co the sai ten) thi bo.

Nguon tung loi ghi o data/augment_icons_web/sources.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.request

import cv2
import numpy as np

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.fetch_augment_icons import icon_fields, is_placeholder  # noqa: E402
from src.knowledge.cdragon_client import CDragonClient  # noqa: E402
from src.vision.held_augments import _prep, card_icon  # noqa: E402

USER_AGENT = "TFT_Agent/augment-icons"
DDRAGON = "https://ddragon.leagueoflegends.com"
METATFT = "https://cdn.metatft.com/file/metatft/augments"
PNG_MAGIC = bytes([0x89]) + b"PNG"
DDRAGON_VERSIONS = 40      # so ban ddragon gan nhat can do
MIN_CROP_AGREE = 0.6
# md5 anh giu cho cua ddragon (chu "T" / khung trong, bac 1-3), do ngay 2026-12-10
PLACEHOLDER_MD5 = {
    "c9ecf7a37e04b13b6ebaa06a4aec5048",
    "818d53440aa31305dc0c6f74f50686e3",
    "ced069308e41358fcb65a2e70fd8f05a",
}       # tuong quan trung binh toi thieu giua cac anh cat cung loi


def _get(url: str) -> bytes:
    # CDragon tra 403 cho User-Agent mac dinh cua urllib.
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def _base(api: str) -> str:
    """Ten goc bo bac: DA_ChampDeliveryPlusPlus -> DA_ChampDelivery (cac bac dung chung anh)."""
    return re.sub(r"(Plus)+$|(I{1,3})$|Minus$", "", api)


def from_cdragon(wanted: set[str], locale: Path) -> dict[str, bytes]:
    out = {}
    for api, icon in icon_fields(locale, wanted).items():
        if is_placeholder(icon):
            continue
        try:
            out[api] = _get(CDragonClient.icon_url(icon))
        except OSError as exc:
            print(f"  cdragon {api}: {exc}")
    return out


def from_ddragon(wanted: set[str]) -> dict[str, bytes]:
    versions = json.loads(_get(f"{DDRAGON}/api/versions.json"))[:DDRAGON_VERSIONS]
    found: dict[str, tuple[str, str]] = {}
    for v in versions:
        if wanted <= set(found):
            break
        try:
            data = json.loads(_get(f"{DDRAGON}/cdn/{v}/data/en_US/tft-augments.json"))["data"]
        except (OSError, ValueError, KeyError):
            continue
        for api in wanted - set(found):
            if api in data:
                found[api] = (v, data[api]["image"]["full"])
    images = {}
    for api, (v, name) in found.items():
        try:
            images[api] = _get(f"{DDRAGON}/cdn/{v}/img/tft-augment/{name}")
        except OSError as exc:
            print(f"  ddragon {api}: {exc}")
    # anh giu cho: cung mot anh o nhieu loi khac ten goc
    bases: dict[str, set[str]] = {}
    for api, png in images.items():
        bases.setdefault(hashlib.md5(png).hexdigest(), set()).add(_base(api))
    return {a: p for a, p in images.items()
            if hashlib.md5(p).hexdigest() not in PLACEHOLDER_MD5 and len(bases[hashlib.md5(p).hexdigest()]) < 2}


# MetaTFT de texture tho (hong / xanh): to lai theo bac nhu trong game (toi -> sang)
TIER_RAMP = {
    1: ((52, 60, 72), (236, 242, 248)),     # bac
    2: ((92, 60, 12), (255, 222, 128)),     # vang
    3: ((96, 52, 120), (250, 228, 255)),    # cau vong (sang, pha tim / xanh theo chieu ngang)
}


def tint(png: bytes, tier: int) -> bytes:
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None:
        return png
    bgr = img[:, :, :3].astype(np.float32)
    v = (bgr[:, :, 2] / 255.0)[..., None]                           # do sang = kenh do (hinh hong; quang xanh bi bo)
    lo, hi = (np.array(c[::-1], np.float32) for c in TIER_RAMP.get(tier, TIER_RAMP[2]))
    out = lo + (hi - lo) * v
    if tier == 3:                                                  # anh cau vong: tron xanh ngoc -> hong
        x = np.linspace(0, 1, img.shape[1], dtype=np.float32)[None, :, None]
        hue = (1 - x) * np.array((230, 220, 140), np.float32) + x * np.array((220, 160, 250), np.float32)
        out = out * 0.55 + hue * v * 0.45
    out = np.clip(out * (v > 0.04), 0, 255).astype(np.uint8)       # nen den giu den
    if img.shape[2] == 4:
        out = np.dstack([out, img[:, :, 3]])
    ok, enc = cv2.imencode(".png", out)
    return enc.tobytes() if ok else png


def from_metatft(wanted: set[str], tiers: dict[str, int]) -> dict[str, bytes]:
    """CDN cua MetaTFT: <ten api viet thuong>.png (vd da_18_elderwoodtraitaugment.png)."""
    out = {}
    for api in sorted(wanted):
        try:
            png = _get(f"{METATFT}/{api.lower()}.png")
        except OSError:
            continue
        if png.startswith(PNG_MAGIC) and hashlib.md5(png).hexdigest() not in PLACEHOLDER_MD5:
            out[api] = tint(png, tiers.get(api, 2))
    return out


def from_snapshots(wanted: set[str], label_dir: Path) -> dict[str, bytes]:
    crops: dict[str, list[np.ndarray]] = {}
    for path in sorted(label_dir.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        for screen in doc.get("screens") or []:
            for offer in screen.get("offers") or []:
                snap = offer.get("snapshot")
                if not snap or not (ROOT / snap).is_file():
                    continue
                cards = offer.get("cards") or []
                # the nhieu ung vien chi nhan khi chung chi khac hau to tuong (_Nidalee/_Sivir:
                # cung bac, cung hinh); khac bac (Flora / Flora+) thi mau icon khac, bo
                hits = [(i, a) for i, c in enumerate(cards)
                        if c and len({re.sub(r"_[A-Z][a-z]+$", "", x) for x in c}) == 1
                        for a in c if a in wanted]
                if not hits:
                    continue
                frame = cv2.imread(str(ROOT / snap))
                if frame is None:
                    continue
                for slot, api in hits:
                    icon = card_icon(frame, slot)
                    if icon.size:
                        crops.setdefault(api, []).append(icon)
    out = {}
    for api, imgs in crops.items():
        if len(imgs) == 1:
            best = imgs[0]
        else:
            preps = [_prep(i) for i in imgs]
            agree = [np.mean([float((p * q).sum()) for j, q in enumerate(preps) if j != k])
                     for k, p in enumerate(preps)]
            k = int(np.argmax(agree))
            if agree[k] < MIN_CROP_AGREE:
                print(f"  cat {api}: {len(imgs)} anh khong khop nhau ({agree[k]:.2f}), bo")
                continue
            best = imgs[k]
        ok, png = cv2.imencode(".png", best)
        if ok:
            out[api] = png.tobytes()
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--features", default=str(ROOT / "data/augment_features.json"))
    ap.add_argument("--locale", default=str(ROOT / "data/cdragon_cache/en_us.json"))
    ap.add_argument("--labels", default=str(ROOT / "data/eval/playtest"))
    ap.add_argument("--base", default=str(ROOT / "data/augment_icons"))
    ap.add_argument("--out", default=str(ROOT / "data/augment_icons_web"))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    rows = json.loads(Path(args.features).read_text(encoding="utf-8"))["augments"]
    rows = list(rows.values() if isinstance(rows, dict) else rows)
    names = {r["api_name"] for r in rows}
    tiers = {r["api_name"]: int(r.get("tier") or 2) for r in rows}
    base, out = Path(args.base), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    src_file = out / "sources.json"
    sources = {} if args.force or not src_file.is_file() else json.loads(src_file.read_text(encoding="utf-8"))
    done = {p.stem for p in base.glob("*.png")} | (set() if args.force else {p.stem for p in out.glob("*.png")})
    wanted = names - done

    for label, fetch in (("cdragon", lambda w: from_cdragon(w, Path(args.locale))),
                         ("ddragon", from_ddragon),
                         ("metatft", lambda w: from_metatft(w, tiers)),
                         ("cat-tu-video", lambda w: from_snapshots(w, Path(args.labels)))):
        if not wanted:
            break
        got = fetch(wanted)
        for api, png in got.items():
            (out / f"{api}.png").write_bytes(png)
            sources[api] = label
        wanted -= set(got)
        print(f"{label}: {len(got)}")

    src_file.write_text(json.dumps(dict(sorted(sources.items())), ensure_ascii=False, indent=1) + "\n",
                        encoding="utf-8")
    print(f"còn thiếu {len(wanted)}: {', '.join(sorted(wanted)) or '-'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
