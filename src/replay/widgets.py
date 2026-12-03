"""Widget cua vo replay: dai trang thai, dai ket luan, cot the, dai thoi gian.

Widget chi VE du lieu da dung san trong `viewmodel.py`. Khong widget nao tu tinh
diem hay tu doc man hinh - de con doi giao dien ma khong dong den phan quyet dinh.

NGU PHAP TRINH BAY hoc tu CSS that cua blitz.gg (research/260918-gamer-ui-palette):

  - Bac tier la MOT token dung o nhieu cuong do: ray doc 50%, than the nhuom 8%,
    chu nhan. Khong phai mot chu cai to mau me.
  - So KHONG to hon ten va KHONG sang hon ten. Chi so chinh duoc danh dau bang
    VI TRI va mot dai cham 6 o ben canh. Ten la thu de nhan dien, so de so sanh.
  - Lua chon nen chon = nen accent 15% + chu accent + vien 2px. Blitz khong dung
    thanh ben trai, khong ngoi sao, khong do bong.
  - So dung font dang khoang - cot so khong nhay khi doi khung.

Mau lay tu `theme.py`, khong viet hex o day.
"""

from __future__ import annotations

import re
from typing import Sequence

from PyQt6 import QtCore, QtGui, QtWidgets

from . import theme
from .bands import MATCH, Band
from .detail import DetailVM
from .icons import augment_pixmap
from .review import ChoiceVM, GameReviewVM
from .viewmodel import PlanLineVM, SlotVM, StripVM, VerdictVM

# Dung cham tron thay cho dau tick: Segoe UI khong co glyph ✓/✗, se ra o vuong.
REROLL_LABELS = {
    "available": ("● còn đổi", theme.OK),
    "used": ("○ đã đổi", theme.TEXT_MUTED),
    "unknown": ("● chưa rõ", theme.WARN),
}
DOTS = 6
DOT_HIT_PX = 9                       # bam gan cham man trong ban kinh nay = chon man do
DOT_UNKNOWN = "#6b7080"              # man chua biet dai (chua phat qua / chua co nhan)


def band_color(band: Band | None) -> str:
    """Mau cham/vien cua mot dai; chua biet thi xam."""
    return theme.BAND_COLORS[band.key] if band is not None else DOT_UNKNOWN


def _qcolor(css: str) -> QtGui.QColor:
    r, g, b, a = theme._rgb(css)
    return QtGui.QColor(int(r), int(g), int(b), int(a * 255))


def _label(text: str, *, size: int, color: str, weight: int = 400, mono: bool = False,
           wrap: bool = True, spacing: float = 0.0) -> QtWidgets.QLabel:
    lbl = QtWidgets.QLabel(text)
    family = theme.MONO if mono else theme.FONT
    lbl.setStyleSheet(
        f"color: {color}; font-size: {size}px; font-weight: {weight}; font-family: {family};"
        f" letter-spacing: {spacing}px; background: transparent;"
    )
    lbl.setWordWrap(wrap)
    return lbl


def _overline(text: str) -> QtWidgets.QLabel:
    """Nhan nhom: 11px / 600 / hoa / gian chu - nhu `.type-overline` cua Blitz."""
    lbl = _label(text.upper(), size=theme.SIZES["xs"], color=theme.TEXT_MUTED,
                 weight=600, wrap=False, spacing=1.2)
    lbl.setStyleSheet(lbl.styleSheet() + f" font-family: {theme.DISPLAY};")
    return lbl


class ElidedLabel(QtWidgets.QLabel):
    """Mot dong, cat bang "…" khi het cho - khong bao gio keo rong cot cha (de cot phai khong phai cuon ngang)."""

    def __init__(self, text: str = "", parent=None) -> None:
        super().__init__(parent)
        self._full = ""
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Preferred)
        self.setMinimumWidth(0)
        self.setText(text)

    def setText(self, text: str) -> None:                      # noqa: N802
        self._full = text
        self._fit()

    def resizeEvent(self, event) -> None:                      # noqa: N802
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        shown = self.fontMetrics().elidedText(self._full, QtCore.Qt.TextElideMode.ElideRight, max(8, self.width()))
        super().setText(shown)


