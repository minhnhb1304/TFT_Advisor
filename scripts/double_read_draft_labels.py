"""Doc HAI LAN doc lap tung truong cua nhan nhap - nguoi choi chi can xem cho hai lan doc lech.

    .venv\\Scripts\\python scripts\\double_read_draft_labels.py data\\eval\\playtest\\minh_07.json
    .venv\\Scripts\\python scripts\\double_read_draft_labels.py data\\eval\\playtest\\minh_08.json --report local_docs\\label-review-minh_07_08.md

Moi truong co hai lan doc doc lap (khac bo doc hoac khac tin hieu):

  the (offer + o reroll)  OCR cua ban nhap                |  Gemini doc lai dung khung do
  hud                     HudReader (ban nhap, moi truong lay gia tri moi nhat trong 15 s truoc man)
                                                          |  Gemini doc khung HUD sat man nhat
  toc/he (trang 1)        OCR theo dong (prefill)         |  Gemini doc lai dung khung trang 1
  picked (loi da chon)    dai icon, mau cat tu the        |  dai icon, chi icon CDragon

Lan doc 1 la gia tri chinh, ghi vao file nhan (status van "draft", traits_checked false).
Cho lech duoc ghi vao `notes` cua man (trang review hien o o Ghi chu) va vao file bao cao.
KHONG bao gio dat verified; ban may khong phai dap an.
"""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import sys
import tempfile
import time

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv2  # noqa: E402

from src.capture.regions import ScreenRegions  # noqa: E402
from src.capture.video_source import VideoFrameSource  # noqa: E402
from src.eval.playtest_labels import HUD_KEYS, from_dict, save  # noqa: E402
from src.knowledge.augment_features import FeatureTable  # noqa: E402
from src.knowledge.name_index import NameIndex  # noqa: E402
from src.live.card_reader import OcrCardReader  # noqa: E402
from src.utils.env import load_env  # noqa: E402
from src.vision.augment_reader import AugmentReader  # noqa: E402
from src.vision.held_augments import HeldAugmentTracker, IconBank  # noqa: E402
from src.vision.hud_reader import DEFAULT_REGIONS, HudReader  # noqa: E402

import eval_held_augments  # noqa: E402
import prefill_trait_labels  # noqa: E402

VIDEO_DIR = Path("D:/workspace/tft_record")
HUD_LOOKBACK_S = 15
HUD_MODELS = ("gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")
HUD_PROMPT = (
    "Hai anh cat tu giao dien Dau Truong Chan Ly (TFT) tieng Viet. Anh 1: thanh duoi cung "
    "(chu 'Cap N' kem 'xp_hien_tai/xp_can', so vang cuoi o giua, va neu co thi bieu tuong chuoi "
    "thang (lua) hoac chuoi thua (xanh/bang) kem mot so). Anh 2: bang 8 nguoi choi ben phai; "
    "dong cua NGUOI CHOI la dong co vong vang quanh avatar, to hon va hien so mau lon. "
    "Tra ve JSON: gold (so vang), level (cap), xp (xp hien tai), xp_needed (xp can), "
    "hp (mau cua dong co vong vang), streak_kind ('win' | 'loss' | 'none'), streak_count. "
    "Truong nao khong thay ro thi de null. Khong doan."
)
HUD_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "gold": {"type": "INTEGER", "nullable": True},
        "level": {"type": "INTEGER", "nullable": True},
        "xp": {"type": "INTEGER", "nullable": True},
        "xp_needed": {"type": "INTEGER", "nullable": True},
        "hp": {"type": "INTEGER", "nullable": True},
        "streak_kind": {"type": "STRING", "enum": ["win", "loss", "none"], "nullable": True},
        "streak_count": {"type": "INTEGER", "nullable": True},
    },
    "required": ["gold", "level", "xp", "xp_needed", "hp", "streak_kind", "streak_count"],
}


def _retry(fn, tries: int = 3):
    for i in range(tries):
        try:
            return fn()
        except Exception as exc:                                   # noqa: BLE001 - quota/timeout: thu lai
            if i + 1 == tries:
                raise
            time.sleep(4 * (i + 1))
    return None


def gemini_screen(reader: AugmentReader, image):
    """AugmentReading cua mot khung. Xoa cache aHash de the giong nhau van tinh toc/he moi."""
    for _ in range(3):
        reader._last_hash = None
        reader._last_reading = None
        reading = reader.read(image)
        if str(reading.source).startswith("gemini"):
            return reading
        time.sleep(4)
    return None


