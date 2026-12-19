"""Doc TEN LOI tren mot o cua man chon augment (moc M1).

Ba ban, cung mot giao dien, chon bang config `live.card_reader`:

    OcrCardReader     - OCR tieng Viet + khop ten, chay cuc bo, khong cham mang.
    GeminiCardReader  - boc AugmentReader san co (Gemini Vision, co cache aHash).
    HybridCardReader  - OCR truoc; chi goi Gemini cho o OCR khong chac.

Vi sao la Protocol chu khong phai mot lop duy nhat: ca hai deu co diem yeu
khac nhau, va cach duy nhat de biet ban nao tot hon tren mot ban record la
doi duoc chung tren CUNG bo nhan (scripts/eval_playtest.py).

DOC THEO TUNG O, khong doc ca man: sau mot lan reroll chi mot o doi, doc lai
ca ba la lang phi va - voi Gemini - la tra tien ba lan cho mot o.
"""

from __future__ import annotations

import difflib
import re
import time
from dataclasses import replace
from typing import Any, Collection, Mapping, Protocol, Sequence

import numpy as np

from ..capture.regions import ScreenRegions
from ..knowledge.augment_catalog import normalize
from ..knowledge.augment_features import OFFER_ROUNDS
from ..knowledge.name_index import NameIndex, fix_tier_ocr
from ..vision.augment_reader import AugmentReader, CardRead

SCREEN = "augment_select"
SLOTS = 3

# OCR tieng Viet hay roi dau ("Bai Hc So Khai"), nen sau khop chinh xac va khop
# theo goc van con mot buoc khop gan dung. Nguong CHAT: mot goi y sai ma trong
# co ve dung con te hon la khong doc duoc, vi nguoi choi khong co cach nao biet.
FUZZY_CUTOFF = 0.82
# Ten loi luon nam o dong tren cung cua o chu (y ~14-42 / 185 px). Chi nhan dang dai
# nay, khong det, ton ~8 ms thay vi ~230 ms cho OCR ca the (12 video, 2026-12-01).
TITLE_BAND = 0.28
# Hau to bac cua ten: "Phuoc Lanh Vu Tru III", "Thung Phe Lieu+". Nhan dang khong det
# hay rot mot chu "I" (III -> II, II -> I), nen ten tieu de chi cho biet HO. Trong ho, luot
# chao (Plus o 3-2, PlusPlus o 4-2) va bac hiem (mau icon) tach duoc 43/46 ho; con lai
# thi doc lai day du.
TIER_SUFFIX = re.compile(r"(\s+(i{1,3}|iv)|\s*\+{1,2})$")
# Bang toc/he: moi toc/he mot dong cao co dinh (53 px trong crop 238x534 o 1080p, do tren
# minh_06). Trong dong: so luong o x 108-134, ten o x >= 132, nua tren dong; nua duoi la
# moc kich hoat ("2 > 4 > 6") - OCR ca khoi tung lay so cua dong nay lam so luong, va
# tra ten truoc so khi ten nam cao hon, nen so bi gan sang toc/he ke tiep.
TRAIT_BASE = (238, 534)
TRAIT_PITCH = 53
TRAIT_NAME_BOX = (132, 4, 238, 30)          # x0, y0, x1, y1 trong mot dong, theo TRAIT_BASE
TRAIT_COUNT_BOX = (108, 10, 134, 38)
# ~36 ten toc/he, cap gan nhau nhat giong 0,875 ("thuat si"/"thuat su") - tren ca nguong
# chung - nen ha nguong khong them cap nham; doc lech dau ("Mt Trai") thi van khop.
TRAIT_CUTOFF = 0.72
# Tu 10 toc/he bang chia 2 trang (9 dong/trang), nut phan trang o dong cuoi: "N+" = dang
# o trang 1, con N dong o trang 2; "+N" = dang o trang 2, N dong o trang 1. Trang 1 la
# 9 toc/he manh nhat - nhan tu 2026-12-02 chi lay trang 1. Do tren minh_12 (900-1085 s).
TRAIT_PAGER_BOX = (50, 479, 115, 527)
RE_TRAIT_PAGER = re.compile(r"^(\+?)\s*(\d{1,2})\s*(\+?)$")