class Chip(QtWidgets.QLabel):
    """Nhan nho: chu nhan viet hoa nhat + gia tri dam, nen be mat 3, bo goc."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setTextFormat(QtCore.Qt.TextFormat.RichText)

    def set_data(self, label: str, value: str, color: str = "", warn: bool = False) -> None:
        tone = theme.WARN if warn else (color or theme.TEXT)
        self.setText(
            f"<span style='color:{theme.TEXT_MUTED}; font-size:{theme.SIZES['xs']}px;"
            f" font-weight:600; letter-spacing:1px; font-family:{theme.DISPLAY_HTML}'>{label.upper()}</span>"
            f"&nbsp;&nbsp;<span style='color:{tone}; font-size:{theme.SIZES['lg']}px;"
            f" font-weight:700; font-family:{theme.DISPLAY_HTML}'>{value}</span>"
        )
        self.setStyleSheet(
            f"background: {theme.SURFACE_2}; border: 1px solid {theme.BORDER};"
            f" border-radius: 8px; padding: 4px 12px;"
        )


class StateStrip(QtWidgets.QFrame):
    """Chip stage/cap/vang/HP/chuoi + loi da cam; cau chung va canh bao gon mot dong."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("bar")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        top = QtWidgets.QHBoxLayout()
        top.setSpacing(6)
        self.chips = {k: Chip(self) for k in ("stage", "level", "gold", "hp", "streak")}
        for chip in self.chips.values():
            top.addWidget(chip)
        top.addStretch()
        self.rerolls = Chip(self)
        top.addWidget(self.rerolls)
        layout.addLayout(top)

        held = QtWidgets.QHBoxLayout()
        held.setSpacing(6)
        held.addWidget(_overline("lõi đã cầm"))
        self.held_icons = [IconTile(self, size=26) for _ in range(3)]
        for icon in self.held_icons:
            held.addWidget(icon)
        self.held_empty = _label("chưa ghi nhận", size=theme.SIZES["sm"], color=theme.TEXT_FAINT,
                                 wrap=False)
        held.addWidget(self.held_empty)
        held.addStretch()
        layout.addLayout(held)

        self.econ = _label("", size=theme.SIZES["md"], color=theme.TEXT_2)
        layout.addWidget(self.econ)
        self.warn = _label("", size=theme.SIZES["sm"], color=theme.WARN, wrap=False)
        layout.addWidget(self.warn)

    def set_data(self, strip: StripVM, status: str = "") -> None:
        unknown = set(strip.unknown) | set(strip.stale)   # ca hai to mau canh bao
        self.chips["stage"].set_data("vòng", strip.stage, theme.ACCENT, "stage" in unknown)
        self.chips["level"].set_data("cấp", f"{strip.level} · {strip.xp}", "",
                                     bool({"level", "xp"} & unknown))
        self.chips["gold"].set_data("vàng", strip.gold, theme.PLAN_COLORS["fast9"], "gold" in unknown)
        self.chips["hp"].set_data("máu", strip.hp, "", "hp" in unknown)
        self.chips["streak"].set_data("chuỗi", strip.streak, "", "streak" in unknown)
        self.rerolls.set_data("đổi thẻ", "—/3" if strip.rerolls_left is None
                              else f"{strip.rerolls_left}/3")

        for i, icon in enumerate(self.held_icons):
            api = strip.held[i] if i < len(strip.held) else ""
            icon.setVisible(bool(api))
            if api:
                icon.set_data(api, None, api_name=api)
                icon.setToolTip(api)
        self.held_empty.setVisible(not strip.held)

        lines = [strip.econ] + strip.shared
        self.econ.setText(" · ".join(x for x in lines if x))
        self.econ.setVisible(bool(self.econ.text()))
        # Canh bao gon MOT dong: cai dau tien + so con lai; du ca o tooltip.
        warnings = strip.hud_warnings + list(strip.warnings) + list(strip.sources) + ([status] if status else [])
        if warnings:
            more = f"  (+{len(warnings) - 1})" if len(warnings) > 1 else ""
            self.warn.setText(f"▲ {warnings[0]}{more}")
            self.warn.setToolTip("\n".join(warnings))
        self.warn.setVisible(bool(warnings))


def brief(text: str, limit: int = 140) -> str:
    """Cau dau cua ly do, bo phan chu thich nguon trong [...] - cho the ket luan."""
    text = re.sub(r"\s*\[[^\]]*\]", "", text or "").strip()
    first = re.split(r"(?<=[.;])\s", text, maxsplit=1)[0]
    return first if len(first) <= limit else first[:limit - 1].rstrip() + "…"


class VerdictBar(QtWidgets.QFrame):
    """The ket luan: icon lon + nhan HANH DONG + ten loi + chenh lech; dong ly do o duoi.

    Mau theo hanh dong: ngoc = CHON, vang = DOI. Nen la gradient rat nhe cua mau
    do tren be mat - noi bat ma khong phat sang.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("verdict")
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(12, 7, 14, 7)
        outer.setSpacing(12)
        self.icon = IconTile(self, size=44)
        outer.addWidget(self.icon, alignment=QtCore.Qt.AlignmentFlag.AlignTop)

        body = QtWidgets.QVBoxLayout()
        body.setSpacing(3)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(10)
        self.action = QtWidgets.QLabel()
        top.addWidget(self.action)
        self.slot = _overline("")
        top.addWidget(self.slot)
        top.addStretch()
        self.delta = _label("", size=theme.SIZES["md"], color=theme.TEXT_2, wrap=False)
        top.addWidget(self.delta)
        body.addLayout(top)
        self.headline = ElidedLabel()
        body.addWidget(self.headline)
        self.edge = ElidedLabel()
        self.edge.setStyleSheet(f"color: {theme.TEXT_2}; font-size: {theme.SIZES['sm']}px; background: transparent;")
        body.addWidget(self.edge)
        outer.addLayout(body, stretch=1)
        self.restyle()

    def restyle(self, color: str | None = None) -> None:
        c = color or theme.ACCENT
        self.setStyleSheet(
            f"QFrame#verdict {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
            f" stop:0 {theme._alpha(c, 0.16)}, stop:0.6 {theme.SURFACE_1}, stop:1 {theme.SURFACE_1});"
            f" border: 1px solid {theme._alpha(c, 0.45)}; border-radius: {theme.RADIUS}px; }}"
        )
        self.headline.setStyleSheet(
            f"color: {theme.TEXT}; font-size: {theme.SIZES['xl']}px; font-weight: 700;"
            f" font-family: {theme.DISPLAY}; background: transparent;"
        )
        self.delta.setStyleSheet(
            f"color: {c}; font-size: {theme.SIZES['md']}px; font-weight: 600;"
            f" font-family: {theme.DISPLAY}; background: {theme._alpha(c, 0.10)};"
            f" border-radius: 8px; padding: 3px 10px;"
        )

    def set_data(self, verdict: VerdictVM, api_name: str = "") -> None:
        reroll = verdict.action == "ĐỔI"
        color = theme.WARN if reroll else theme.ACCENT
        self.restyle(color)
        self.icon.setVisible(bool(api_name))
        if api_name:
            self.icon.set_data(verdict.name, None, api_name=api_name)
        self.action.setText(verdict.action or "CHỜ")
        self.action.setStyleSheet(
            f"color: #0a0d13; background: {color if verdict.action else theme.BORDER_STRONG};"
            f" border-radius: 6px; padding: 2px 10px; font-family: {theme.DISPLAY};"
            f" font-weight: 700; font-size: {theme.SIZES['sm']}px; letter-spacing: 1px;"
        )
        self.slot.setText(f"Ô {verdict.slot + 1}" if verdict.slot is not None else "")
        self.headline.setText(verdict.name or "chưa có khuyến nghị")
        self.delta.setText(verdict.delta_text)
        self.delta.setVisible(bool(verdict.delta_text))
        detail = (verdict.note or verdict.edge) if reroll else (verdict.edge or verdict.note)
        short = brief(detail)
        self.edge.setText(short)
        self.edge.setVisible(bool(short))
        self.edge.setToolTip(short)
        # Ban day du (ca chu thich nguon) o tooltip: gon tren man, khong giau.
        self.setToolTip("\n\n".join(x for x in (verdict.note, verdict.edge) if x))


class ScoreBar(QtWidgets.QWidget):
    """Thanh diem lien, bo tron - de do bang mat hon 6 cham."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(6)
        self._value = 0.0
        self._color = theme.TEXT_2

    def set_data(self, value: float | None, color: str) -> None:
        self._value = max(0.0, min(1.0, value or 0.0))
        self._color = color
        self.update()

    def paintEvent(self, _event) -> None:                    # noqa: N802
        if self.width() <= 0:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor(theme.SURFACE_3))
        painter.drawRoundedRect(QtCore.QRectF(0, 0, self.width(), self.height()), 3, 3)
        painter.setBrush(QtGui.QColor(self._color))
        painter.drawRoundedRect(QtCore.QRectF(0, 0, self.width() * self._value, self.height()), 3, 3)


