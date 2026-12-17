"""Xuat tai lieu cho Google Form chuyen gia (SPEC 12.3) tu cac man da gan nhan.

    python scripts/export_expert_form.py
    python scripts/export_expert_form.py --videos minh_11 chien_01 --out local_docs/expert-form
    python scripts/export_expert_form.py --form --crop --select minh_11 minh_12 minh_14 chien_01 maris_03

Moi man chon augment -> 1 anh PNG (khung goc cua video, KHONG overlay) + 1 khoi chu
mo ta HUD ma man chon the giau (vang, cap, mau, toc/he, loi da co) + ten & mo ta 3 the.
Lay offer CUOI cua man (cai nguoi choi that su chon), cung quy uoc eval_plan_advice.py.

CHONG ANCHORING: chuyen gia KHONG duoc thay dap an cua he thong. Khoi chu chi dung
du lieu HUD/the/loi da co; TUYET DOI khong co: xep hang, diem, lua chon cua nguoi choi,
huong bai (plan), hang cuoi van. Cot card1..3 trong CSV la apiName, chi de ta cham diem sau.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from review_augment_features import render_desc  # noqa: E402
from src.eval.playtest_labels import ENCOUNTERS, PlaytestLabels, ScreenLabel, load  # noqa: E402
from src.knowledge.cdragon_client import apply_overrides  # noqa: E402
from src.utils.paths import video_dir  # noqa: E402

VIDEOS = ["minh_11", "minh_12", "minh_13", "minh_14", "chien_01",
          *[f"maris_{i:02d}" for i in range(1, 9)]]
UNKNOWN = "chưa rõ"
HUD_FIELDS = (("gold", "vàng"), ("level", "cấp"), ("xp", "XP"), ("xp_needed", "XP cần"), ("hp", "máu"))
# Offer on dinh tu at_s; cong them chut de qua khung chuyen/hieu ung xuat hien the.
DEFAULT_OFFSET_S = 0.5

# Sua HIEN THI cho form (nhan trong data/eval/playtest KHONG bi dong vao): o co nhieu apiName
# cung ten (chi khac bac I/II) -> chon cai dung voi anh. (video, man, o 1..3) -> apiName.
# Quyet dinh nhin anh: mo ta tren the ghi "44 Mau, 4% ..." = bac I (bac II la 88 Mau, 8%).
CARD_OVERRIDES: dict[tuple[str, str, int], str] = {
    ("minh_12", "4-2", 2): "DA_TonsOfStatsI",
    ("chien_01", "4-2", 3): "DA_TonsOfStatsI",
    ("maris_08", "4-2", 2): "DA_TonsOfStatsI",
}

# Cat khung cho video stream (bo chat/giai thuong/logo/bang xep hang giai): (x0, y0, x1, y1)
# tren khung chuan 1920x1080; khung khac kich thuoc thi nhan ti le. Chi dung khi co --crop.
# Giu: tieu de "Chon Mot", 3 the, cot bo bai + tong tộc/he ben trai. Bo: chat (y<190),
# xep hang giai (goc tren phai), logo tai tro + HP doi thu (x>1600).
_STREAM_CROP = (0, 190, 1600, 1080)
CROPS: dict[str, tuple[int, int, int, int]] = {f"maris_{i:02d}": _STREAM_CROP for i in range(1, 9)}
REF_SIZE = (1920, 1080)

# Overlay ben thu ba (chien_01) ve chu tier + chip comp/tuong trong hop nho duoi moi the, ngay tren
# nut reroll: chuyen gia KHONG duoc thay. Che bang inpaint (toa do khung chuan REF_SIZE; ap truoc khi cat).
# Hop lon nhat thay o 2-1/3-2/4-2: y 748..826, rong <= 210 quanh tam cua 3 the (553, 960, 1367).
_TIER_MASK = [(cx - 112, 746, cx + 112, 832) for cx in (553, 960, 1367)]
MASKS: dict[str, list[tuple[int, int, int, int]]] = {"chien_01": _TIER_MASK}

# Video stream (maris): to den chat, bang donate, bang xep hang giai, logo giai (toa do khung chuan).
# Anh form de nguyen man hinh (chuyen gia nhin HUD) nen khong cat, chi che phan khong thuoc game.
_STREAM_COVER = [(0, 0, 660, 200), (680, 10, 930, 88), (1620, 8, 1820, 140), (1610, 652, 1795, 820)]
COVERS: dict[str, list[tuple[int, int, int, int]]] = {f"maris_{i:02d}": _STREAM_COVER for i in range(1, 9)}

# Anh trang thai van dat truoc anh chon loi (phan hoi 2026-12-08: moi man can them boi canh): khung cuoi
# luot dan quan cua vong ngay truoc (2-1 <- 1-4, x-2 <- x-1), camera tren ban cua nguoi choi, ngay truoc
# banner "Giao Tranh". KHONG lay khung sau khi chon: loi vua chon (do, vang, icon loi) lo dap an.
# Chon tay tung man, nhin anh (giay tren video goc). Man khong co moc -> khong co anh trang thai + canh bao.
# Man 2-1 (vong truoc la PvE 1-4, nguoi choi 2026-12-08): uu tien khung nguoi choi AN bang loi de xem ban
# (cach nguoi choi check bai) -> moc nam trong [at_s, close_s); van truoc luc chon nen khong lo dap an.
# chien_01 2-1 khong an bang lan nao (quet buoc 0.1 s) -> giu khung cuoi luot dan quan 1-4.
BOARD_TIMES: dict[tuple[str, str], float] = {
    ("chien_01", "2-1"): 108.5, ("chien_01", "3-2"): 637.0, ("chien_01", "4-2"): 1120.5,
    ("maris_04", "2-1"): 192.3, ("maris_04", "3-2"): 648.75, ("maris_04", "4-2"): 1092.0,
    ("minh_14", "2-1"): 139.25, ("minh_14", "3-2"): 594.0, ("minh_14", "4-2"): 1038.0,
    ("minh_11", "2-1"): 144.0, ("minh_11", "3-2"): 613.0, ("minh_11", "4-2"): 1083.5,
    ("minh_12", "2-1"): 106.0, ("minh_12", "3-2"): 601.0, ("minh_12", "4-2"): 1044.0,
}
BOARD_SUFFIX = "_ban"

# Huong da chot (nguoi choi 2026-12-08): chi hien o man SAU man chot huong (plan.since trong nhan); man chot
# va truoc do = "chua chot huong" (chuyen gia chon mu). Chu viet tay, KHONG chep plan.notes: notes nhac lua
# chon o man dang hoi (vd minh_14 "may sao chep" = dap an 3-2). Chi duoc nhac loi cua man truoc (da hien o
# "Loi da co"). maris: huong do tac gia doan qua video stream, nguoi choi khong tu khai.
# (huong, chu luc, ly do): anh chi ghi huong + chu luc (phan hoi 2026-12-09: chu trong anh ngan gon),
# mo ta form ghi du ca ly do + moc chot.
PLAN_CONTEXT: dict[str, tuple[str, str, str]] = {
    "minh_11": ("Fast 9", "Draven", "lõi 2-1 hợp hướng lên 9"),
    "minh_12": ("Fast 8", "Ezreal + Soraka", "Thần Rừng; có xẻng từ vòng đi chợ, 3-1 lắp ấn Thần Rừng"),
    "minh_14": ("Reroll 1 vàng", "Karma", "nhiều Karma + tướng Mặt Trời"),
    "chien_01": ("Reroll 3 vàng", "Cassiopeia", "Vệ Quân; lõi 2-1 cho ấn Vệ Quân"),
    "maris_04": ("Fast 8", "Sivir", "ghép ấn Tiên Linh"),
}
PLAN_GUESSED = {f"maris_{i:02d}" for i in range(1, 9)}
PLAN_OPEN = "chưa chốt"

SHUFFLE_SEED = 261207
CARD_COUNT = 3
# Cau hoi: tieu de moi cau bat dau bang "Mxx · y-z — " (Google Sheets khong xuat tieu de trang).
# Thu tu tren trang: man co doi b, e, a, d; man khong doi a, e, d. Dong bo voi form-va-loi-moi.md.
# (c) "lay lai loi da bi doi" bo 2026-12-09 (trung y voi (b)); scorer van doc (c) cua CSV cu.
# (a) phan hoi 2026-12-08: "sau khi doi" de hieu nham la chuyen gia duoc doi -> noi ro nguoi choi da doi.
# Scorer nhan (a) qua cum "chon loi nao", (c) qua "da bi doi": (a), (b), (e) KHONG duoc chua "da bi doi".
Q_A_CHANGED = "Người chơi đã đổi lõi. Với 3 lựa chọn cuối cùng (ảnh \"Sau khi đổi\"), anh/chị chọn lõi nào?"
Q_A_SAME = "Anh/chị chọn lõi nào?"
Q_D = "Ghi chú"
Q_D_HINT = "Lý do chọn, thứ tự roll lõi, lõi muốn lấy nếu anh/chị roll khác người chơi, hoặc thông tin còn thiếu để quyết định."
# (b) + (roll) phan hoi 2026-12-08: voi 3 loi ban dau, chuyen gia chon loi nao va muon roll di loi nao
# (co the roll khac nguoi choi). (b) chi o man co doi (man khong doi: (a) da la cau nay); (roll) moi man,
# hop kiem (moi o co nut roll rieng). Scorer: (roll) qua chu "roll", (b) qua "ban dau" (sau "da bi doi").
Q_B = 'Với 3 lõi ban đầu (ảnh "Ban đầu", trước khi người chơi đổi), anh/chị đã muốn chọn lõi nào chưa?'
B_UNDECIDED = "Chưa quyết định"  # (b) phan hoi 2026-12-09 lan 2; scorer nhan qua "chua quyet dinh"
Q_ROLL_CHANGED = 'Với 3 lõi ban đầu (ảnh "Ban đầu"), anh/chị muốn roll đi lõi nào?'
Q_ROLL_SAME = "Anh/chị muốn roll đi lõi nào?"
Q_ROLL_HINT = "Chọn được nhiều ô (mỗi ô có nút roll riêng). Bỏ trống nếu không muốn roll."


_PLACEHOLDER_RE = re.compile(r"@[^@\s]+@")
# Dong ghi cong giai dau cdragon o cuoi mo ta ("Tactician's Crown ... , 2025", "... Championship, 2023"):
# sau >=2 khoang trang, khong chua them 2 khoang trang, ket thuc bang ", 20xx".
_CREDIT_RE = re.compile(r"\s{2,}(?:(?!\s{2}).)*?,\s*20\d\d\s*$")


def clean_desc(desc: str) -> str:
    """Bo placeholder chua thay (@TFT...@) va dong ghi cong giai dau cuoi mo ta."""
    text = _PLACEHOLDER_RE.sub("  ", desc)
    text = _CREDIT_RE.sub("", text.rstrip())
    return re.sub(r"[ 	]{2,}", " ", text).strip()


def load_augment_names(cache: Path) -> dict[str, dict]:
    """apiName -> {'name', 'desc'} tieng Viet tu cdragon vi_vn (desc da thay @Key@)."""
    vi = apply_overrides(json.loads((cache / "vi_vn.json").read_text(encoding="utf-8")), "vi_vn")
    out: dict[str, dict] = {}
    for item in vi.get("items", []):
        if item.get("isAugment"):
            out[str(item.get("apiName"))] = {
                "name": item.get("name") or "",
                "desc": clean_desc(render_desc(item.get("desc", ""), item.get("effects", {}))),
            }
    return out


def aug_name(api: str, names: dict[str, dict]) -> str:
    return (names.get(api) or {}).get("name") or api


def slot_label(slot: list[str], names: dict[str, dict]) -> tuple[str, str]:
    """Mot o co the co nhieu apiName (cap map mo): ghi CA HAI ten, mo ta cua cai dau co du lieu."""
    known = [api for api in slot if api in names]
    if not known:
        return (slot[0] if slot else UNKNOWN), ""
    labels = list(dict.fromkeys(names[a]["name"] for a in known))
    return " / ".join(labels), names[known[0]]["desc"]


def streak_text(v: int | None) -> str:
    if v is None:
        return UNKNOWN
    if v == 0:
        return "không có"
    return f"thắng {v}" if v > 0 else f"thua {-v}"


def final_cards(vid: str, screen: ScreenLabel, overrides: dict | None = None) -> list[list[str]]:
    """3 o cua offer cuoi, sau khi ap CARD_OVERRIDES (apiName phai nam trong o do)."""
    overrides = CARD_OVERRIDES if overrides is None else overrides
    cards = [list(slot) for slot in screen.offers[-1].cards]
    for i, slot in enumerate(cards, 1):
        api = overrides.get((vid, screen.stage, i))
        if api is None:
            continue
        if api not in slot:
            raise ValueError(f"override {vid} {screen.stage} o {i}: {api} không nằm trong {slot}")
        cards[i - 1] = [api]
    return cards


def changed_slots(first: list[list[str]], last: list[list[str]]) -> list[bool]:
    """O i doi khi offer dau va offer cuoi khong chung apiName nao (tinh tu nhan, khong lien quan lua chon)."""
    return [not (set(f) & set(l)) for f, l in zip(first, last)]


def initial_cards(vid: str, screen: ScreenLabel) -> list[list[str]]:
    """3 o cua offer dau; o khong doi lay tu final_cards (giu CARD_OVERRIDES)."""
    first, last = screen.offers[0].cards, final_cards(vid, screen)
    return [list(f) if ch else l for f, l, ch in zip(first, last, changed_slots(first, last))]


def rerolled_away(first: list[list[str]], last: list[list[str]]) -> list[str]:
    """apiName cac the cua offer dau da bi doi di (thu tu o), bo the van con trong offer cuoi, bo trung."""
    kept = {api for slot in last for api in slot}
    out: list[str] = []
    for slot, changed in zip(first, changed_slots(first, last)):
        if changed and slot and slot[0] not in kept and slot[0] not in out:
            out.append(slot[0])
    return out


def plan_line(video: str, plan: dict | None, stage: str) -> str | None:
    """Noi dung dong "Huong" cho man `stage`; None = van chua co chu PLAN_CONTEXT (man da qua moc chot)."""
    since = (plan or {}).get("since")
    if not since or stage_key(stage) <= stage_key(since):
        return PLAN_OPEN
    if video not in PLAN_CONTEXT:
        return None
    route, carry, why = PLAN_CONTEXT[video]
    guess = " (đoán qua video, người chơi không tự khai)" if video in PLAN_GUESSED else ""
    return f"{route}, chủ lực {carry}; {why} (chốt ở {since}){guess}"


def plan_short(video: str, plan: dict | None, stage: str) -> str:
    """Dong "Huong" trong anh: chi huong + chu luc; cung moc chot voi plan_line."""
    line = plan_line(video, plan, stage)
    if line is None:
        return UNKNOWN
    if line == PLAN_OPEN:
        return PLAN_OPEN
    route, carry, _ = PLAN_CONTEXT[video]
    return f"{route} · {carry}"


def build_image_lines(screen: ScreenLabel, held: list[str | None], names: dict[str, dict],
                      encounter: str | None, plan: str) -> list[str]:
    """Chu ve trong anh chon loi: cung noi dung build_text nhung gon (phan hoi 2026-12-09)."""
    hud = screen.hud or {}

    def val(key: str) -> str:
        return "?" if hud.get(key) is None else str(hud[key])

    streak = streak_text(hud.get("streak"))
    held_txt = (UNKNOWN if None in held else ", ".join(aug_name(a, names) for a in held) if held else "chưa có")
    return [
        f"Màn {screen.stage}",
        f"{val('gold')} vàng · Cấp {val('level')} ({val('xp')}/{val('xp_needed')}) · "
        + ("không chuỗi" if streak == "không có" else f"chuỗi {streak}"),
        f"Lõi: {held_txt}",
        f"Map: {ENCOUNTERS.get(encounter, UNKNOWN) if encounter else UNKNOWN}",
        f"Hướng: {plan}",
    ]


def build_text(screen: ScreenLabel, held: list[str | None], names: dict[str, dict],
               encounter: str | None = None, plan: str | None = None) -> str:
    """Khoi chu cho form: phan HUD bi man chon loi che (vang, cap/XP, chuoi, loi da co) + map (Ky Ngo,
    phan hoi 2026-12-08) + dong "Huong" (plan: chu tu plan_line, da loc theo moc chot). Toc/he, mau, 3 the
    va the da bi doi deu thay tren anh nguyen man hinh nen khong ghi lai. Khong cham vao picked/placement."""
    hud = screen.hud or {}

    def val(key: str) -> str:
        return UNKNOWN if hud.get(key) is None else str(hud[key])

    if None in held:
        held_txt = UNKNOWN
    else:
        held_txt = ", ".join(aug_name(a, names) for a in held) if held else "chưa có lõi nào"
    lines = [
        f"Màn {screen.stage}",
        f"Vàng: {val('gold')} | Cấp: {val('level')} (XP {val('xp')}/{val('xp_needed')})"
        f" | Chuỗi: {streak_text(hud.get('streak'))}",
        f"Lõi đã có: {held_txt}",
        f"Map (Kỳ Ngộ): {ENCOUNTERS.get(encounter, UNKNOWN) if encounter else UNKNOWN}",
    ]
    if plan:
        lines.append(f"Hướng: {plan}")
    return "\n".join(lines)


def warnings_for(screen: ScreenLabel, cards: list[list[str]] | None = None) -> list[str]:
    w = []
    if not screen.verified:
        w.append("nhãn nháp (draft)")
    hud = screen.hud or {}
    missing = [label for key, label in HUD_FIELDS if hud.get(key) is None]
    if missing:
        w.append("thiếu HUD: " + ", ".join(missing))
    if hud.get("streak") is None:
        w.append("thiếu chuỗi thắng/thua")
    if not screen.traits:
        w.append("thiếu tộc/hệ")
    elif not screen.traits_checked:
        w.append("tộc/hệ chưa kiểm tay")
    cards = screen.offers[-1].cards if cards is None else cards
    if len(cards) != 3 or any(not slot for slot in cards):
        w.append("thiếu thẻ trong offer cuối")
    elif any(len(slot) > 1 for slot in cards):
        w.append("có ô nhiều apiName (cặp map mờ)")
    return w


def frame_time(screen: ScreenLabel, offset: float) -> float:
    start = screen.offers[-1].at_s
    return min(start + offset, max(start, (start + screen.close_s) / 2))


def crop_image(image, box: tuple[int, int, int, int] | None):
    """Cat theo box tren khung chuan REF_SIZE (nhan ti le neu khung khac kich thuoc)."""
    if box is None:
        return image
    h, w = image.shape[:2]
    sx, sy = w / REF_SIZE[0], h / REF_SIZE[1]
    x0, y0, x1, y1 = box
    return image[round(y0 * sy):round(y1 * sy), round(x0 * sx):round(x1 * sx)]


def mask_image(image, boxes: list[tuple[int, int, int, int]] | None):
    """Xoa cac hop (toa do khung chuan) bang inpaint; tra ve anh moi."""
    if not boxes:
        return image
    import cv2
    import numpy as np

    h, w = image.shape[:2]
    sx, sy = w / REF_SIZE[0], h / REF_SIZE[1]
    mask = np.zeros((h, w), dtype=np.uint8)
    for x0, y0, x1, y1 in boxes:
        mask[round(y0 * sy):round(y1 * sy), round(x0 * sx):round(x1 * sx)] = 255
    return cv2.inpaint(image, mask, 5, cv2.INPAINT_TELEA)


def cards_visible(image) -> bool:
    """Man chon loi dang hien du 3 the? Tieu de "Chon Mot" (chu trang) + vien la xanh o 3 vung the.
    Khung giao tranh/chuyen canh khong dat (ke ca nen stream xanh la: khong co tieu de trang)."""
    import cv2

    h, w = image.shape[:2]
    sx, sy = w / REF_SIZE[0], h / REF_SIZE[1]
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    t = hsv[round(200 * sy):round(245 * sy), round(870 * sx):round(1050 * sx)]
    if ((t[..., 2] >= 215) & (t[..., 1] <= 60)).mean() < 0.08:
        return False
    for x0, x1 in ((370, 740), (790, 1130), (1200, 1550)):
        r = hsv[round(300 * sy):round(700 * sy), round(x0 * sx):round(x1 * sx)]
        green = (r[..., 0] >= 35) & (r[..., 0] <= 85) & (r[..., 1] >= 90) & (r[..., 2] >= 70)
        if green.mean() < 0.1:
            return False
    return True


# Moc them (giay) sau at_s cua offer cuoi de thu khi khung dau roi vao hieu ung chuyen/reroll.
RETRY_OFFSETS = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)


# --- anh ghep cho form: dai the "lan chao dau" tren, "lan chao cuoi" duoi ---
CARD_Y = (260, 815)  # vung the (toa do khung chuan) de vien o da doi
CARD_X = ((375, 735), (785, 1140), (1195, 1550))  # x moi the (khung chuan)
CAPTION_H = 64
CAP_FIRST = "Ban đầu"
CAP_LAST = "Sau khi đổi"
CAP_SAME = "Không đổi lõi"
TAG_CHANGED = "đã đổi"
FONT_CANDIDATES = ("segoeuib.ttf", "segoeui.ttf", "arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf")
FONT_DIRS = ("C:/Windows/Fonts", "/usr/share/fonts/truetype/dejavu", "/Library/Fonts")


def load_font(size: int):
    from PIL import ImageFont

    for d in FONT_DIRS:
        for name in FONT_CANDIDATES:
            if (Path(d) / name).exists():
                return ImageFont.truetype(str(Path(d) / name), size)
    raise RuntimeError("không tìm thấy font có glyph tiếng Việt (Segoe UI/Arial/DejaVu)")


def prev_round(stage: str) -> str:
    """Vong ngay truoc man chon loi: 2-1 -> 1-4 (stage 1 co 4 vong), 3-2 -> 3-1, 3-1 -> 2-7."""
    a, b = stage_key(stage)
    if b > 1:
        return f"{a}-{b - 1}"
    return "1-4" if a == 2 else f"{a - 1}-7"


def board_title(stage: str, hidden: bool = False) -> str:
    """hidden: khung luc nguoi choi an bang loi de xem ban (moc nam trong man chon loi)."""
    return f"Board state: round {stage if hidden else prev_round(stage)}"


def offer_frame_time(screen: ScreenLabel, idx: int, offset: float) -> tuple[float, float]:
    """(thoi diem lay khung, moc cuoi de thu lai) cho offer thu idx: song trong [at_s, offer ke tiep | close_s]."""
    start = screen.offers[idx].at_s
    end = screen.offers[idx + 1].at_s if idx + 1 < len(screen.offers) else screen.close_s
    return min(start + offset, max(start, (start + end) / 2)), end


def cover_image(image, boxes: list[tuple[int, int, int, int]] | None):
    """To den cac hop (toa do khung chuan); tra ve anh moi."""
    if not boxes:
        return image
    out = image.copy()
    h, w = out.shape[:2]
    sx, sy = w / REF_SIZE[0], h / REF_SIZE[1]
    for x0, y0, x1, y1 in boxes:
        out[round(y0 * sy):round(y1 * sy), round(x0 * sx):round(x1 * sx)] = (28, 24, 22)
    return out


def grab_frame(source, t: float, retry_until: float | None, masks=None, covers=None):
    """Khung hien du 3 the (thu lai moc muon hon neu can) -> (khung BGR nguyen man hinh, ok).
    Che overlay ben thu ba / stream, dua ve REF_SIZE; khong cat (chuyen gia can nhin HUD)."""
    import cv2

    times = [t] + [t + d for d in RETRY_OFFSETS[1:] if retry_until is None or t + d < retry_until]
    frame, ok = None, False
    for tt in times:
        frame = source.grab(tt)
        if frame is not None and cards_visible(frame.image):
            ok = True
            break
    if frame is None:
        return None, False
    image = cover_image(mask_image(frame.image, masks), covers)
    if (image.shape[1], image.shape[0]) != REF_SIZE:
        image = cv2.resize(image, REF_SIZE)
    return image, ok


CONTEXT_FONT = 32
CONTEXT_PAD = 14
CONTEXT_COLOR = (130, 205, 255)  # xanh nhat: khac tieu de trang va nhan cam "da doi"
# Dai trong cua man chon loi (khung chuan): duoi nut roll tung the (y ~888), hai ben nut doi giua (x 856-1064).
CONTEXT_BOTTOM = 1072
CONTEXT_LEFT = (12, 840)
CONTEXT_RIGHT = (1080, 1836)


def wrap_lines(draw, lines: list[str], font, width: int) -> list[str]:
    """Ngat dong theo do rong pixel (giu nguyen dong da co)."""
    out = []
    for line in lines:
        cur = ""
        for word in line.split(" "):
            cand = f"{cur} {word}".strip()
            if cur and draw.textlength(cand, font=font) > width:
                out.append(cur)
                cur = "    " + word  # dong noi tiep thut vao
            else:
                cur = cand
        out.append(cur)
    return out


def draw_context(sheet, context: list[str], img_y: int) -> None:
    """Ve context de len khung (bat dau tai img_y): moi hop neo day CONTEXT_BOTTOM, nen den mo 75%."""
    from PIL import Image, ImageDraw

    font = load_font(CONTEXT_FONT)
    line_h = CONTEXT_FONT + 10
    right = [ln for ln in context if ln.startswith("Hướng")]
    left = [ln for ln in context if not ln.startswith("Hướng")]
    layer = Image.new("RGBA", sheet.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for lines, (x0, x1) in ((left, CONTEXT_LEFT), (right, CONTEXT_RIGHT)):
        if not lines:
            continue
        rows = wrap_lines(draw, lines, font, x1 - x0 - 2 * CONTEXT_PAD)
        y1 = img_y + CONTEXT_BOTTOM
        y0 = y1 - len(rows) * line_h - 2 * CONTEXT_PAD
        x1 = x0 + 2 * CONTEXT_PAD + int(max(draw.textlength(r, font=font) for r in rows))  # hop vua chu
        draw.rounded_rectangle((x0, y0, x1, y1), 12, fill=(10, 12, 16, 190))
        for j, row in enumerate(rows):
            draw.text((x0 + CONTEXT_PAD, y0 + CONTEXT_PAD + j * line_h), row, font=font, fill=CONTEXT_COLOR + (255,))
    sheet.paste(Image.alpha_composite(sheet.convert("RGBA"), layer).convert("RGB"))


def compose_sheet(first, last, changed: list[bool], context: list[str] | None = None):
    """Anh ghep BGR: 1 khung ("Khong doi loi") neu khong co o nao doi, nguoc lai 2 khung, o doi chi co nhan
    (khong vien: nguoi choi 2026-12-08).
    first/last: khung BGR nguyen man hinh kich thuoc REF_SIZE. context: cac dong chu (HUD bi che, map, huong)
    ve DE LEN khung dau, dai trong duoi cung (duoi nut roll tung the, hai ben nut doi giua), nen toi mo, chu
    xanh nhat; dong "Huong" o ben phai, con lai ben trai (phan hoi 2026-12-09: gon trong man hinh, khong them
    vien)."""
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw

    w, h = REF_SIZE
    two = any(changed)
    blocks = [(CAP_FIRST, first, False), (CAP_LAST, last, True)] if two else [(CAP_SAME, last, False)]
    sheet = Image.new("RGB", (w, len(blocks) * (CAPTION_H + h)), (22, 24, 28))
    draw = ImageDraw.Draw(sheet)
    cap_font, tag_font = load_font(34), load_font(26)
    for i, (caption, frame, mark) in enumerate(blocks):
        y0 = i * (CAPTION_H + h)
        img_y = y0 + CAPTION_H
        draw.text((16, y0 + CAPTION_H // 2), caption, font=cap_font, fill=(255, 255, 255), anchor="lm")
        sheet.paste(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), (0, img_y))
        if i == 0 and context:
            draw_context(sheet, context, img_y)
        if not mark:
            continue
        for (x0, x1), is_changed in zip(CARD_X, changed):
            if not is_changed:
                continue
            oy = img_y
            cx = (x0 + x1) // 2
            draw.rounded_rectangle((cx - 62, oy + CARD_Y[0] + 6, cx + 62, oy + CARD_Y[0] + 46), 10, fill=(255, 150, 0))
            draw.text((cx, oy + CARD_Y[0] + 26), TAG_CHANGED, font=tag_font, fill=(20, 20, 20), anchor="mm")
    return cv2.cvtColor(np.asarray(sheet), cv2.COLOR_RGB2BGR)


def grab_png(video: Path, t: float, out: Path, box: tuple[int, int, int, int] | None = None,
             masks: list[tuple[int, int, int, int]] | None = None,
             retry_until: float | None = None) -> str | None:
    """Luu khung ra PNG (che overlay, cat khung); tra ve ly do loi/canh bao hoac None.
    Neu khung khong hien du 3 the va con thoi gian truoc retry_until thi thu moc muon hon."""
    import cv2

    from src.capture.video_source import VideoFrameSource

    try:
        source = VideoFrameSource(video)
        times = [t] + [t + d for d in RETRY_OFFSETS[1:] if retry_until is None or t + d < retry_until]
        frame = None
        ok = False
        for tt in times:
            frame = source.grab(tt)
            if frame is None:
                continue
            ok = cards_visible(frame.image)
            if ok:
                break
    except Exception as exc:  # ffmpeg/ffprobe/file loi: bao ro, khong nuot
        return f"không đọc được khung ({exc})"
    if frame is None:
        return f"không đọc được khung tại {t:.2f}s"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), crop_image(mask_image(frame.image, masks), box)):
        return "không ghi được PNG"
    return None if ok else "khung không hiện đủ 3 thẻ (kiểm tra ảnh)"


def collect(labels: PlaytestLabels, vid: str) -> list[tuple[str, ScreenLabel, list[str | None]]]:
    rows, held = [], []
    for s in labels.screens:
        if s.offers:
            rows.append((f"{vid}_{s.stage}", s, list(held)))
        if s.picked:
            held.append(s.picked)
        elif s.offers:
            held.append(None)  # man co offer nhung chua gan lua chon: loi da co sau do la "chua ro"
    return rows


def shuffle_codes(records: list[dict], seed: int = SHUFFLE_SEED,
                  required: list[str] | None = None) -> list[dict]:
    """Xep theo van: tron thu tu cac van (co dinh seed), trong moi van giu dung thu tu thoi gian
    2-1 -> 3-2 -> 4-2 (quyet dinh truoc anh huong quyet dinh sau; man sau khong duoc lo truoc man truoc).
    required: van bat buoc dung truoc, van con lai "optional" (giu thu tu tron trong moi nhom);
    None = moi van bat buoc. Gan ma Mxx lien tiep va "game" = so thu tu van (1..n)."""
    videos = sorted({r["video"] for r in records})
    random.Random(seed).shuffle(videos)
    if required is not None:
        videos.sort(key=lambda v: v not in required)  # sort on dinh: giu thu tu tron trong nhom
    out = []
    for g, vid in enumerate(videos, 1):
        screens = sorted((r for r in records if r["video"] == vid), key=lambda r: stage_key(r["stage"]))
        optional = required is not None and vid not in required
        out += [{**r, "game": g, "optional": optional} for r in screens]
    return [{**r, "code": f"M{n:02d}"} for n, r in enumerate(out, 1)]


def stage_key(stage: str) -> tuple[int, int]:
    a, _, b = stage.partition("-")
    return int(a), int(b)


def render_form_paste(shuffled: list[dict], seed: int = SHUFFLE_SEED) -> str:
    """form-paste.md: moi trang 1 tieu de + ten anh + khoi chu dan vao mo ta + cau hoi a/b/d.
    Khong ghi ten video / apiName / lua chon / huong bai; chi ghi ma Mxx can duyet."""
    pending = [r["code"] for r in shuffled if r["status"] != "verified"]
    n_games = max((r["game"] for r in shuffled), default=0)
    opt_games = sorted({r["game"] for r in shuffled if r.get("optional")})
    out = ["# Nội dung dán vào Google Form", "",
           f"- Xếp theo ván (thứ tự ván trộn, seed {seed}; trong ván theo thời gian 2-1 → 3-2 → 4-2);"
           f" tạo trang theo đúng thứ tự M01..M{len(shuffled):02d}.",
           "- File này không chứa đáp án; bảng đối chiếu ở `mapping-private.csv` (KHÔNG gửi cho chuyên gia).",
           f"- Chờ duyệt (nhãn nháp, tác giả xem lại trước khi gửi): {', '.join(pending) or 'không có'}.",
           f"- Ván không bắt buộc: {', '.join(map(str, opt_games)) or 'không có'}"
           + (" (trước mỗi ván có trang hỏi làm tiếp hay gửi luôn)." if opt_games else "."),
           ""]
    for r in shuffled:
        title = f"{r['code']} · {r['stage']}"
        flag = " (chờ duyệt)" if r["status"] != "verified" else ""
        flag += " (không bắt buộc)" if r.get("optional") else ""
        has_board = r.get("board_t") is not None
        out += [f"## {title}{flag}", "", f"- Tiêu đề trang: `{title}`"]
        if has_board:
            out.append(f"- Ảnh trạng thái (đặt trước ảnh chọn lõi): `{r['code']}{BOARD_SUFFIX}.png`"
                       f" — tiêu đề ảnh: `{board_title(r['stage'], r.get('board_hidden', False))}`")
        out += [f"- Ảnh: `{r['code']}.png`", "",
                "Dán vào mô tả của trang:", "", "```", f"Ván {r['game']}/{n_games} · " + r["text"], "```", "",
                f"Câu hỏi (thứ tự trên trang: {'ảnh trạng thái, ' if has_board else ''}ảnh, {'b, e, a' if r['two_strips'] else 'a, e'}, d):", ""]
        # Google Sheets khong xuat tieu de trang: moi cau hoi phai tu mang ma man (scorer doc theo ma).
        q_a = Q_A_CHANGED if r["two_strips"] else Q_A_SAME
        pick_a = [f"- (a) tiêu đề câu hỏi: `{title} — {q_a}` — Trắc nghiệm — Bắt buộc"]
        pick_a += [f"  - lựa chọn: `Ô {i} — {name}`" for i, name in enumerate(r["choices"], 1)]
        q_roll = Q_ROLL_CHANGED if r["two_strips"] else Q_ROLL_SAME
        roll = [f"- (e) tiêu đề câu hỏi: `{title} — {q_roll}` — Hộp kiểm — Không bắt buộc — mô tả câu hỏi: {Q_ROLL_HINT}"]
        roll += [f"  - lựa chọn: `Ô {i} — {name}`" for i, name in enumerate(r["initial_choices"], 1)]
        if r["two_strips"]:  # quyet dinh tren 3 loi ban dau truoc (b, e), roi moi den loi cuoi (a)
            out.append(f"- (b) tiêu đề câu hỏi: `{title} — {Q_B}` — Trắc nghiệm — Bắt buộc")
            out += [f"  - lựa chọn: `Ô {i} — {name}`" for i, name in enumerate(r["initial_choices"], 1)]
            out.append(f"  - lựa chọn: `{B_UNDECIDED}`")
            out += roll + pick_a
        else:
            out += pick_a + roll
        out.append(f"- (d) tiêu đề câu hỏi: `{title} — {Q_D}` — Đoạn — Không bắt buộc — mô tả câu hỏi: {Q_D_HINT}")
        out.append("")
    return "\n".join(out)


def write_form(shuffled: list[dict], out: Path, seed: int = SHUFFLE_SEED) -> None:
    form = out / "form"
    form.mkdir(parents=True, exist_ok=True)
    (form / "form-paste.md").write_text(render_form_paste(shuffled, seed), encoding="utf-8")
    with (form / "mapping-private.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "video", "stage", "card1", "card2", "card3", "rerolled_apis", "rerolled_names",
                    "initial_apis"])
        for r in shuffled:
            w.writerow([r["code"], r["video"], r["stage"], *r["cards"],
                        "|".join(r["rerolled_apis"]), "|".join(r["rerolled_names"]),
                        "|".join(r["initial_cards"])])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--videos", "--select", nargs="*", default=VIDEOS, dest="videos",
                    help="id video can xuat (--select la ten khac)")
    ap.add_argument("--labels-dir", default=str(ROOT / "data/eval/playtest"))
    ap.add_argument("--video-dir", default=str(video_dir()))
    ap.add_argument("--out", default=str(ROOT / "local_docs/expert-form"))
    ap.add_argument("--offset", type=float, default=DEFAULT_OFFSET_S, help="giay cong them sau at_s cua offer cuoi")
    ap.add_argument("--no-frames", action="store_true", help="chi xuat chu, bo qua trich khung")
    ap.add_argument("--crop", action="store_true", help="cat khung theo bang CROPS (video stream)")
    ap.add_argument("--form", action="store_true",
                    help="xuat form/: anh M01..Mnn xao tron, form-paste.md, mapping-private.csv (khong ghi screens.md)")
    ap.add_argument("--seed", type=int, default=SHUFFLE_SEED)
    ap.add_argument("--required", nargs="*", default=None,
                    help="van bat buoc (xep truoc); van con lai khong bat buoc. Bo trong = moi van bat buoc")
    args = ap.parse_args(argv)

    out = Path(args.out)
    names = load_augment_names(ROOT / "data/cdragon_cache")
    records = []
    for vid in args.videos:
        path = Path(args.labels_dir) / f"{vid}.json"
        if not path.exists():
            print(f"bỏ qua {vid}: chưa có nhãn")
            continue
        labels = load(path)
        for sid, screen, held in collect(labels, vid):
            cards = final_cards(vid, screen)
            plan = plan_line(vid, labels.plan, screen.stage)
            records.append({
                "id": sid, "video": vid, "stage": screen.stage, "screen": screen,
                "status": "verified" if screen.verified else "draft",
                "image": f"screens/{sid}.png", "text": build_text(screen, held, names, labels.encounter, plan or UNKNOWN),
                "image_lines": build_image_lines(screen, held, names, labels.encounter,
                                                 plan_short(vid, labels.plan, screen.stage)),
                "cards": [(slot[0] if slot else "") for slot in cards],
                "choices": [slot_label(slot, names)[0] for slot in cards],
                "initial_cards": [(slot[0] if slot else "") for slot in initial_cards(vid, screen)],
                "initial_choices": [slot_label(slot, names)[0] for slot in initial_cards(vid, screen)],
                "two_strips": any(changed_slots(screen.offers[0].cards, cards)),
                "rerolled_apis": rerolled_away(screen.offers[0].cards, cards),
                "rerolled_names": [slot_label([a], names)[0]
                                   for a in rerolled_away(screen.offers[0].cards, cards)],
                "warnings": warnings_for(screen, cards) + ([] if plan else ["thiếu PLAN_CONTEXT (hướng ghi 'chưa rõ')"]),
                "board_t": BOARD_TIMES.get((vid, screen.stage)),
                # moc nam trong man chon loi = khung nguoi choi an bang loi xem ban
                "board_hidden": BOARD_TIMES.get((vid, screen.stage), -1.0) >= screen.offers[0].at_s,
            })

    def grab(rec: dict, target: Path) -> None:
        if args.no_frames:
            return
        box = CROPS.get(rec["video"]) if args.crop else None
        err = grab_png(Path(args.video_dir) / f"{rec['video']}.mp4", frame_time(rec["screen"], args.offset),
                       target, box, MASKS.get(rec["video"]), rec["screen"].close_s)
        if err:
            rec["warnings"].append(err)

    def grab_sheet(rec: dict, target: Path, context: list[str] | None = None) -> None:
        """Anh ghep Mxx.png: khung context + offer dau (tren) + offer cuoi (duoi) neu co o bi doi."""
        import cv2

        if args.no_frames:
            return
        from src.capture.video_source import VideoFrameSource

        screen = rec["screen"]
        first_idx, last_idx = 0, len(screen.offers) - 1
        changed = changed_slots(screen.offers[0].cards, final_cards(rec["video"], screen))
        masks, covers = MASKS.get(rec["video"]), COVERS.get(rec["video"])
        try:
            source = VideoFrameSource(Path(args.video_dir) / f"{rec['video']}.mp4")
            t_last, end_last = offer_frame_time(screen, last_idx, args.offset)
            last, ok_last = grab_frame(source, t_last, end_last, masks, covers)
            first, ok_first = last, ok_last
            if any(changed):
                t_first, end_first = offer_frame_time(screen, first_idx, args.offset)
                first, ok_first = grab_frame(source, t_first, end_first, masks, covers)
        except Exception as exc:
            rec["warnings"].append(f"không đọc được khung ({exc})")
            return
        if first is None or last is None:
            rec["warnings"].append("không đọc được khung")
            return
        if not (ok_first and ok_last):
            rec["warnings"].append("khung không hiện đủ 3 thẻ (kiểm tra ảnh)")
        target.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(target), compose_sheet(first, last, changed, context)):
            rec["warnings"].append("không ghi được PNG")

    def grab_board(rec: dict, target: Path) -> None:
        """Anh trang thai Mxx_ban.png: khung BOARD_TIMES nguyen man hinh, che stream (khong co the de che)."""
        import cv2

        if args.no_frames:
            return
        t = rec["board_t"]
        if t is None:
            rec["warnings"].append("chưa có mốc ảnh trạng thái (BOARD_TIMES)")
            return
        if t >= rec["screen"].close_s:
            rec["warnings"].append(f"mốc ảnh trạng thái {t:.2f}s không trước lúc chọn lõi")
            return
        from src.capture.video_source import VideoFrameSource

        try:
            frame = VideoFrameSource(Path(args.video_dir) / f"{rec['video']}.mp4").grab(t)
        except Exception as exc:
            rec["warnings"].append(f"không đọc được khung trạng thái ({exc})")
            return
        if frame is None:
            rec["warnings"].append(f"không đọc được khung trạng thái tại {t:.2f}s")
            return
        if t >= rec["screen"].offers[0].at_s and cards_visible(frame.image):  # khung an bang: phai thay ban
            rec["warnings"].append(f"mốc ảnh trạng thái {t:.2f}s vẫn thấy bảng lõi")
        image = cover_image(frame.image, COVERS.get(rec["video"]))
        if (image.shape[1], image.shape[0]) != REF_SIZE:
            image = cv2.resize(image, REF_SIZE)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(target), image):
            rec["warnings"].append("không ghi được PNG trạng thái")

    if args.form:
        unknown = set(args.required or []) - {r["video"] for r in records}
        if unknown:
            ap.error(f"--required co van khong nam trong danh sach xuat: {', '.join(sorted(unknown))}")
        shuffled = shuffle_codes(records, args.seed, args.required)
        for r in shuffled:
            grab_board(r, out / "form" / f"{r['code']}{BOARD_SUFFIX}.png")
            lines = r["image_lines"]  # dong dau "Man x-y" -> ghep ma man + van
            context = [f"{r['code']} · Ván {r['game']}/{shuffled[-1]['game']} · {lines[0]}", *lines[1:]]
            grab_sheet(r, out / "form" / f"{r['code']}.png", context)
            print(f"{r['code']} <- {r['id']} {r['status']} {'; '.join(r['warnings'])}")
        write_form(shuffled, out, args.seed)
        print(f"\n{len(shuffled)} màn -> {out / 'form'} (seed {args.seed})")
        return 0

    for r in records:
        grab(r, out / r["image"])
        print(f"{r['id']} {r['status']} {'; '.join(r['warnings'])}")
    records = [{k: v for k, v in r.items() if k != "screen"} for r in records]

    out.mkdir(parents=True, exist_ok=True)
    md = ["# Màn chọn lõi cho form chuyên gia", ""]
    for r in records:
        md += [f"## {r['id']}", f"- video: {r['video']} | màn: {r['stage']} | nhãn: {r['status']}",
               f"- ảnh: {r['image']}", f"- cảnh báo: {'; '.join(r['warnings']) or 'không'}", "",
               "```", r["text"], "```", "", f"![{r['id']}]({r['image']})", ""]
    (out / "screens.md").write_text("\n".join(md), encoding="utf-8")
    with (out / "screens.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "video", "stage", "status", "image", "hud_text", "card1", "card2", "card3", "canh_bao"])
        for r in records:
            w.writerow([r["id"], r["video"], r["stage"], r["status"], r["image"], r["text"],
                        *r["cards"], "; ".join(r["warnings"])])

    verified = sum(r["status"] == "verified" for r in records)
    print(f"\n{len(records)} màn: verified {verified}, draft {len(records) - verified}")
    print(f"màn thiếu HUD: {sum(any(x.startswith('thiếu HUD') for x in r['warnings']) for r in records)}")
    for st in ("2-1", "3-2", "4-2"):
        print(f"  màn {st}: {sum(r['stage'] == st for r in records)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