def resolve_name(
    lines: Sequence[str], index: NameIndex, namespace: str = "augments", cutoff: float = FUZZY_CUTOFF
) -> list[str]:
    """Cac dong OCR -> apiName. Rong = khong doan.

    Thu dong dau VA dong dau ghep dong ke: ten dai xuong hai dong la chuyen
    thuong gap, va bo cu chi lay `texts[0]` nen doc thieu.
    Ten ung voi HAI apiName tra ve ca hai - do la cap map mo that su.
    """
    texts = [x.strip() for x in lines if x and x.strip()]
    if not texts:
        return []
    candidates = [fix_tier_ocr(texts[0])] + ([f"{texts[0]} {fix_tier_ocr(texts[1])}"] if len(texts) > 1 else [])

    for text in candidates:
        hits = index.resolve(text, namespace, "vi")
        if hits:
            return hits
    for text in candidates:
        if len(normalize(text)) >= 4:
            hits = index.resolve_stem(text, namespace, "vi")
            if hits:
                return hits

    table = index.by_norm.get(namespace, {}).get("vi", {})
    best, best_ratio = None, cutoff
    for text in candidates:
        norm = normalize(text)
        for name in difflib.get_close_matches(norm, table.keys(), n=1, cutoff=cutoff):
            ratio = difflib.SequenceMatcher(None, norm, name).ratio()
            if ratio >= best_ratio:
                best, best_ratio = name, ratio
    if best:
        return list(table[best])
    for text in candidates:
        hits = index.resolve_lossy(text, namespace, "vi")
        if hits:
            return hits
    return []


def augment_families(index: NameIndex) -> dict[str, frozenset[str]]:
    """apiName -> ca ho trung ten goc (I/II/III, +/++), chi cho loi co ban khac bac."""
    families: dict[str, set[str]] = {}
    for norm, apis in index.by_norm.get("augments", {}).get("vi", {}).items():
        families.setdefault(TIER_SUFFIX.sub("", norm), set()).update(apis)
    return {a: frozenset(apis) for apis in families.values() if len(apis) > 1 for a in apis}


def tiered_augments(index: NameIndex) -> frozenset[str]:
    """apiName cua cac loi co ban khac bac trung ten goc (I/II/III, +/++)."""
    return frozenset(augment_families(index))


class CardReader(Protocol):
    """Giao dien ma LiveSession phu thuoc vao."""

    name: str

    def read_slot(
        self, frame: np.ndarray, slot: int, stage: str = "", peers: Sequence[str] = ()
    ) -> CardRead: ...

    def read_traits(self, frame: np.ndarray) -> dict[str, int]: ...


