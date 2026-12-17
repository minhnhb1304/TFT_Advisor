"""Overlay ve THANG len khung video - thu kieu Blitz truoc khi dua vao game.

Hai mau lay tu local_docs/research/261007-blitz-overlay.md:
  1. Thong tin neo vao thu no giai thich: moi the loi mang mot huy hieu
     (bac, thu hang, diem) ngay tren canh tren cua o chu, khong gom ve panel.
  2. Mot widget kinh mo nho cho dong CHON/DOI - chi ket luan, khong danh sach.

Huy hieu dat NGAY TREN o chu (phan hinh minh hoa), khong o duoi: duoi mo ta la cho cac overlay
khac (MetaTFT trong video dat_01) da chiem.

Tach hai phan:
  - `layout()` + `frost()`: thuan Python/numpy, test duoc khong can Qt;
  - `paint()`: QPainter, chi ve theo du lieu da co (SlotVM, VerdictVM).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Sequence

import cv2
import numpy as np

from ..capture.regions import ScreenRegions
from .bands import Band
from .viewmodel import (ALL_PLANS, MARK, CardLabelVM, ChipVM, PlanMarkVM, SlotVM, VerdictVM, compact_chips, compact_verdict,
                        note_under_headline)

Rect = tuple[int, int, int, int]                 # left, top, right, bottom

# Che do gon: nen DAC (khong trong suot) de chu doc duoc tren bat ky nen game nao.
COMPACT_BG = (12, 12, 16, 255)
COMPACT_TEXT = (240, 240, 240)
COMPACT_DIM = "#b4b8c2"


class OverlayMode(Enum):
    """Gon (mac dinh) | Day du (nhu truoc khi gon, de so khi demo) | Tat (chi con vien trang thai)."""

    COMPACT = "compact"
    FULL = "full"
    OFF = "off"

    def next(self) -> "OverlayMode":
        modes = list(OverlayMode)
        return modes[(modes.index(self) + 1) % len(modes)]


BADGE_H = 0.034                                   # theo chieu cao khung - UI game co theo chieu cao
VERDICT_TOP = 0.055
VERDICT_H = 0.078
VERDICT_W = 0.66
CHIP_FONT = 1 / 60                                # 18 px o khung 1080 - san chu cua che do gon
CHIP_GAP = 0.008                                  # khe giua chip va nut doi
CHIP_ROW_GAP = 3                                  # px giua hai dong chip khi tran be ngang the


@dataclass(frozen=True)
class Layout:
    """Vi tri tinh bang pixel tren khung DANG VE (da co gian)."""

    cards: tuple[Rect, ...]
    rerolls: tuple[Rect, ...]
    verdict: Rect
    badge_h: int
    chips: tuple[Rect, ...] = ()      # o toi da cua chip moi the: day o chu -> tren nut doi
    chip_font: int = 18


def layout(regions: ScreenRegions, width: int, height: int) -> Layout:
    """Vi tri overlay cho khung `width` x `height`.

    Dung chinh vung cat cua bo doc (kem diem neo) nen 16:10 khong lech: cho nao
    bo doc doc duoc thi huy hieu nam dung cho do.
    """
    cards = tuple(regions.region("augment_select", f"card_text_{i}").to_pixels(width, height)
                  for i in range(3))
    rerolls = tuple(regions.region("augment_select", f"reroll_{i}").to_pixels(width, height)
                    for i in range(3))
    w = min(int(VERDICT_W * height), width - 16)
    left = (width - w) // 2
    top = int(VERDICT_TOP * height)
    font = max(12, round(CHIP_FONT * height))
    chip_h = int(font * 1.75)
    gap = max(4, int(CHIP_GAP * height))
    # Chip nam trong khe giua o chu (mo ta) va nut doi: khong de len chu mo ta cua game.
    chips = tuple((c[0], r[1] - gap - chip_h, c[2], r[1] - gap) for c, r in zip(cards, rerolls))
    return Layout(cards, rerolls, (left, top, left + w, top + int(VERDICT_H * height)),
                  max(12, int(BADGE_H * height)), chips, font)


def frost(rgb: np.ndarray, rect: Rect, darken: float = 0.45) -> None:
    """Lam mo + toi vung `rect` TAI CHO - nen 'kinh mo' cho widget ket luan."""
    left, top, right, bottom = rect
    roi = rgb[max(0, top):bottom, max(0, left):right]
    if roi.size == 0:
        return
    k = max(3, (roi.shape[0] // 3) | 1)
    roi[:] = (cv2.GaussianBlur(roi, (k, k), 0) * (1.0 - darken)).astype(rgb.dtype)


def badge_text(slot: SlotVM) -> str:
    """Chu trong huy hieu, khong ke o vuong bac."""
    if slot.unread:
        return "chưa đọc được"
    if slot.score is None:
        return "?"
    rank = f"#{slot.rank}  " if slot.rank else ""
    mark = "  ~" if slot.ambiguous or slot.low_confidence else ""
    return f"{rank}{slot.score_text.replace('.', ',')}{mark}"


def plan_pills(cards: Sequence[CardLabelVM]) -> dict[int, list[tuple[str, str]]]:
    """O -> [(nhan, khoa nhom)] cua cac nhan o do. Thuan, test duoc."""
    out: dict[int, list[tuple[str, str]]] = {}
    for card in cards:
        out.setdefault(card.slot, []).append((card.text, card.group))
    return out


Part = tuple[str, tuple[str, ...]]                # (chu, mau trai -> phai; hai mau = khoa ghep Fast8/9)


def mark_parts(mark: PlanMarkVM) -> list[Part]:
    """`▸F9 F8` / `▸Mọi hướng`: mui ten mo, moi token mau huong cua no."""
    from . import theme

    if mark.agree:
        return [(MARK, (COMPACT_DIM,)), (ALL_PLANS, (rgb_css(COMPACT_TEXT),))]
    out: list[Part] = [(MARK, (COMPACT_DIM,))]
    for i, (key, token) in enumerate(zip(mark.plans, mark.tokens)):
        if i:
            out.append((" ", (COMPACT_DIM,)))
        out.append((token, theme.plan_fills(key)))
    return out


def score_label(slot: SlotVM) -> str:
    """`0,58 · #2` cua mot the; rong khi the chua doc/chua co diem. Cung so voi web replay."""
    if slot.unread or slot.score is None:
        return ""
    rank = f" · #{slot.rank}" if slot.rank else ""
    return f"{slot.score_text.replace('.', ',')}{rank}"


def scored_chips(slots: Sequence[SlotVM], plans: Sequence[CardLabelVM],
                 marks: Sequence[PlanMarkVM]) -> list[tuple[ChipVM, str]]:
    """(chip, diem) moi the: the chi co diem van co chip. Thuan, test duoc khong can Qt."""
    chips = {c.slot: c for c in compact_chips(slots, plans, marks)}
    out = []
    for slot in slots:
        label = score_label(slot)
        chip = chips.get(slot.slot) or (ChipVM(slot.slot) if label else None)
        if chip is not None:
            out.append((chip, label))
    return out


def chip_parts(chip: ChipVM, score: str = "") -> tuple[list[Part], list[Part]]:
    """(diem + bac + nhan ban chat, phan dau huong) cua mot chip - thuan, test duoc khong can Qt."""
    from . import theme

    head: list[Part] = []
    if score:
        head.append((score, (rgb_css(COMPACT_TEXT),)))
    if chip.tier:
        if score:
            head.append((" · ", (COMPACT_DIM,)))
        head.append((chip.tier, (tier_text_color(chip.tier),)))
    for i, (key, token) in enumerate(zip(chip.plans, chip.tokens)):
        if i == 0 and (chip.tier or score):
            head.append((" · ", (COMPACT_DIM,)))
        elif i:
            head.append((" ", (COMPACT_DIM,)))
        head.append((token, theme.plan_fills(key)))
    return head, mark_parts(chip.mark) if chip.mark else []


def chip_rows(chip: ChipVM, width_of, max_width: float, score: str = "") -> list[list[Part]]:
    """Mot dong neu vua be ngang the, khong thi hai dong (bac + nhan | dau huong). Khong bao gio cat chu (D3)."""
    head, mark = chip_parts(chip, score)
    one = head + ([(" · ", (COMPACT_DIM,))] if head and mark else []) + mark
    if not (head and mark) or sum(width_of(t) for t, _ in one) <= max_width:
        return [one]
    return [head, mark]


def rgb_css(rgb: tuple[int, ...]) -> str:
    return "#%02x%02x%02x" % tuple(rgb[:3])


def compact_labels(slots: Sequence[SlotVM], verdict: VerdictVM,
                   plans: Sequence[CardLabelVM] = (), marks: Sequence[PlanMarkVM] = ()) -> list[str]:
    """Moi chuoi che do gon se ve - thuan, test duoc khong can Qt."""
    labels = [chip.text for chip in compact_chips(slots, plans, marks)]
    if verdict.action:
        labels.append(compact_verdict(verdict))
        if verdict.action == "ĐỔI" and verdict.slot is not None:
            labels.append("ĐỔI")
    return labels


def tier_text_color(tier: str) -> str:
    """Mau chu bac tren nen chip: mau theme neu du tuong phan (>= 4.5), khong thi xam sang (bac D...)."""
    from . import theme

    color = theme.TIER_COLORS.get(tier, "")
    return color if color and theme.contrast(color, COMPACT_BG) >= 4.5 else COMPACT_DIM


def border_slots(verdict: VerdictVM, slots: Sequence[SlotVM]) -> list[int]:
    """O duoc vien trong che do gon: chi khi CHON va vuot ro (band None); doi/sat nut thi khong."""
    if verdict.action != "CHỌN" or verdict.band is not None:
        return []
    return [s.slot for s in slots if s.recommended]


@dataclass(frozen=True)
class PickBorder:
    """Vien tren video chi o replay (P3, luat 7): the goi y, the da chon, hoac trung nhau."""

    slot: int
    kind: str                 # "suggested" | "picked" | "both"
    band: Band | None = None


def pick_borders(choice) -> list[PickBorder]:
    """`ChoiceVM` -> cac vien can ve. Thuan, test duoc khong can Qt.

    Goi y: vien lien mau ACCENT. Da chon: vien net dut mau dai. Trung the: MOT vien kem dau ✓.
    """
    if choice is None:
        return []
    s, p = choice.suggested_slot, choice.picked_slot
    if s is not None and s == p:
        return [PickBorder(s, "both", choice.band)]
    out = []
    if s is not None:
        out.append(PickBorder(s, "suggested"))
    if p is not None:
        out.append(PickBorder(p, "picked", choice.band))
    return out


def paint(painter, lay: Layout, slots: Sequence[SlotVM], verdict: VerdictVM,
          plans: Sequence[CardLabelVM] = (), mode: OverlayMode = OverlayMode.COMPACT,
          card_borders: bool = True, marks: Sequence[PlanMarkVM] = ()) -> None:
    """Ve overlay theo `mode`: OFF khong ve gi, FULL nhu cu, COMPACT la chip + mot dong.

    `card_borders=False` khi replay da tu ve vien goi y/da chon (`paint_borders`): tranh hai vien chong nhau.
    `marks` = dau huong (chi khi dang o Moi huong; da chon mot huong thi rong).
    """
    if mode is OverlayMode.FULL:
        _paint_full(painter, lay, slots, verdict, plans, card_borders, marks)
    elif mode is OverlayMode.COMPACT:
        _paint_compact(painter, lay, slots, verdict, plans, card_borders, marks)


def paint_borders(painter, lay: Layout, borders: Sequence[PickBorder]) -> None:
    """Ve vien goi y / da chon len khung (moi che do, ke ca tat overlay)."""
    from PyQt6 import QtCore, QtGui

    from . import theme

    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    bh, px = lay.badge_h, lay.chip_font
    families = [name.strip(" '") for name in theme.FONT.split(",")]

    def color(css: str) -> QtGui.QColor:
        r, g, b, a = theme._rgb(css)
        return QtGui.QColor(int(r), int(g), int(b), int(a * 255))

    for border in borders:
        if border.slot >= len(lay.cards):
            continue
        left, top, right, bottom = lay.cards[border.slot]
        band = border.band
        band_css = theme.BAND_COLORS.get(band.key, theme.ACCENT) if band else theme.ACCENT
        solid = border.kind != "picked"
        paint_color = color(theme.ACCENT if solid else band_css)
        pen = QtGui.QPen(paint_color, max(2, bh // 10))
        if not solid:
            pen.setStyle(QtCore.Qt.PenStyle.DashLine)
        pad = bh // 5
        painter.setPen(pen)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(QtCore.QRectF(left - pad, top - pad, right - left + 2 * pad,
                                              bottom - top + 2 * pad), bh / 4, bh / 4)

        # Nhan chu + dau di kem (mau khong dung mot minh), ngay tren canh tren cua vien.
        text = {"suggested": "Gợi ý", "picked": "Bạn chọn", "both": "Bạn chọn = gợi ý"}[border.kind]
        if band is not None and border.kind != "suggested":
            text = f"{band.mark} {text}"
        font = QtGui.QFont()
        font.setFamilies(families)
        font.setPixelSize(px)
        font.setWeight(QtGui.QFont.Weight.Bold)
        painter.setFont(font)
        width = painter.fontMetrics().horizontalAdvance(text) + px
        box = QtCore.QRectF(left - pad, top - pad - px * 1.7, width, px * 1.5)
        painter.setPen(QtGui.QPen(paint_color, 1.5))
        painter.setBrush(QtGui.QColor(*COMPACT_BG))
        painter.drawRoundedRect(box, box.height() / 2, box.height() / 2)
        painter.setPen(paint_color)
        painter.drawText(box, QtCore.Qt.AlignmentFlag.AlignCenter, text)


def _paint_compact(painter, lay: Layout, slots: Sequence[SlotVM], verdict: VerdictVM,
                   plans: Sequence[CardLabelVM], card_borders: bool = True,
                   marks: Sequence[PlanMarkVM] = ()) -> None:
    """Chip bac + huong duoi moi the, vien chi khi vuot ro, mot dong ket luan. Nen dac, chu >= 18 px."""
    from PyQt6 import QtCore, QtGui

    from . import theme

    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    px, bh = lay.chip_font, lay.badge_h
    reroll = verdict.action == "ĐỔI"
    accent = QtGui.QColor(theme.WARN if reroll else theme.ACCENT)
    solid = QtGui.QColor(*COMPACT_BG)
    families = [name.strip(" '") for name in theme.FONT.split(",")]

    def font() -> QtGui.QFont:
        f = QtGui.QFont()
        f.setFamilies(families)
        f.setPixelSize(px)
        f.setWeight(QtGui.QFont.Weight.Bold)
        return f

    def pill(rect: QtCore.QRectF, border: QtGui.QColor | None = None) -> None:
        painter.setPen(QtGui.QPen(border, 1.5) if border else QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(solid)
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)

    # Vien o duoc khuyen: chi khi vuot ro (band None). Sat nut / doi thi khong vien - tranh ra lenh.
    for index in border_slots(verdict, slots) if card_borders else ():
        if index < len(lay.cards):
            left, top, right, bottom = lay.cards[index]
            painter.setPen(QtGui.QPen(accent, max(2, bh // 10)))
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            pad = bh // 5
            painter.drawRoundedRect(QtCore.QRectF(left - pad, top - pad, right - left + 2 * pad,
                                                  bottom - top + 2 * pad), bh / 4, bh / 4)

    painter.setFont(font())
    metrics = painter.fontMetrics()

    def paint_row(parts: list[Part], left: float, top: float, right: float, bottom: float, pad: int) -> None:
        text_w = sum(metrics.horizontalAdvance(t) for t, _ in parts)
        width = min(text_w + 2 * pad, right - left)
        box = QtCore.QRectF((left + right - width) / 2, top, width, bottom - top)
        pill(box)
        x = box.left() + (width - text_w) / 2
        for text, colors in parts:
            w = metrics.horizontalAdvance(text)
            if len(colors) == 1:
                painter.setPen(QtGui.QColor(colors[0]))
            else:                                         # khoa ghep (Fast8/9): chu hai nua mau
                grad = QtGui.QLinearGradient(x, 0, x + w, 0)
                for j, c in enumerate(colors):
                    grad.setColorAt(j / len(colors), QtGui.QColor(c))
                    grad.setColorAt((j + 1) / len(colors) - (1e-3 if j + 1 < len(colors) else 0), QtGui.QColor(c))
                painter.setPen(QtGui.QPen(QtGui.QBrush(grad), 1))
            painter.drawText(QtCore.QRectF(x, box.top(), w + 2, box.height()),
                             QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, text)
            x += w

    for chip, score in scored_chips(slots, plans, marks):
        if chip.slot >= len(lay.chips):
            continue
        left, top, right, bottom = lay.chips[chip.slot]
        pad = (bottom - top) // 2
        rows = chip_rows(chip, metrics.horizontalAdvance, right - left - 2 * pad, score)
        # Hai dong: dong tren (bac + nhan) dat ngay tren dong duoi, van trong khe o chu -> nut doi.
        for row_index, parts in enumerate(rows):
            shift = (len(rows) - 1 - row_index) * (bottom - top + CHIP_ROW_GAP)
            paint_row(parts, left, top - shift, right, bottom - shift, pad)

    if reroll and verdict.slot is not None and verdict.slot < len(lay.rerolls):
        left, top, right, bottom = lay.rerolls[verdict.slot]
        painter.setPen(QtGui.QPen(accent, max(2, bh // 8)))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        pad = bh // 6
        painter.drawRoundedRect(QtCore.QRectF(left - pad, top - pad, right - left + 2 * pad,
                                              bottom - top + 2 * pad), bh / 4, bh / 4)
        painter.setFont(font())
        w = painter.fontMetrics().horizontalAdvance("ĐỔI") + px
        tag = QtCore.QRectF(right + pad * 2, (top + bottom) / 2 - px, w, px * 2)
        pill(tag, accent)
        painter.setPen(accent)
        painter.drawText(tag, QtCore.Qt.AlignmentFlag.AlignCenter, "ĐỔI")

    text = compact_verdict(verdict)
    if not text:
        return
    left, top, right, bottom = lay.verdict
    painter.setFont(font())
    width = min(painter.fontMetrics().horizontalAdvance(text) + px * 2, right - left)
    box = QtCore.QRectF((left + right - width) / 2, top, width, int(px * 2.2))
    close = verdict.action == "CHỌN" and verdict.band is not None
    pill(box, None if close else accent)
    painter.setPen(QtGui.QColor(*COMPACT_TEXT) if close else accent)
    painter.drawText(box, QtCore.Qt.AlignmentFlag.AlignCenter, text)


def _paint_full(painter, lay: Layout, slots: Sequence[SlotVM], verdict: VerdictVM,
                plans: Sequence[CardLabelVM] = (), card_borders: bool = True,
                marks: Sequence[PlanMarkVM] = ()) -> None:
    """Ve huy hieu, vien o duoc khuyen, vong nut doi, nhan ban chat, dau huong va widget ket luan."""
    from PyQt6 import QtCore, QtGui

    from . import theme

    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    bh = lay.badge_h
    reroll = verdict.action == "ĐỔI"
    accent = QtGui.QColor(theme.WARN if reroll else theme.ACCENT)

    def font(px: int, weight: QtGui.QFont.Weight = QtGui.QFont.Weight.DemiBold) -> QtGui.QFont:
        f = QtGui.QFont("Segoe UI")
        f.setPixelSize(max(9, px))
        f.setWeight(weight)
        return f

    for slot in slots:
        if slot.slot >= len(lay.cards):
            continue
        left, top, right, bottom = lay.cards[slot.slot]
        chosen = slot.recommended

        if chosen and card_borders:                  # vien o duoc khuyen
            pen = QtGui.QPen(accent, max(2, bh // 10))
            if reroll:
                pen.setStyle(QtCore.Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            pad = bh // 5
            painter.drawRoundedRect(QtCore.QRectF(left - pad, top - pad, right - left + 2 * pad,
                                                  bottom - top + 2 * pad), bh / 4, bh / 4)

        # Huy hieu: o bac + chu, can giua, sat tren o chu.
        text = badge_text(slot)
        painter.setFont(font(int(bh * 0.52)))
        text_w = painter.fontMetrics().horizontalAdvance(text)
        tier = (slot.tier or "").upper()
        shield = bh - 6 if tier else 0
        width = text_w + shield + int(bh * 0.7) + (6 if tier else 0)
        cx = (left + right) / 2
        box = QtCore.QRectF(cx - width / 2, top - bh * 1.2, width, bh)   # tren ten loi, khong che
        painter.setPen(QtGui.QPen(accent if chosen else QtGui.QColor(255, 255, 255, 46), 1.2))
        painter.setBrush(QtGui.QColor(12, 12, 16, 225))
        painter.drawRoundedRect(box, bh / 2, bh / 2)

        x = box.left() + bh * 0.35
        if tier:
            color = QtGui.QColor(theme.TIER_COLORS.get(tier, theme.TIER_COLORS[""]))
            sq = QtCore.QRectF(x - 2, box.top() + 3, shield, shield)
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(sq, 3, 3)
            painter.setPen(QtGui.QColor(10, 10, 12))
            painter.setFont(font(int(shield * 0.72), QtGui.QFont.Weight.Black))
            painter.drawText(sq, QtCore.Qt.AlignmentFlag.AlignCenter, tier)
            x += shield + 6
        painter.setFont(font(int(bh * 0.52)))
        painter.setPen(accent if chosen else QtGui.QColor(255, 255, 255, 220 if slot.score is not None else 140))
        painter.drawText(QtCore.QRectF(x, box.top(), text_w + 4, bh),
                         QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, text)

    # Nhan ban chat + dau huong: MOT hang trong khe giua the va nut doi (cung cho chip che do gon) -
    # mo ta dai cua game tran xuong duoi o chu, dat ngay duoi o chu se de len chu (anh 3-2 minh_11).
    pills_of = plan_pills(plans)
    mark_of = {m.slot: m for m in marks}
    ph = max(10, int(bh * 0.8))
    for slot_index in sorted(set(pills_of) | set(mark_of)):
        if slot_index >= len(lay.chips):
            continue
        left, top, right, bottom = lay.chips[slot_index]
        painter.setFont(font(int(ph * 0.58), QtGui.QFont.Weight.Bold))
        metrics = painter.fontMetrics()
        pills = pills_of.get(slot_index, [])
        mark = mark_of.get(slot_index)
        widths = [metrics.horizontalAdvance(label) + ph for label, _ in pills]
        parts = mark_parts(mark) if mark else []
        mark_w = sum(metrics.horizontalAdvance(t) for t, _ in parts) + ph if mark else 0
        gap = 4
        items = len(widths) + (1 if mark else 0)
        total = sum(widths) + mark_w + gap * (items - 1)
        x = (left + right) / 2 - total / 2
        y = (top + bottom) / 2 - ph / 2
        for (label, key), w in zip(pills, widths):
            rect = QtCore.QRectF(x, y, w, ph)
            radius = ph / 2

            def split(alpha: int) -> QtGui.QLinearGradient:
                """Mau huong trai -> phai; khoa ghep (Fast8/9): hai nua cat gon o giua."""
                fills = [QtGui.QColor(c) for c in theme.plan_fills(key)]
                grad = QtGui.QLinearGradient(rect.topLeft(), rect.topRight())
                for i, fill in enumerate(fills):
                    fill.setAlpha(alpha)
                    grad.setColorAt(i / len(fills), fill)
                    grad.setColorAt((i + 1) / len(fills) - (1e-3 if i + 1 < len(fills) else 0), fill)
                return grad

            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(split(235))
            painter.drawRoundedRect(rect, radius, radius)
            painter.setPen(QtGui.QColor(12, 12, 16))
            painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, label)
            x += w + gap
        if mark:
            # Dau huong (chi o Moi huong): nen toi + chu mau huong - khong lan voi chip nen dac cua nhan ban chat.
            rect = QtCore.QRectF(x, y, mark_w, ph)
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(QtGui.QColor(*COMPACT_BG))
            painter.drawRoundedRect(rect, ph / 2, ph / 2)
            tx = rect.left() + ph / 2
            for text, colors in parts:
                w = metrics.horizontalAdvance(text)
                painter.setPen(QtGui.QColor(colors[0]))
                painter.drawText(QtCore.QRectF(tx, y, w + 2, ph),
                                 QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, text)
                tx += w

    if reroll and verdict.slot is not None and verdict.slot < len(lay.rerolls):
        left, top, right, bottom = lay.rerolls[verdict.slot]
        painter.setPen(QtGui.QPen(accent, max(2, bh // 8)))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        pad = bh // 6
        painter.drawRoundedRect(QtCore.QRectF(left - pad, top - pad, right - left + 2 * pad,
                                              bottom - top + 2 * pad), bh / 4, bh / 4)
        painter.setFont(font(int(bh * 0.55), QtGui.QFont.Weight.Bold))
        painter.drawText(QtCore.QRectF(right + pad * 2, top, bh * 3, bottom - top),
                         QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft, "ĐỔI")

    if not verdict.action:
        return
    left, top, right, bottom = lay.verdict
    box = QtCore.QRectF(left, top, right - left, bottom - top)
    painter.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 40), 1))
    painter.setBrush(QtGui.QColor(255, 255, 255, 14))
    painter.drawRoundedRect(box, 8, 8)
    painter.setPen(QtCore.Qt.PenStyle.NoPen)                 # gach mau ben trai = mau hanh dong
    painter.setBrush(accent)
    painter.drawRoundedRect(QtCore.QRectF(left + 6, top + 8, 3, box.height() - 16), 1.5, 1.5)

    pad = int(box.height() * 0.16)
    inner = box.adjusted(pad + 10, pad * 0.6, -pad, -pad * 0.6)
    half = inner.height() / 2
    painter.setFont(font(int(half * 0.78), QtGui.QFont.Weight.Bold))
    painter.setPen(accent)
    head = QtCore.QRectF(inner.left(), inner.top(), inner.width(), half)
    painter.drawText(head, QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft,
                     verdict.headline)
    if verdict.delta_text:
        painter.setFont(font(int(half * 0.6), QtGui.QFont.Weight.Medium))
        painter.setPen(QtGui.QColor(255, 255, 255, 150))
        painter.drawText(head, QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignRight,
                         verdict.delta_text)

    # CHON: noi vi sao o nay dung dau. DOI: noi ly do cua chinh sach doi. Tieu de ngay tren da noi o + ten (D2).
    note = note_under_headline(verdict)
    detail = (note or verdict.edge) if reroll else (verdict.edge or note)
    if detail:
        painter.setFont(font(int(half * 0.6), QtGui.QFont.Weight.Normal))
        painter.setPen(QtGui.QColor(255, 255, 255, 190))
        line = QtCore.QRectF(inner.left(), inner.top() + half, inner.width(), half)
        elided = painter.fontMetrics().elidedText(detail, QtCore.Qt.TextElideMode.ElideRight,
                                                  int(line.width()))
        painter.drawText(line, QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft,
                         elided)