def gemini_hud(image) -> dict | None:
    load_env()
    import os  # noqa: PLC0415

    from google import genai  # noqa: PLC0415
    from google.genai import types  # noqa: PLC0415

    h, w = image.shape[:2]
    bar = image[int(.795 * h):int(.875 * h), int(.17 * w):int(.66 * w)]
    side = image[int(.15 * h):int(.75 * h), int(.86 * w):w]
    parts = [HUD_PROMPT] + [
        types.Part.from_bytes(data=cv2.imencode(".png", c)[1].tobytes(), mime_type="image/png")
        for c in (bar, side)
    ]
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
    for model in HUD_MODELS:
        try:
            resp = _retry(lambda m=model: client.models.generate_content(
                model=m, contents=parts,
                config={"response_mime_type": "application/json", "response_schema": HUD_SCHEMA}))
            raw = json.loads(resp.text)
        except Exception:                                          # noqa: BLE001 - model ke tiep
            continue
        kind, count = raw.get("streak_kind"), raw.get("streak_count")
        streak = 0 if kind == "none" else (None if kind is None or count is None
                                           else (count if kind == "win" else -count))
        return {"gold": raw.get("gold"), "level": raw.get("level"), "xp": raw.get("xp"),
                "xp_needed": raw.get("xp_needed"), "hp": raw.get("hp"), "streak": streak, "_model": model}
    return None


def hud_frame(src: VideoFrameSource, hud: HudReader, open_s: float):
    """(khung, t, doc) = khung SAT man nhat ma HUD doc du vang/cap/xp/mau."""
    frames = list(src.frames(start=max(0.0, open_s - HUD_LOOKBACK_S), end=open_s, fps=1.0))
    best = None
    for frame in reversed(frames):
        got = {r.field: r.value for r in hud.read(frame.image).fields if r.value is not None}
        score = sum(k in got for k in ("gold", "level", "xp", "hp"))
        if best is None or score > best[0]:
            best = (score, frame, got)
        if score == 4:
            break
    return (best[1], best[1].t, best[2]) if best else (None, None, {})


def card_status(a: list[str], b: list[str]) -> str:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return "lệch"
    if sa == sb:
        return "khớp"
    return "khớp (mơ hồ thường/+)" if sa & sb else "lệch"


def diff_traits(a: dict, b: dict) -> list[str]:
    out = []
    for api in sorted(set(a) | set(b)):
        if a.get(api) != b.get(api):
            out.append(f"{api}: {a.get(api, '—')} vs {b.get(api, '—')}")
    return out