class OcrCardReader:
    """OCR o chu cua the roi khop voi NameIndex."""

    name = "ocr"

    def __init__(
        self,
        regions: ScreenRegions,
        name_index: NameIndex,
        *,
        ocr: Any | None = None,
        title_ocr: Any | None = None,
        lines_ocr: Any | None = None,
        cutoff: float = FUZZY_CUTOFF,
        offer_rounds: Mapping[str, Sequence[str]] | None = None,
        rarity: Mapping[str, int | None] | None = None,
        not_live: Collection[str] = (),
    ) -> None:
        self.regions = regions
        self.name_index = name_index
        self.cutoff = cutoff
        self._ocr = ocr
        self._title_ocr = title_ocr
        self._lines_ocr = lines_ocr
        self._families = augment_families(name_index)
        # Thieu (rong) = khong loc theo nguon do; ca hai rong thi loi nhieu bac luon doc lai day du.
        self.offer_rounds = offer_rounds or {}
        self.rarity = rarity or {}
        # live=false (augment_overrides): khong con trong game nen khong bao gio duoc chao -> bo khoi ho.
        self.not_live = frozenset(not_live)

    @property
    def ocr(self) -> Any:
        if self._ocr is None:
            from ..vision.ocr_engine import read_full  # noqa: PLC0415 - nap tre, model nang

            self._ocr = read_full
        return self._ocr

    @property
    def title_ocr(self) -> Any:
        if self._title_ocr is None:
            from ..vision.ocr_engine import read_line  # noqa: PLC0415 - nap tre, model nang

            self._title_ocr = read_line
        return self._title_ocr

    @property
    def lines_ocr(self) -> Any:
        if self._lines_ocr is None:
            from ..vision.ocr_engine import read_lines  # noqa: PLC0415 - nap tre, model nang

            self._lines_ocr = read_lines
        return self._lines_ocr

    def read_slot(
        self, frame: np.ndarray, slot: int, stage: str = "", peers: Sequence[str] = ()
    ) -> CardRead:
        from ..vision.preprocess import ocr_texts  # noqa: PLC0415

        crop = self.regions.crop(frame, SCREEN, f"card_text_{slot}")
        fast = self._read_title(crop, slot, frame, stage, peers)
        if fast is not None:
            return fast
        texts = [t for t in ocr_texts(self.ocr(crop)) if t.strip()]
        raw_title = texts[0] if texts else ""
        body = " ".join(texts[1:])

        api_names = self._live(resolve_name(texts, self.name_index, "augments", self.cutoff))
        if not api_names:
            return CardRead(
                slot=slot,
                title=raw_title,
                body=body,
                api_names=(),
                confidence=0.0,
                reason=(f"không khớp tên nào (OCR đọc: {raw_title!r})" if raw_title
                        else "OCR không đọc được chữ nào trên thẻ"),
            )

        display = self.name_index.display_name(api_names[0], "augments", "vi") or raw_title
        ambiguous = len(api_names) > 1
        return CardRead(
            slot=slot,
            title=display,
            body=body,
            api_names=tuple(api_names),
            confidence=0.6 if ambiguous else 1.0,
            reason=(f"OCR {raw_title!r} khớp {display}"
                    + (" — cặp trùng tên, giữ cả hai" if ambiguous else "")),
        )

    def peek_title(self, frame: np.ndarray, slot: int) -> tuple[str, ...]:
        """Ten doc nhanh tu dai tieu de (~10 ms), de biet the da dung yen chua.

        Co the sai bac (III -> II): chi dung de so hai khung voi nhau, KHONG phai ket qua.
        """
        crop = self.regions.crop(frame, SCREEN, f"card_text_{slot}")
        return tuple(self._title_names(crop)[1])

    def _title_names(self, crop: np.ndarray) -> tuple[list[str], list[str]]:
        from ..vision.preprocess import ocr_texts  # noqa: PLC0415

        band = crop[: max(1, int(crop.shape[0] * TITLE_BAND))]
        texts = [t for t in ocr_texts(self.title_ocr(band)) if t.strip()]
        return texts, self._live(resolve_name(texts, self.name_index, "augments", self.cutoff))

    def _live(self, api_names: list[str]) -> list[str]:
        """Bo loi live=false; hai ban trung han ten (Thuc Vat Hap Thu / +) thi con ban dang chao."""
        return [a for a in api_names if a not in self.not_live] or api_names

    def _read_title(
        self, crop: np.ndarray, slot: int, frame: np.ndarray, stage: str, peers: Sequence[str]
    ) -> CardRead | None:
        """Duong nhanh: chi dai tieu de. None = khong chac, doc lai ca the.

        Chi nhan khi ra dung MOT loi; loi thuoc ho nhieu bac thi phai chot duoc
        dung mot thanh vien (`_pick_member`). Mo ta (`body`) bo trong - no chi
        di vao log, khong vao cham diem.
        """
        texts, api_names = self._title_names(crop)
        if len(api_names) != 1:
            return None
        api, note = api_names[0], ""
        if api in self._families:
            picked = self._pick_member(self._families[api], frame, stage, peers)
            if picked is None:
                return None
            api, note = picked
        display = self.name_index.display_name(api, "augments", "vi") or texts[0]
        return CardRead(
            slot=slot, title=display, body="", api_names=(api,),
            confidence=1.0, reason=f"OCR tiêu đề {texts[0]!r} khớp {display}{note}",
        )

    def _pick_member(
        self, family: frozenset[str], frame: np.ndarray, stage: str, peers: Sequence[str]
    ) -> tuple[str, str] | None:
        """Mot thanh vien cua ho theo luot chao VA bac hiem, None neu con != 1.

        Loc CA HAI khi co du lieu, khong dung o bo loc dau tien: stage doc sai
        hay bac doc nham thi hai bo loc mau thuan, ho rong va the duoc doc lai.
        Thanh vien thieu du lieu (khong co luot/bac) khong bi loai.
        """
        members = sorted(m for m in family if m not in self.not_live)
        if stage in OFFER_ROUNDS:
            members = [m for m in members if not self.offer_rounds.get(m) or stage in self.offer_rounds[m]]
        rarity = self._rarity(frame, peers) if self.rarity else None
        if rarity is not None:
            members = [m for m in members if self.rarity.get(m) in (None, rarity)]
        if len(members) != 1:
            return None
        return members[0], f" (họ nhiều bậc: vòng {stage or '?'}, bậc {rarity or '?'})"

    def _rarity(self, frame: np.ndarray, peers: Sequence[str]) -> int | None:
        """Bac cua man. Ba the mot luot chao luon cung bac, nen bac cua the khac DA
        CHOT (tu du lieu, khong can pixel - dung ca luc the dang mo hay bi chuot de)
        duoc uu tien; khong co thi doc mau icon. Hai nguon khac nhau -> None."""
        from ..vision.card_rarity import screen_rarity  # noqa: PLC0415 - can cv2

        known = {self.rarity.get(a) for a in peers} - {None}
        from_peers = known.pop() if len(known) == 1 else None
        seen = screen_rarity(frame)
        if from_peers is not None and seen is not None and from_peers != seen:
            return None
        return from_peers if from_peers is not None else seen

    def read_traits(self, frame: np.ndarray) -> dict[str, int]:
        """Doc bang toc/he ben trai theo TUNG DONG: ten va so luong cat rieng, rec theo lo.

        Dong khong khop ten nao (dong trong, bi tooltip do che) thi bo qua dong do, khong
        dung lai: mot dong doc hong o giua khong duoc lam mat cac dong sau.
        12 video, 421 cap khung lien tiep: ra cung ket qua 99% (OCR ca khoi: 57%), ~110 ms
        thay vi ~350 ms tren may ranh (2026-12-01).
        """
        try:
            crop = self.regions.crop(frame, "hud", "traits")
        except Exception:                                   # noqa: BLE001 - thieu ROI thi bo qua
            return {}
        h, w = crop.shape[:2]
        sx, sy = w / TRAIT_BASE[0], h / TRAIT_BASE[1]

        def cut(row: int, box: tuple[int, int, int, int]) -> np.ndarray:
            y = row * TRAIT_PITCH
            return crop[int((y + box[1]) * sy):int((y + box[3]) * sy), int(box[0] * sx):int(box[2] * sx)]

        rows = int(TRAIT_BASE[1] // TRAIT_PITCH)
        names = self.lines_ocr([cut(r, TRAIT_NAME_BOX) for r in range(rows)])
        found: list[tuple[int, str]] = []
        for row, text in enumerate(names):
            text = text.strip()
            hits = resolve_name([text], self.name_index, "traits", TRAIT_CUTOFF) if len(text) >= 3 else []
            if len(hits) == 1 and hits[0] not in {a for _, a in found}:
                found.append((row, hits[0]))
        counts = self.lines_ocr([cut(row, TRAIT_COUNT_BOX) for row, _ in found])
        return {
            api: int(c.strip()) for (_, api), c in zip(found, counts) if c.strip().isdigit()
        }

    def trait_page(self, frame: np.ndarray) -> int | None:
        """Trang bang toc/he dang hien (1 hoac 2), None neu bang khong phan trang."""
        try:
            crop = self.regions.crop(frame, "hud", "traits")
        except Exception:                                   # noqa: BLE001 - thieu ROI thi bo qua
            return None
        h, w = crop.shape[:2]
        sx, sy = w / TRAIT_BASE[0], h / TRAIT_BASE[1]
        x0, y0, x1, y1 = TRAIT_PAGER_BOX
        text = self.lines_ocr([crop[int(y0 * sy):int(y1 * sy), int(x0 * sx):int(x1 * sx)]])[0]
        m = RE_TRAIT_PAGER.match(text.strip())
        if not m or bool(m.group(1)) == bool(m.group(3)):
            return None                                     # o trong / icon: khong co nut
        return 2 if m.group(1) else 1


class GeminiCardReader:
    """Boc AugmentReader: doc ca man mot lan, phuc vu tung o tu ket qua do.

    AugmentReader da co cache aHash rieng, nen goi `read_slot` ba lan tren cung
    mot khung khong ton ba lan goi mang. Cache cua chinh lop nay chi de khong
    bam lai aHash ba lan.
    """

    name = "gemini"

    def __init__(self, reader: AugmentReader) -> None:
        self.reader = reader
        self._last_key: int | None = None
        self._last: Any = None
        # So lan THUC SU goi mang (khong tinh trung cache aHash) - vo live ghi vao log
        # de biet do tre doc the den tu Gemini hay tu OCR.
        self.calls = 0

    def _reading(self, frame: np.ndarray) -> Any:
        key = int(frame.sum())      # dinh danh re cho "van la khung vua roi"
        if key != self._last_key or self._last is None:
            t0 = time.perf_counter()
            self._last = self.reader.read(frame)
            self._last_key = key
            self.last_latency_ms = (time.perf_counter() - t0) * 1000.0
            if getattr(self._last, "source", "") != "cache":
                self.calls += 1
        return self._last

    def read_slot(
        self, frame: np.ndarray, slot: int, stage: str = "", peers: Sequence[str] = ()
    ) -> CardRead:
        reading = self._reading(frame)
        for card in reading.cards:
            if card.slot == slot:
                return card
        return CardRead(slot, "", "", (), 0.0, f"Gemini không trả về ô {slot + 1}")

    def read_traits(self, frame: np.ndarray) -> dict[str, int]:
        return dict(self._reading(frame).traits)

    def cached_traits(self, frame: np.ndarray) -> dict[str, int] | None:
        """Toc/he Gemini da doc cho DUNG khung nay, hoac None neu chua goi."""
        if self._last is None or int(frame.sum()) != self._last_key:
            return None
        return dict(self._last.traits)


class HybridCardReader:
    """OCR truoc, Gemini chi cho o OCR khong chac, Gemini loi thi giu OCR.

    Do tren 111 the development (2026-11-07): OCR + khop danh muc ra dung 107,
    sai 0, moi dong ~15 ms; Gemini mat trung vi 2,2 s va khoa free hay dinh
    503/429. Nen phan lon o khong can goi mang, va khi mang loi o do van co
    ket qua OCR (co the rong hoac mo ho) thay vi trong tron.
    """

    name = "hybrid"

    def __init__(self, ocr: OcrCardReader, gemini: GeminiCardReader) -> None:
        self.ocr = ocr
        self.gemini = gemini

    def read_slot(
        self, frame: np.ndarray, slot: int, stage: str = "", peers: Sequence[str] = ()
    ) -> CardRead:
        card = self.ocr.read_slot(frame, slot, stage, peers)
        if len(card.api_names) == 1:
            return card
        try:
            fallback = self.gemini.read_slot(frame, slot)
        except Exception as exc:                      # noqa: BLE001 - mang loi thi giu OCR
            return replace(card, reason=f"{card.reason}; Gemini lỗi: {exc}")
        if fallback.api_names:
            return fallback
        return replace(card, reason=f"{card.reason}; Gemini: {fallback.reason}")

    def peek_title(self, frame: np.ndarray, slot: int) -> tuple[str, ...]:
        return self.ocr.peek_title(frame, slot)

    def read_traits(self, frame: np.ndarray) -> dict[str, int]:
        traits = self.gemini.cached_traits(frame)
        return traits if traits else self.ocr.read_traits(frame)

    def trait_page(self, frame: np.ndarray) -> int | None:
        return self.ocr.trait_page(frame)