class DotScale(QtWidgets.QWidget):
    """Dải 6 chấm cạnh con số — cách Blitz đánh dấu chỉ số chính mà không phóng to nó."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(4)
        self.setMinimumWidth(DOTS * 8)
        self._value = 0.0
        self._color = theme.TEXT_2

    def set_data(self, value: float | None, color: str) -> None:
        self._value = max(0.0, min(1.0, value or 0.0))
        self._color = color
        self.update()

    def paintEvent(self, _event) -> None:                    # noqa: N802
        if self.width() <= 0 or self.height() <= 0:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        gap = 2
        width = max(2.0, (self.width() - gap * (DOTS - 1)) / DOTS)
        lit = round(self._value * DOTS)
        for i in range(DOTS):
            rect = QtCore.QRectF(i * (width + gap), 0, width, self.height())
            painter.setBrush(QtGui.QColor(self._color) if i < lit else QtGui.QColor(theme.SURFACE_3))
            painter.drawRoundedRect(rect, 1, 1)


class IconTile(QtWidgets.QWidget):
    """Icon loi that (CDragon) trong khung bo goc, vien theo do hiem, khien bac o goc.

    Thieu icon thi ve chu cai dau - khong bao gio de o trong. Khien bac la mau
    huy hieu cua Blitz: chu cai tren nen mau bac, day nhon.
    """

    SIZE = 44

    def __init__(self, parent=None, size: int = SIZE) -> None:
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self._letter = "?"
        self._ring = self._ring2 = theme.BORDER
        self._pixmap: QtGui.QPixmap | None = None
        self._tier = ""

    def set_data(self, name: str, rarity: int | None, api_name: str = "", tier: str = "") -> None:
        self._letter = (name or "?").strip()[:1].upper()
        _, self._ring, self._ring2 = theme.rarity_style(rarity)
        self._pixmap = augment_pixmap(api_name)
        self._tier = (tier or "").upper()
        self.update()

    def paintEvent(self, _event) -> None:                    # noqa: N802
        if self.width() <= 2 or self.height() <= 2:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QtGui.QPainter.RenderHint.SmoothPixmapTransform)
        n = self._size
        box = QtCore.QRectF(1, 1, n - 2, n - 2)
        radius = max(4.0, n * 0.16)

        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor("#0b0c0f"))
        painter.drawRoundedRect(box, radius, radius)
        if self._pixmap is not None:
            clip = QtGui.QPainterPath()
            clip.addRoundedRect(box, radius, radius)
            painter.save()
            painter.setClipPath(clip)
            inset = box.adjusted(n * 0.06, n * 0.06, -n * 0.06, -n * 0.06)
            painter.drawPixmap(inset.toRect(), self._pixmap)
            painter.restore()
        else:
            painter.setPen(_qcolor(theme.TEXT_2))
            font = painter.font()
            font.setPixelSize(max(10, int(n * 0.38)))
            font.setWeight(QtGui.QFont.Weight.DemiBold)
            painter.setFont(font)
            painter.drawText(box, QtCore.Qt.AlignmentFlag.AlignCenter, self._letter)

        gradient = QtGui.QLinearGradient(box.left(), box.top(), box.right(), box.bottom())
        gradient.setColorAt(0, QtGui.QColor(self._ring))
        gradient.setColorAt(1, QtGui.QColor(self._ring2))
        painter.setPen(QtGui.QPen(QtGui.QBrush(gradient), 1.5))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(box, radius, radius)

        if self._tier and n >= 36:
            self._paint_shield(painter, n)

    def _paint_shield(self, painter: QtGui.QPainter, n: int) -> None:
        w, h = n * 0.36, n * 0.42
        x, y = n - w - 1, n - h - 1
        path = QtGui.QPainterPath()
        path.moveTo(x, y)
        path.lineTo(x + w, y)
        path.lineTo(x + w, y + h * 0.62)
        path.lineTo(x + w / 2, y + h)
        path.lineTo(x, y + h * 0.62)
        path.closeSubpath()
        painter.setPen(QtGui.QPen(QtGui.QColor("#0b0c0f"), 1.5))
        painter.setBrush(QtGui.QColor(theme.tier_style(self._tier).text))
        painter.drawPath(path)
        painter.setPen(QtGui.QColor("#0b0c0f"))
        font = painter.font()
        font.setPixelSize(max(9, int(h * 0.6)))
        font.setWeight(QtGui.QFont.Weight.Black)
        painter.setFont(font)
        painter.drawText(QtCore.QRectF(x, y, w, h * 0.8), QtCore.Qt.AlignmentFlag.AlignCenter, self._tier)


class TierRail(QtWidgets.QWidget):
    """Ray dọc màu bậc tier ở mép trái cột — token tier ở cường độ 50%."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedWidth(5)
        self._color = theme.TIER_COLORS[""]

    def set_tier(self, tier: str) -> None:
        self._color = theme.tier_style(tier).text
        self.update()

    def paintEvent(self, _event) -> None:                    # noqa: N802
        if self.height() <= 6:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        color = QtGui.QColor(self._color)
        color.setAlphaF(theme.TIER_RAIL)
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(QtCore.QRectF(0, 0, 4, self.height()), 2, 2)