def read_picks(path: Path, video: Path, features, use_cards: bool) -> list[str | None]:
    """Chay eval_held_augments.run tren ban sao co `picked` gia (run bo qua man khong co picked)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    for s in data["screens"]:
        s["picked"] = next((c for slot in s["offers"][-1]["cards"] for c in slot), None)   # chi de qua kiem, run() bo qua man khong co picked
    tmp = Path(tempfile.mkdtemp()) / path.name
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tracker = HeldAugmentTracker(
        IconBank(ROOT / "data/augment_icons"),
        {a: f.offer_rounds for a, f in features.features.items()},
        {a: f.tier for a, f in features.features.items()},
    )
    rows = eval_held_augments.run(tmp, video, tracker, 2.0, use_cards)
    return [r["read"] for r in rows]


def process(path: Path, rows: list[dict]) -> dict:
    regions = ScreenRegions.load(DEFAULT_REGIONS)
    index = NameIndex.load("data/name_index.json")
    ocr_reader = OcrCardReader(regions, index)
    hud = HudReader.load(regions)
    gem = AugmentReader.load(regions)
    features = FeatureTable.load(ROOT / "data/augment_features.json")

    # 1. toc/he ban chinh (OCR theo dong) - ghi vao file nhu cac ban nhap truoc
    prefill_trait_labels.prefill(path, ocr_reader, regions)

    labels = from_dict(json.loads(path.read_text(encoding="utf-8")))
    video = VIDEO_DIR / labels.video
    src = VideoFrameSource(video)
    vid = path.stem

    picks_main = read_picks(path, video, features, True)
    picks_alt = read_picks(path, video, features, False)

    stats = {"agree": 0, "disagree": 0, "unread": 0}

    def add(screen, field, r1, r2, t, ok=None):
        same = (r1 == r2) if ok is None else ok
        if r2 is None:
            stats["unread"] += 1
        elif same:
            stats["agree"] += 1
        else:
            stats["disagree"] += 1
        if not same:
            rows.append({"video": vid, "stage": screen.stage, "field": field,
                         "r1": r1, "r2": r2, "t": t})
            return f"{field}: {r1} vs {r2}"
        return None

    for si, screen in enumerate(labels.screens):
        flags: list[str] = []
        prev_gem = None
        # 2. the + o reroll: Gemini doc lai tung offer
        for k, offer in enumerate(screen.offers):
            # Doc dung KHUNG ma ban nhap da OCR (anh snapshot): grab lai theo at_s co the lech vai khung
            # sang luc the dang lat sau reroll.
            snap = ROOT / offer.snapshot if offer.snapshot else None
            image = cv2.imread(str(snap)) if snap is not None and snap.is_file() else None
            if image is None:
                frame = src.grab(offer.at_s)
                image = frame.image if frame is not None else None
            reading = gemini_screen(gem, image) if image is not None else None
            g_cards = [list(c.api_names) for c in reading.cards] if reading else [[], [], []]
            for slot in range(3):
                st = card_status(offer.cards[slot], g_cards[slot])
                if reading is None:
                    stats["unread"] += 1
                elif st.startswith("khớp"):
                    stats["agree"] += 1
                else:
                    stats["disagree"] += 1
                    rows.append({"video": vid, "stage": screen.stage, "field": f"thẻ offer {k + 1} ô {slot + 1}",
                                 "r1": "+".join(offer.cards[slot]) or "?", "r2": "+".join(g_cards[slot]) or "?",
                                 "t": offer.at_s})
                    flags.append(f"offer{k + 1} ô{slot + 1}: {'+'.join(offer.cards[slot]) or '?'} vs "
                                 f"{'+'.join(g_cards[slot]) or '?'}")
            if k > 0 and reading and prev_gem is not None:
                changed = [i for i in range(3) if set(g_cards[i]) != set(prev_gem[i]) and g_cards[i] and prev_gem[i]]
                g_slot = changed[0] if len(changed) == 1 else None
                msg = add(screen, f"o reroll offer {k + 1}", offer.rerolled_slot,
                          g_slot, offer.at_s, ok=(g_slot == offer.rerolled_slot))
                if msg:
                    flags.append(msg)
            if reading:
                prev_gem = g_cards

        # 3. HUD
        frame, t, ocr_at_t = hud_frame(src, hud, screen.open_s)
        g_hud = gemini_hud(frame.image) if frame is not None else None
        for key in HUD_KEYS:
            r1, r2 = screen.hud.get(key), (g_hud or {}).get(key)
            msg = add(screen, f"hud.{key}", r1, r2, t)
            if msg:
                alt = ocr_at_t.get(key)
                flags.append(f"{msg} (OCR cùng khung {t:.0f}s: {alt})")
                rows[-1]["ocr_at_t"] = alt

        # 4. toc/he trang 1
        if screen.traits is not None and screen.offers:
            tframe, tt = prefill_trait_labels._page1_frame(src, ocr_reader, screen.offers[0].at_s)
            reading = gemini_screen(gem, tframe.image) if tframe is not None else None
            if reading is None:
                stats["unread"] += 1
            else:
                bad = diff_traits(screen.traits, dict(reading.traits))
                if bad:
                    stats["disagree"] += 1
                    rows.append({"video": vid, "stage": screen.stage, "field": "toc/he trang 1",
                                 "r1": "; ".join(f"{a}={b}" for a, b in screen.traits.items()),
                                 "r2": "; ".join(f"{a}={b}" for a, b in dict(reading.traits).items()),
                                 "t": tt, "diff": bad})
                    flags.append("toc/he: " + " | ".join(bad))
                else:
                    stats["agree"] += 1

        # 5. loi da chon
        screen.picked = picks_main[si]
        msg = add(screen, "picked", picks_main[si], picks_alt[si], screen.close_s)
        if msg:
            flags.append(msg)

        base = screen.notes.split("; đọc 2 lần")[0].split("đọc 2 lần 2026")[0].rstrip("; ")   # chay lai khong chong ghi chu
        screen.notes = (base + "; " if base else "") + (
            f"đọc 2 lần {date.today().isoformat()}: " + (" · ".join(flags) if flags else "hai lần khớp hết"))
        print(f"{vid} {screen.stage}: {len(flags)} chỗ lệch", flush=True)

    save(labels, path)
    return {"video": vid, **stats}


def write_report(rows: list[dict], summaries: list[dict], out: Path) -> None:
    names = ", ".join(s["video"] for s in summaries)
    lines = [f"# Duyệt nhãn {names} (đọc 2 lần, {date.today().isoformat()})", "",
             "Mỗi trường đọc hai lần độc lập (OCR/dải icon vs Gemini; picked: icon cắt từ thẻ vs icon CDragon). "
             "Bảng chỉ liệt kê chỗ **lệch**; chỗ khớp coi như đọc đúng nhưng vẫn phải đối chiếu ảnh. "
             "Bản máy điền sẵn KHÔNG phải đáp án (verified vẫn false).", ""]
    for s in summaries:
        lines.append(f"- `{s['video']}`: khớp {s['agree']}, lệch {s['disagree']}, không đọc được {s['unread']}")
    lines += ["", "| video | màn | trường | đọc 1 | đọc 2 | mốc (s) |", "|---|---|---|---|---|---|"]
    for r in rows:
        extra = f" (OCR cùng khung: {r['ocr_at_t']})" if r.get("ocr_at_t") is not None else ""
        t = f"{r['t']:.1f}" if isinstance(r["t"], (int, float)) else "?"
        r1 = "không đọc được" if r["r1"] is None else r["r1"]
        r2 = "không đọc được" if r["r2"] is None else r["r2"]
        lines.append(f"| {r['video']} | {r['stage']} | {r['field']} | {r1} | {r2}{extra} | {t} |")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("labels", nargs="+")
    ap.add_argument("--report", default=str(ROOT / "local_docs" / "label-review-minh_07_08.md"))
    args = ap.parse_args(argv)
    rows: list[dict] = []
    summaries = []
    for p in args.labels:
        summaries.append(process(Path(p).resolve(), rows))
    write_report(rows, summaries, Path(args.report))
    print(json.dumps(summaries, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