class SlotColumn(QtWidgets.QFrame):
    """Một ô trên màn chọn lõi. Thứ tự cột = thứ tự ô trong game."""

    MAX_REASONS = 2

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("card")
        self.setMinimumWidth(200)
        self._vm: SlotVM | None = None
        self._tier: theme.TierStyle | None = None
        self._picked_css = ""                 # mau dai cua the da chon; "" = khong phai the da chon
        self._build()

    def _build(self) -> None:
        body = QtWidgets.QVBoxLayout(self)
        body.setContentsMargins(14, 14, 14, 12)
        body.setSpacing(8)

        head = QtWidgets.QHBoxLayout()
        head.setSpacing(10)
        self.icon = IconTile(self, size=56)
        head.addWidget(self.icon, alignment=QtCore.Qt.AlignmentFlag.AlignTop)
        side = QtWidgets.QVBoxLayout()
        side.setSpacing(4)
        self.slot_label = _overline("ô 1")
        side.addWidget(self.slot_label)
        self.rank = QtWidgets.QLabel()
        side.addWidget(self.rank, alignment=QtCore.Qt.AlignmentFlag.AlignLeft)
        # Nhan "Bạn chọn" / "Gợi ý" (P3): chu + dau, mau khong dung mot minh.
        self.tags = [QtWidgets.QLabel(self) for _ in range(2)]
        for tag in self.tags:
            tag.setVisible(False)
            side.addWidget(tag, alignment=QtCore.Qt.AlignmentFlag.AlignLeft)
        side.addStretch()
        head.addLayout(side, stretch=1)
        body.addLayout(head)

        self.name = _label("", size=theme.SIZES["lg"], color=theme.TEXT, weight=700)
        body.addWidget(self.name)

        metric = QtWidgets.QHBoxLayout()
        metric.setSpacing(8)
        self.score = _label("", size=theme.SIZES["md"], color=theme.TEXT, weight=700, wrap=False)
        metric.addWidget(self.score)
        self.bar = ScoreBar(self)
        metric.addWidget(self.bar, stretch=1, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        self.tier = _label("", size=theme.SIZES["xs"], color=theme.TEXT_MUTED, weight=700, wrap=False)
        metric.addWidget(self.tier)
        body.addLayout(metric)

        self.reasons = _label("", size=theme.SIZES["sm"], color=theme.TEXT_2)
        body.addWidget(self.reasons, stretch=1)
        self.footer = _label("", size=theme.SIZES["sm"], color=theme.TEXT_MUTED, weight=500, wrap=False)
        body.addWidget(self.footer)

    def set_marks(self, suggested: bool, picked: ChoiceVM | None) -> None:
        """Gan nhan Gợi ý / Bạn chọn. `picked` la ChoiceVM neu the nay la the nguoi choi chon."""
        marks: list[tuple[str, str]] = []
        self._picked_css = ""
        if picked is not None:
            band = picked.band
            css = theme.BAND_COLORS.get(band.key, theme.TEXT_2) if band else theme.TEXT_2
            marks.append((f"{band.mark} Bạn chọn" if band else "Bạn chọn", css))
            self._picked_css = css
        if suggested:
            marks.append(("Gợi ý", theme.ACCENT))
        for tag, (text, css) in zip(self.tags, marks + [("", "")] * (len(self.tags) - len(marks))):
            tag.setVisible(bool(text))
            tag.setText(text)
            tag.setStyleSheet(
                f"color: {css}; background: {theme._alpha(css, 0.12) if css.startswith('#') else 'transparent'};"
                f" border: 1px solid {css}; border-radius: 9px; padding: 1px 8px;"
                f" font-size: {theme.SIZES['xs']}px; font-weight: 700; font-family: {theme.DISPLAY};"
            )
        if self._vm is not None and self._tier is not None:
            self._paint_frame(self._vm, self._tier)

    def set_data(self, vm: SlotVM) -> None:
        tier = theme.tier_style(vm.tier)
        self._vm, self._tier = vm, tier
        self.slot_label.setText(f"Ô {vm.slot + 1}")
        rank_color = theme.ACCENT if vm.recommended else theme.TEXT_2
        self.rank.setText(f"#{vm.rank}" if vm.rank else "—")
        self.rank.setStyleSheet(
            f"color: {rank_color}; font-family: {theme.DISPLAY}; font-weight: 700;"
            f" font-size: {theme.SIZES['xl']}px; background: transparent;"
        )
        self.name.setText(vm.name)
        self.name.setStyleSheet(
            f"color: {theme.ACCENT if vm.recommended else theme.TEXT}; font-weight: 700;"
            f" font-size: {theme.SIZES['lg']}px; font-family: {theme.DISPLAY}; background: transparent;"
        )
        self.icon.set_data(vm.name, vm.rarity, api_name=vm.api_name, tier=vm.tier)
        self.tier.setText(f"BẬC {vm.tier}" if vm.tier else "CHƯA XẾP")
        self.tier.setStyleSheet(
            f"color: {tier.text}; font-size: {theme.SIZES['xs']}px; font-weight: 700;"
            f" letter-spacing: 1px; font-family: {theme.DISPLAY}; background: transparent;"
        )
        self.score.setText(vm.score_text)
        self.score.setStyleSheet(
            f"color: {theme.TEXT}; font-family: {theme.DISPLAY}; font-weight: 700;"
            f" font-size: {theme.SIZES['md']}px; background: transparent;"
        )
        self.bar.set_data(vm.score, theme.ACCENT if vm.recommended else tier.text)

        notes = list(vm.reasons)
        if vm.ambiguous:
            notes.append("không phân biệt được với lõi cùng tên")
        if vm.low_confidence:
            notes.append("đọc tên chưa chắc chắn")
        if vm.unread:
            notes = [vm.raw_text or "chưa đọc được thẻ này"]
        shown = notes[:self.MAX_REASONS]
        self.reasons.setText("\n".join(f"• {r}" for r in shown))
        # Ly do bi cat van doc duoc o tooltip - khong giau.
        self.reasons.setToolTip("\n".join(f"• {r}" for r in notes) if len(notes) > len(shown) else "")
        self.reasons.setStyleSheet(
            f"color: {theme.WARN if vm.unread else theme.TEXT_2}; background: transparent;"
            f" font-size: {theme.SIZES['sm']}px; font-family: {theme.FONT}; line-height: 140%;"
        )

        text, color = REROLL_LABELS[vm.reroll]
        self.footer.setText(text)
        self.footer.setStyleSheet(
            f"color: {color}; font-size: {theme.SIZES['sm']}px; font-weight: 600;"
            f" font-family: {theme.DISPLAY}; background: transparent;"
        )
        self._paint_frame(vm, tier)

    def _paint_frame(self, vm: SlotVM, tier: theme.TierStyle) -> None:
        # Than the: gradient rat nhe mau bac tu tren xuong; o duoc khuyen: vien ngoc 2px.
        top = theme._alpha(tier.text, 0.10) if vm.tier else theme.SURFACE_2
        border, width, style = theme.BORDER, 1, "solid"
        if vm.recommended:
            top = theme._alpha(theme.ACCENT, 0.16)
            border, width = theme.ACCENT, 2
        elif vm.unread:
            border, style = theme.WARN, "dashed"
        if self._picked_css and not vm.recommended:       # the nguoi choi chon: net dut mau dai
            border, width, style = self._picked_css, 2, "dashed"
        self.setStyleSheet(
            f"QFrame#card {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {top},"
            f" stop:0.45 {theme.SURFACE_1}, stop:1 {theme.SURFACE_1});"
            f" border: {width}px {style} {border}; border-radius: {theme.RADIUS}px; }}"
        )


class SlotRow(SlotColumn):
    """Cung du lieu va nhan voi `SlotColumn`, xep NGANG: ba the chong doc vua cot phai 1300 px, khong phai cuon."""

    MAX_REASONS = 1

    def _build(self) -> None:
        self.setMinimumWidth(0)
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(10, 5, 12, 5)
        outer.setSpacing(10)
        self.icon = IconTile(self, size=44)
        outer.addWidget(self.icon, alignment=QtCore.Qt.AlignmentFlag.AlignTop)

        col = QtWidgets.QVBoxLayout()
        col.setSpacing(3)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(6)
        self.slot_label = _overline("ô 1")
        top.addWidget(self.slot_label)
        self.tags = [QtWidgets.QLabel(self) for _ in range(2)]
        for tag in self.tags:
            tag.setVisible(False)
            top.addWidget(tag)
        top.addStretch()
        self.rank = QtWidgets.QLabel()
        top.addWidget(self.rank)
        self.tier = _label("", size=theme.SIZES["xs"], color=theme.TEXT_MUTED, weight=700, wrap=False)
        top.addWidget(self.tier)
        col.addLayout(top)

        self.name = _label("", size=theme.SIZES["lg"], color=theme.TEXT, weight=700, wrap=False)
        metric = QtWidgets.QHBoxLayout()
        metric.setSpacing(8)
        metric.addWidget(self.name, stretch=1)
        self.score = _label("", size=theme.SIZES["md"], color=theme.TEXT, weight=700, wrap=False)
        metric.addWidget(self.score)
        self.bar = ScoreBar(self)
        self.bar.setFixedWidth(60)
        metric.addWidget(self.bar, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        col.addLayout(metric)

        self.reasons = ElidedLabel()                       # ly do: o tooltip cua ca dong (de du cho, khong cuon)
        self.reasons.setVisible(False)
        self.footer = _label("", size=theme.SIZES["sm"], color=theme.TEXT_MUTED, weight=500, wrap=False)
        self.footer.setVisible(False)                      # trang thai nut doi da co tren video va o dong ket luan
        outer.addLayout(col, stretch=1)

    def set_data(self, vm: SlotVM) -> None:
        super().set_data(vm)
        self.setToolTip(chr(10).join(f"• {r}" for r in vm.reasons))


class PlanRow(QtWidgets.QFrame):
    """Mot dong gon: chip token huong (mau co dinh) · icon · "Ô n · ten loi" · cai gia. Chi tiet o tooltip."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("planrow")
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(8, 5, 8, 5)
        row.setSpacing(8)
        # Moi huong mot vien rieng: dong da gop nhieu huong van doc ro tung cai.
        self.chips = [QtWidgets.QLabel(self) for _ in range(4)]
        for chip in self.chips:
            row.addWidget(chip)
        self.icon = IconTile(self, size=26)
        row.addWidget(self.icon)
        self.name = ElidedLabel()
        row.addWidget(self.name, stretch=1)
        self.cost = _label("", size=theme.SIZES["xs"], color=theme.TEXT_2, weight=600, wrap=False)
        self.cost.setTextFormat(QtCore.Qt.TextFormat.RichText)
        row.addWidget(self.cost)
        self.warn = _label("▲", size=theme.SIZES["sm"], color=theme.WARN, wrap=False)
        row.addWidget(self.warn)

    def set_data(self, vm: PlanLineVM) -> None:
        labels = [part.strip() for part in vm.label.split("/")]
        for i, chip in enumerate(self.chips):
            visible = i < len(labels)
            chip.setVisible(visible)
            if not visible:
                continue
            key = vm.plans[i] if i < len(vm.plans) else ""
            color = theme.plan_color(key)
            chip.setText(vm.tokens[i] if i < len(vm.tokens) and vm.tokens[i] else labels[i])
            chip.setToolTip(labels[i])
            chip.setStyleSheet(
                f"color: {color}; background: {theme._alpha(color, 0.12)};"
                f" border: 1px solid {theme._alpha(color, 0.45)}; border-radius: 9px;"
                f" padding: 1px 8px; font-size: {theme.SIZES['sm']}px; font-weight: 700;"
                f" font-family: {theme.DISPLAY};"
            )
        self.icon.set_data(vm.name, None, api_name=vm.api_name)
        where = f"Ô {vm.slot + 1} · " if vm.slot is not None else ""
        self.name.setText(f"{where}{vm.name}")
        self.name.setStyleSheet(
            f"color: {theme.TEXT}; font-size: {theme.SIZES['base']}px; font-weight: 700;"
            f" font-family: {theme.DISPLAY}; background: transparent;"
        )
        pill = {"eco": ("KINH TẾ", theme.PLAN_COLORS["fast9"]),
                "combat": ("COMBAT", theme.PLAN_COLORS["fast8"])}.get(vm.kind)
        backup = "dự phòng" if vm.secondary else ""
        self.cost.setText(
            f"<span style='color:{pill[1]}; letter-spacing:0.6px'>{pill[0]}</span>" if pill else backup)
        tip = [", ".join(labels)]
        if vm.cost:
            tip.append(vm.cost)
        tip.extend(f"▲ {w}" for w in vm.warnings)
        self.setToolTip("\n".join(tip))
        self.warn.setVisible(bool(vm.warnings))
        lead = theme.plan_color(vm.plans[0] if vm.plans else "")
        self.setStyleSheet(
            f"QFrame#planrow {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
            f" stop:0 {theme._alpha(lead, 0.10)}, stop:0.5 {theme.SURFACE_2}, stop:1 {theme.SURFACE_2});"
            f" border: 1px solid {theme.BORDER}; border-radius: 8px; }}"
        )
        # Dong phu mo hon dong chinh: van doc duoc nhung khong tranh voi hang 1.
        if vm.secondary:
            effect = QtWidgets.QGraphicsOpacityEffect(self)
            effect.setOpacity(0.55)
            self.setGraphicsEffect(effect)
        else:
            self.setGraphicsEffect(None)


class PlanPanel(QtWidgets.QFrame):
    """Theo huong di: moi dong mot huong (da gop huong cung loi). An khi khong co."""

    MAX_ROWS = 4

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("bar")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(5)
        head = QtWidgets.QHBoxLayout()
        head.addWidget(_overline("theo hướng đi"))
        head.addStretch()
        head.addWidget(_label("chọn dòng hợp hướng của bạn", size=theme.SIZES["sm"],
                              color=theme.TEXT_MUTED, wrap=False))
        layout.addLayout(head)
        self.rows = [PlanRow(self) for _ in range(self.MAX_ROWS)]
        for row in self.rows:
            layout.addWidget(row)
        self.set_data([])

    def set_data(self, lines: Sequence[PlanLineVM]) -> None:
        for i, row in enumerate(self.rows):
            if i < len(lines):
                row.set_data(lines[i])
            row.setVisible(i < len(lines))
        self.setVisible(bool(lines))


class Timeline(QtWidgets.QWidget):
    """Dải thời gian: ● vòng chọn lõi, ▲ lần reroll, ▍vị trí đang xem."""

    seek = QtCore.pyqtSignal(float)
    round_clicked = QtCore.pyqtSignal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(30)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.duration = 1.0
        self.position = 0.0
        self.rounds: list[float] = []
        self.rerolls: list[float] = []
        self.bands: list[Band | None] = []

    def set_data(self, duration: float, rounds: Sequence[float], rerolls: Sequence[float]) -> None:
        self.duration = max(1.0, duration)
        self.rounds, self.rerolls = list(rounds), list(rerolls)
        self.bands = [None] * len(self.rounds)
        self.update()

    def set_bands(self, bands: Sequence[Band | None]) -> None:
        """Dai cua tung man (cung thu tu `rounds`); None = chua biet -> cham xam."""
        self.bands = list(bands)[:len(self.rounds)]
        self.bands += [None] * (len(self.rounds) - len(self.bands))
        self.update()

    def dot_colors(self) -> list[str]:
        return [band_color(b) for b in self.bands]

    def set_position(self, t: float) -> None:
        self.position = t
        self.update()

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:   # noqa: N802
        x = event.position().x()
        near = [(abs(self._x(t) - x), i) for i, t in enumerate(self.rounds)]
        if near and min(near)[0] <= DOT_HIT_PX:             # bam trung cham man: nhay toi man do
            self.round_clicked.emit(min(near)[1])
            return
        self.seek.emit(max(0.0, x / max(1, self.width()) * self.duration))

    def paintEvent(self, _event) -> None:                    # noqa: N802
        if self.width() <= 0 or self.height() <= 0:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        mid = self.height() / 2

        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor(theme.SURFACE_3))
        painter.drawRoundedRect(QtCore.QRectF(0, mid - 2, self.width(), 4), 2, 2)

        # Vach vi tri ve TRUOC cac cham: cham man nam tren vach, khong bi vach che mot nua.
        x = self._x(self.position)
        painter.setBrush(_qcolor(theme.TEXT))       # TEXT la chuoi rgba(): QColor(str) khong doc duoc -> den tren nen toi
        painter.drawRoundedRect(QtCore.QRectF(x - 1, mid - 9, 2, 18), 1, 1)

        for t in self.rerolls:
            self._marker(painter, t, _qcolor(theme.TEXT_MUTED), triangle=True)
        for t, css in zip(self.rounds, self.dot_colors()):
            # chua biet dai: vong rong, de khong lan voi xam cua "Sat nut" (hinh + mau)
            self._marker(painter, t, _qcolor(css), triangle=False, hollow=css == DOT_UNKNOWN)

    def _x(self, t: float) -> float:
        return max(0.0, min(1.0, t / self.duration)) * self.width()

    def _marker(self, painter: QtGui.QPainter, t: float, color: QtGui.QColor, *, triangle: bool,
                hollow: bool = False) -> None:
        x, mid = self._x(t), self.height() / 2
        painter.save()
        if hollow:
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            painter.setPen(QtGui.QPen(color, 1.5))
        else:
            painter.setBrush(color)
        if triangle:
            path = QtGui.QPainterPath()
            path.moveTo(x, mid - 7)
            path.lineTo(x - 4, mid - 1)
            path.lineTo(x + 4, mid - 1)
            path.closeSubpath()
            painter.drawPath(path)
        else:
            painter.drawEllipse(QtCore.QPointF(x, mid), 4.5, 4.5)
        painter.restore()


def _plain(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


class ChoiceBubble(QtWidgets.QLabel):
    """Mot dong "Bạn chọn ô 2 · gợi ý ô 1 · −0,04 · Lệch (F8)" - to mau theo dai, kem dau."""

    IDLE = "Chưa tới màn chọn lõi — bấm N để nhảy tới màn kế"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWordWrap(True)
        self.setMinimumHeight(44)
        self.set_choice(None)

    def set_choice(self, choice: ChoiceVM | None, idle: str = IDLE) -> None:
        band = choice.band if choice is not None else None
        css = theme.BAND_COLORS[band.key] if band is not None else theme.BORDER_STRONG
        text = idle if choice is None else choice.line
        if band is not None and band is not MATCH:         # dong "Khop" da tu co dau ✓
            text = f"{band.mark} {text}"
        self.setText(text)
        tint = theme._alpha(css, 0.14) if css.startswith("#") else theme.SURFACE_2
        self.setStyleSheet(
            f"color: {theme.TEXT}; font-family: {theme.DISPLAY}; font-weight: 600;"
            f" font-size: {theme.SIZES['base']}px; padding: 8px 12px;"
            f" background: {tint};"
            f" border: 1px solid {theme.BORDER}; border-left: 5px solid {css};"
            f" border-radius: {theme.RADIUS}px;"
        )


class DetailPanel(QtWidgets.QScrollArea):
    """Tab Chi tiết điểm: mỗi thẻ `gốc + Δ hướng = tổng`, câu giải thích, dòng dự phòng hướng khác."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.label = QtWidgets.QLabel()
        self.label.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self.label.setWordWrap(True)
        self.label.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop | QtCore.Qt.AlignmentFlag.AlignLeft)
        self.label.setContentsMargins(4, 4, 8, 4)
        self.setWidget(self.label)
        self.set_detail(None, None)

    def set_detail(self, detail: DetailVM | None, choice: ChoiceVM | None) -> None:
        self.detail = detail
        if detail is None or not detail.rows:
            self.label.setText(f"<span style='color:{theme.TEXT_MUTED}'>Chưa có màn chọn lõi nào để giải thích.</span>")
            return
        planned = detail.plan_key is not None
        head = f"Xếp hạng theo hướng {detail.plan_tag}" if planned else "Xếp hạng chung (chưa khai báo hướng)"
        out = [f"<div style='color:{theme.TEXT_2}; font-size:{theme.SIZES['sm']}px'>{head}</div>"]
        for row in detail.rows:
            tags = []
            if choice is not None and row.slot == choice.suggested_slot:
                tags.append(f"<span style='color:{theme.ACCENT}'>Gợi ý</span>")
            if choice is not None and row.slot == choice.picked_slot:
                band = choice.band
                css = theme.BAND_COLORS[band.key] if band else theme.TEXT_2
                tags.append(f"<span style='color:{css}'>{band.mark + ' ' if band else ''}Bạn chọn</span>")
            cells = [("gốc", row.base)]
            if planned:
                cells.append((f"<span style='font-family:{theme.DISPLAY_HTML}'>Δ</span> hướng {detail.plan_tag}", row.plan))
                if row.off_damage or abs(row.core) >= 0.005:
                    cells.append(("chấp lõi" if row.off_damage else "lõi", row.core))
            if abs(row.other) >= 0.005:
                cells.append(("khác", row.other))
            muted = f"color:{theme.TEXT_MUTED}"
            head = lambda text: f"<td style='{muted}; font-size:{theme.SIZES['xs']}px'>{text}</td>"   # noqa: E731
            op = lambda text: f"<td style='{muted}; padding:0 6px'>{text}</td>"                        # noqa: E731
            heads = "".join(("<td></td>" if i else "") + head(h) for i, (h, _) in enumerate(cells))
            vals = "".join(
                (op("−" if v < 0 and round(v, 2) != 0 else "+") if i else "")
                + f"<td style='font-size:{theme.SIZES['lg']}px; font-weight:600'>{_plain(abs(v) if i else v)}</td>"
                for i, (_, v) in enumerate(cells))
            out.append(
                f"<div style='margin-top:10px; font-weight:700'>Ô {row.slot + 1} · {row.name}"
                f" &nbsp;{' '.join(tags)}</div>"
                f"<table cellspacing='0'><tr>{heads}<td></td>{head('tổng')}</tr>"
                f"<tr>{vals}{op('=')}<td style='font-size:{theme.SIZES['xl']}px; font-weight:700'>"
                f"{_plain(row.total)}</td></tr></table>"
            )
        if detail.sentence:
            out.append(f"<div style='margin-top:12px; color:{theme.TEXT_2}'>{detail.sentence}</div>")
        if detail.borrowed:
            out.append(f"<div style='margin-top:8px; color:{theme.TEXT_MUTED}'>{detail.borrowed}</div>")
        self.label.setText("".join(out))


class ReviewPanel(QtWidgets.QWidget):
    """Tab Toàn ván: tóm tắt "Khớp 2/3", mỗi màn lệch là một dòng bấm được, nút phân tích cả ván."""

    jump = QtCore.pyqtSignal(float)          # giay trong video cua man duoc bam
    analyze = QtCore.pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(8)
        self.summary = _label("", size=theme.SIZES["xl"], color=theme.TEXT, weight=700, wrap=False)
        layout.addWidget(self.summary)
        self.note = _label("", size=theme.SIZES["sm"], color=theme.TEXT_MUTED)
        layout.addWidget(self.note)
        self.rows = QtWidgets.QListWidget()
        self.rows.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.rows.setStyleSheet(
            f"QListWidget {{ background: {theme.SURFACE_1}; border: 1px solid {theme.BORDER};"
            f" border-radius: {theme.RADIUS}px; }}"
            f"QListWidget::item {{ padding: 7px 10px; }}"
            f"QListWidget::item:hover {{ background: {theme.SURFACE_3}; }}"
        )
        self.rows.itemClicked.connect(
            lambda item: self.jump.emit(float(item.data(QtCore.Qt.ItemDataRole.UserRole))))
        layout.addWidget(self.rows, stretch=1)
        bar = QtWidgets.QHBoxLayout()
        self.btn_analyze = QtWidgets.QPushButton("Phân tích cả ván")
        self.btn_analyze.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.btn_analyze.clicked.connect(self.analyze.emit)
        bar.addWidget(self.btn_analyze)
        self.progress = _label("", size=theme.SIZES["sm"], color=theme.TEXT_2, wrap=False)
        bar.addWidget(self.progress, stretch=1)
        layout.addLayout(bar)
        self.set_review(GameReviewVM())

    def set_review(self, review: GameReviewVM) -> None:
        self.summary.setText(review.summary)
        mismatches = review.mismatches
        self.rows.clear()
        for stage, t, choice in mismatches:
            item = QtWidgets.QListWidgetItem(f"{choice.band.mark} {stage} · {choice.line}")
            item.setData(QtCore.Qt.ItemDataRole.UserRole, t)
            item.setToolTip("Bấm để nhảy tới màn này")
            self.rows.addItem(item)
        if review.judged and not mismatches:
            self.note.setText("Không có màn nào lệch.")
        elif mismatches:
            self.note.setText("Các màn lệch (bấm một dòng để nhảy tới màn đó):")
        else:
            self.note.setText("Phát qua các màn chọn lõi hoặc bấm “Phân tích cả ván” để có kết quả.")
