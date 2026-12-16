"""Widget cua vo replay: dai trang thai, hang the, dai thoi gian, nut icon.

Widget chi VE du lieu da dung san trong `viewmodel.py`. Khong widget nao tu tinh
diem hay tu doc man hinh - de con doi giao dien ma khong dong den phan quyet dinh.

NGU PHAP TRINH BAY hoc tu CSS that cua blitz.gg (local_docs/research/260918-gamer-ui-palette):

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

import html
import re
import textwrap
from typing import Sequence

from PyQt6 import QtCore, QtGui, QtWidgets

from . import theme
from .bands import MATCH, Band
from .detail import DetailVM
from .icons import augment_pixmap
from .review import ChoiceVM, GameReviewVM
from .theme import C
from .viewmodel import PANEL_NAMES, PLAN_CHOICES, PlanLineVM, SlotVM, StripVM, VerdictVM

# Dung cham tron thay cho dau tick: Segoe UI khong co glyph ✓/✗, se ra o vuong.
# (nhan, khoa mau): mau doc o luc ve theo theme, khong luu hex.
REROLL_LABELS = {
    "available": ("● còn đổi", "ok"),
    "used": ("○ đã đổi", "muted"),
    "unknown": ("● chưa rõ", "warn"),
}
DOTS = 6
DOT_HIT_PX = 9                       # bam gan cham man trong ban kinh nay = chon man do
DOT_UNKNOWN = theme.DOT_UNKNOWN      # man chua biet dai (chua phat qua / chua co nhan)
BULLET_WIDTH = 72                    # ly do: moi y mot dong, <= ~75 ky tu (visual-polish L7)
NBSP_SUB = r"\1" + chr(0xA0) + r"\2"
_qcolor = theme.qcolor


def band_color(band: Band | None) -> str:
    """Mau cham/vien cua mot dai theo theme; chua biet thi xam."""
    return theme.band_ink(band.key) if band is not None else DOT_UNKNOWN


def nb(text: str) -> str:
    """Khong cho ngat dong giua "ô" va so ("ô 1" khong bi tach thanh "ô" / "1")."""
    return re.sub(r"(?<!\w)([Ôô]) (\d)", NBSP_SUB, text)


def _tint(css: str, alpha: float, fallback: str) -> str:
    """Nen nhat cua mot mau (#hex); mau rgba (xam 'sat nut') thi dung nen phu."""
    return theme._alpha(css, alpha) if css.startswith("#") else fallback


def set_role(widget: QtWidgets.QWidget, role: str) -> None:
    """Gan `role` cho QSS; doi property sau khi da polish thi phai unpolish/polish lai."""
    if widget.property("role") == role:
        return
    widget.setProperty("role", role)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)


def _label(text: str, role: str = "body", *, wrap: bool = True) -> QtWidgets.QLabel:
    lbl = QtWidgets.QLabel(text)
    lbl.setProperty("role", role)
    lbl.setWordWrap(wrap)
    return lbl


def _overline(text: str) -> QtWidgets.QLabel:
    """Nhan nhom: 12px / 600 / hoa / gian chu (role overline)."""
    return _label(text.upper(), "overline", wrap=False)


def bullets(items: Sequence[str], limit: int = 4) -> str:
    """Rich text: moi y mot gach dau dong, xuong dong o ~72 ky tu, line-height 150%."""
    lines = []
    for item in list(items)[:limit]:
        wrapped = textwrap.wrap(item, BULLET_WIDTH) or [""]
        lines.append("• " + html.escape(wrapped[0]) + "".join(
            "<br>&nbsp;&nbsp;" + html.escape(w) for w in wrapped[1:]))
    return "<div style='line-height:116%'>" + "<br>".join(nb(x) for x in lines) + "</div>"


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


class TwoLineLabel(QtWidgets.QLabel):
    """Toi da hai dong, dong hai cat bang "…" (ban day du o tooltip); khong keo rong cot cha."""

    LINES = 2

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._full = ""
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Ignored, QtWidgets.QSizePolicy.Policy.Fixed)
        self.setMinimumWidth(0)

    def set_full(self, text: str) -> None:
        self._full = text
        self.setToolTip(text)
        self._fit()

    def resizeEvent(self, event) -> None:                      # noqa: N802
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        metrics, width = self.fontMetrics(), max(40, self.width())
        lines: list[str] = []
        current = ""
        for word in self._full.split(" "):
            trial = f"{current} {word}" if current else word
            if current and metrics.horizontalAdvance(trial) > width:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        if len(lines) > self.LINES:
            rest = " ".join(lines[self.LINES - 1:])
            lines = [*lines[:self.LINES - 1], metrics.elidedText(rest, QtCore.Qt.TextElideMode.ElideRight, width)]
        super().setText("\n".join(lines))
        height = max(1, len(lines)) * metrics.lineSpacing() + 2
        if self.height() != height:
            self.setFixedHeight(height)


def glyph_icon(kind: str, color: str, size: int = 16) -> QtGui.QIcon:
    """Icon ve tay (Segoe UI thieu glyph ⏮ ⏭ ⋯): play | pause | prev | next | more | chev_right | chev_down."""
    scale = 2
    pix = QtGui.QPixmap(size * scale, size * scale)
    pix.setDevicePixelRatio(scale)
    pix.fill(QtCore.Qt.GlobalColor.transparent)
    painter = QtGui.QPainter(pix)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    col, s = _qcolor(color), float(size)
    soft = QtGui.QPen(col, s * 0.08)
    soft.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
    painter.setPen(soft)
    painter.setBrush(col)

    def poly(*pts: tuple[float, float]) -> None:
        painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x * s, y * s) for x, y in pts]))

    def bar(x: float, w: float) -> None:
        painter.drawRoundedRect(QtCore.QRectF(x * s, 0.18 * s, w * s, 0.64 * s), s * 0.05, s * 0.05)

    if kind == "play":
        poly((0.30, 0.16), (0.30, 0.84), (0.84, 0.5))
    elif kind == "pause":
        bar(0.24, 0.18)
        bar(0.58, 0.18)
    elif kind == "prev":
        bar(0.16, 0.12)
        poly((0.84, 0.18), (0.84, 0.82), (0.34, 0.5))
    elif kind == "next":
        bar(0.72, 0.12)
        poly((0.16, 0.18), (0.16, 0.82), (0.66, 0.5))
    elif kind == "more":
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        for x in (0.2, 0.5, 0.8):
            painter.drawEllipse(QtCore.QPointF(x * s, 0.5 * s), s * 0.085, s * 0.085)
    else:                                                            # chev_right | chev_down
        line = QtGui.QPen(col, s * 0.12)
        line.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        line.setJoinStyle(QtCore.Qt.PenJoinStyle.RoundJoin)
        painter.setPen(line)
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        pts = ((0.36, 0.2), (0.66, 0.5), (0.36, 0.8)) if kind == "chev_right" else ((0.2, 0.36), (0.5, 0.66), (0.8, 0.36))
        path = QtGui.QPainterPath(QtCore.QPointF(pts[0][0] * s, pts[0][1] * s))
        for x, y in pts[1:]:
            path.lineTo(x * s, y * s)
        painter.drawPath(path)
    painter.end()
    return QtGui.QIcon(pix)


class IconButton(QtWidgets.QPushButton):
    """Nut chi co icon ve tay, mau lay theo token (`ink` = ten token) nen doi theo theme qua `restyle()`."""

    def __init__(self, kind: str, tip: str, *, ink: str = "TEXT", size: int = 16, width: int = 40, parent=None) -> None:
        super().__init__(parent)
        self._kind, self._ink = kind, ink
        self.setProperty("role", "icon")
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.setFixedWidth(width)
        self.setIconSize(QtCore.QSize(size, size))
        self.setToolTip(tip)
        self.setAccessibleName(tip)
        self.restyle()

    def set_kind(self, kind: str) -> None:
        self._kind = kind
        self.restyle()

    def restyle(self) -> None:
        self.setIcon(glyph_icon(self._kind, str(getattr(C, self._ink)), self.iconSize().width()))


class KeyButton(QtWidgets.QPushButton):
    """Nut chinh co mot chip phim nho ben phai chu ("Tiếp" + N); chip ve luc paint nen theo theme."""

    CHIP_W, CHIP_H, PAD = 20, 18, 12

    def __init__(self, text: str, key: str, parent=None) -> None:
        super().__init__(text, parent)
        self._key = key
        self.setStyleSheet(f"padding: 0 {self.PAD + self.CHIP_W + 8}px 0 {self.PAD}px;")

    def paintEvent(self, event) -> None:                    # noqa: N802
        super().paintEvent(event)
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        text_w = self.fontMetrics().horizontalAdvance(self.text())
        centre = self.PAD + (self.width() - 2 * self.PAD - self.CHIP_W - 8) / 2
        rect = QtCore.QRectF(centre + text_w / 2 + 8, (self.height() - self.CHIP_H) / 2, self.CHIP_W, self.CHIP_H)
        ink = _qcolor(C.ON_ACCENT if self.property("role") == "primary" else C.TEXT_2)
        edge = QtGui.QColor(ink)
        edge.setAlphaF(0.7)
        painter.setPen(QtGui.QPen(edge, 1))
        painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect, 5, 5)
        font = painter.font()
        font.setPixelSize(theme.TYPE["caption"])
        font.setWeight(QtGui.QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(ink)
        painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, self._key)


class CollapsibleSection(QtWidgets.QWidget):
    """Tieu de bam duoc (chevron + ten) va phan than co the thu gon; mac dinh dong."""

    toggled = QtCore.pyqtSignal(bool)

    def __init__(self, title: str, body: QtWidgets.QWidget, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("plain")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.header = QtWidgets.QPushButton(title)
        self.header.setProperty("role", "section")
        self.header.setCheckable(True)
        self.header.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.header.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.header.setIconSize(QtCore.QSize(14, 14))
        self.header.toggled.connect(self._on_toggled)
        layout.addWidget(self.header)
        self.body = body
        layout.addWidget(body)
        body.setVisible(False)
        self.restyle()

    @property
    def is_open(self) -> bool:
        return self.header.isChecked()

    def set_open(self, value: bool) -> None:
        self.header.setChecked(value)

    def _on_toggled(self, value: bool) -> None:
        self.body.setVisible(value)
        self.restyle()
        self.toggled.emit(value)

    def restyle(self) -> None:
        self.header.setIcon(glyph_icon("chev_down" if self.is_open else "chev_right", C.TEXT_2, 14))


class Chip(QtWidgets.QLabel):
    """Nhan nho: nhan viet hoa nhat + gia tri dam. `tone`: '' | 'accent' | 'gold'; mau doc theo theme."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("chip")
        self.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self._last: tuple[str, str, str, bool] | None = None

    def set_data(self, label: str, value: str, tone: str = "", warn: bool = False) -> None:
        self._last = (label, value, tone, warn)
        color = (C.WARN_INK if warn else
                 C.ACCENT_INK if tone == "accent" else
                 theme.ink(theme.PLAN_COLORS["fast9"]) if tone == "gold" else C.TEXT)
        self.setText(
            f"<span style='color:{C.TEXT_2}; font-size:{theme.TYPE['caption']}px;"
            f" font-weight:600; letter-spacing:1px; font-family:{theme.DISPLAY_HTML}'>{label.upper()}</span>"
            f"&nbsp;&nbsp;<span style='color:{color}; font-size:{theme.TYPE['title']}px;"
            f" font-weight:600; font-family:{theme.DISPLAY_HTML}'>{value}</span>"
        )

    def restyle(self) -> None:
        if self._last is not None:
            self.set_data(*self._last)


class StateStrip(QtWidgets.QFrame):
    """Chip vong/cap/vang/mau/chuoi + loi da cam + ly do (moi y mot dong) + canh bao."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("bar")
        self._last: tuple[StripVM, str] | None = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        top = QtWidgets.QHBoxLayout()
        top.setSpacing(8)
        self.chips = {k: Chip(self) for k in ("stage", "level", "gold", "hp", "streak")}
        for chip in self.chips.values():
            top.addWidget(chip)
        top.addStretch()
        self.rerolls = Chip(self)
        top.addWidget(self.rerolls)
        layout.addLayout(top)

        held = QtWidgets.QHBoxLayout()
        held.setSpacing(8)
        held.addWidget(_overline("lõi đã cầm"))
        self.held_icons = [IconTile(self, size=28) for _ in range(3)]
        for icon in self.held_icons:
            held.addWidget(icon)
        self.held_empty = _label("chưa ghi nhận", "hint", wrap=False)
        held.addWidget(self.held_empty)
        held.addStretch()
        layout.addLayout(held)

        self.econ = QtWidgets.QLabel()
        self.econ.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self.econ.setProperty("role", "secondary")
        layout.addWidget(self.econ)
        self.warn = _label("", "warn", wrap=False)
        layout.addWidget(self.warn)

    def set_data(self, strip: StripVM, status: str = "") -> None:
        self._last = (strip, status)
        unknown = set(strip.unknown) | set(strip.stale)   # ca hai to mau canh bao
        self.chips["stage"].set_data("vòng", strip.stage, "accent", "stage" in unknown)
        self.chips["level"].set_data("cấp", f"{strip.level} · {strip.xp}", "",
                                     bool({"level", "xp"} & unknown))
        self.chips["gold"].set_data("vàng", strip.gold, "gold", "gold" in unknown)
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

        # Ly do duoi video: moi y mot gach dau dong (tach theo " · "), toi da 4 y; du ca o tooltip.
        items: list[str] = []
        for text in [strip.econ, *strip.shared]:
            items.extend(part.strip() for part in (text or "").split(" · ") if part.strip())
        self.econ.setText(bullets(items) if items else "")
        self.econ.setToolTip("\n".join(f"• {x}" for x in items) if len(items) > 4 else "")
        self.econ.setVisible(bool(items))
        # Canh bao gon MOT dong: cai dau tien + so con lai; du ca o tooltip.
        warnings = strip.hud_warnings + list(strip.warnings) + list(strip.sources) + ([status] if status else [])
        if warnings:
            more = f"  (+{len(warnings) - 1})" if len(warnings) > 1 else ""
            self.warn.setText(f"▲ {warnings[0]}{more}")
            self.warn.setToolTip("\n".join(warnings))
        self.warn.setVisible(bool(warnings))

    def restyle(self) -> None:
        for chip in (*self.chips.values(), self.rerolls):
            chip.restyle()
        for icon in self.held_icons:
            icon.update()


def brief(text: str, limit: int = 140) -> str:
    """Cau dau cua ly do, bo phan chu thich nguon trong [...] - cho dong goi y."""
    text = re.sub(r"\s*\[[^\]]*\]", "", text or "").strip()
    first = re.split(r"(?<=[.;])\s", text, maxsplit=1)[0]
    return first if len(first) <= limit else first[:limit - 1].rstrip() + "…"


def suggestion_extra(verdict: VerdictVM) -> tuple[str, str]:
    """(ly do, chenh lech) cho hang goi y: "hơn rõ lõi đứng sau" khi CHON, "ĐỔI · đổi có lợi" khi DOI (chu, khong so)."""
    reroll = verdict.action == "ĐỔI"
    reason = nb(brief((verdict.note or verdict.edge) if reroll else (verdict.edge or verdict.note), 110))
    if verdict.delta is None:
        return reason, ""
    if reroll:
        return reason, "ĐỔI · " + verdict.delta_text.replace(".", ",")
    text = verdict.delta_text
    return reason, (f"{text} với lõi đứng sau" if text == "sát nút" else f"{text} lõi đứng sau")


class ScoreBar(QtWidgets.QWidget):
    """Thanh diem lien, bo tron - de do bang mat hon 6 cham."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(6)
        self._value = 0.0
        self._color = C.TEXT_2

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
        painter.setBrush(_qcolor(C.SURFACE_3))
        painter.drawRoundedRect(QtCore.QRectF(0, 0, self.width(), self.height()), 3, 3)
        painter.setBrush(_qcolor(self._color))
        painter.drawRoundedRect(QtCore.QRectF(0, 0, self.width() * self._value, self.height()), 3, 3)


class DotScale(QtWidgets.QWidget):
    """Dải 6 chấm cạnh con số — cách Blitz đánh dấu chỉ số chính mà không phóng to nó."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(4)
        self.setMinimumWidth(DOTS * 8)
        self._value = 0.0
        self._color = C.TEXT_2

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
            painter.setBrush(_qcolor(self._color) if i < lit else _qcolor(C.SURFACE_3))
            painter.drawRoundedRect(rect, 1, 1)


class IconTile(QtWidgets.QWidget):
    """Icon loi that (CDragon) trong khung bo goc, vien theo do hiem, khien bac o goc.

    Thieu icon thi ve chu cai dau - khong bao gio de o trong. Nen tile luon toi (nhu overlay tren
    video) o moi theme nen mau o day la bang mau toi co dinh cua `theme`.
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
        self._marks: list[tuple[str, str]] = []
        self._marks_in: tuple[bool, ChoiceVM | None] = (False, None)
        self._build()

    def _build(self) -> None:
        body = QtWidgets.QVBoxLayout(self)
        body.setContentsMargins(12, 12, 12, 12)
        body.setSpacing(8)

        head = QtWidgets.QHBoxLayout()
        head.setSpacing(12)
        self.icon = IconTile(self, size=56)
        head.addWidget(self.icon, alignment=QtCore.Qt.AlignmentFlag.AlignTop)
        side = QtWidgets.QVBoxLayout()
        side.setSpacing(4)
        self.slot_label = _overline("ô 1")
        side.addWidget(self.slot_label)
        self.rank = _label("", "display", wrap=False)
        side.addWidget(self.rank, alignment=QtCore.Qt.AlignmentFlag.AlignLeft)
        # Nhan "Bạn chọn" / "Gợi ý" (P3): chu + dau, mau khong dung mot minh.
        self.tags = [QtWidgets.QLabel(self) for _ in range(2)]
        for tag in self.tags:
            tag.setVisible(False)
            side.addWidget(tag, alignment=QtCore.Qt.AlignmentFlag.AlignLeft)
        side.addStretch()
        head.addLayout(side, stretch=1)
        body.addLayout(head)

        self.name = _label("", "title")
        body.addWidget(self.name)

        metric = QtWidgets.QHBoxLayout()
        metric.setSpacing(8)
        self.score = _label("", "strong", wrap=False)
        metric.addWidget(self.score)
        self.bar = ScoreBar(self)
        metric.addWidget(self.bar, stretch=1, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        self.tier = _label("", "overline", wrap=False)
        metric.addWidget(self.tier)
        body.addLayout(metric)

        self.reasons = QtWidgets.QLabel()
        self.reasons.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self.reasons.setWordWrap(True)
        body.addWidget(self.reasons, stretch=1)
        self.footer = _label("", "caption", wrap=False)
        body.addWidget(self.footer)

    def set_marks(self, suggested: bool, picked: ChoiceVM | None) -> None:
        """Gan nhan Gợi ý / Bạn chọn. `picked` la ChoiceVM neu the nay la the nguoi choi chon."""
        self._marks_in = (suggested, picked)
        marks: list[tuple[str, str]] = []
        self._picked_css = ""
        if picked is not None:
            band = picked.band
            css = theme.band_ink(band.key) if band else C.TEXT_2
            marks.append((f"{band.mark} Bạn chọn" if band else "Bạn chọn", css))
            self._picked_css = css
        if suggested:
            marks.append(("Gợi ý", C.ACCENT_INK))
        self._marks = marks
        self._style_tags()
        if self._vm is not None and self._tier is not None:
            self._paint_frame(self._vm, self._tier)

    def _style_tags(self) -> None:
        for tag, (text, css) in zip(self.tags, self._marks + [("", "")] * (len(self.tags) - len(self._marks))):
            tag.setVisible(bool(text))
            tag.setText(text)
            # Chu TEXT (doc duoc tren nen nhat); mau dai o vien + dau (≈ ! !!) di kem chu.
            tag.setStyleSheet(
                f"color: {C.TEXT}; background: {_tint(css, 0.12, 'transparent')};"
                f" border: 1px solid {css or 'transparent'}; border-radius: 10px; padding: 1px 8px;"
                f" font-size: {theme.TYPE['caption']}px; font-weight: 600; font-family: {theme.DISPLAY};"
            )

    def set_data(self, vm: SlotVM) -> None:
        tier = theme.tier_style(vm.tier)
        self._vm, self._tier = vm, tier
        self.slot_label.setText(nb(f"Ô {vm.slot + 1}"))
        self.rank.setText(f"#{vm.rank}" if vm.rank else "—")
        self.rank.setStyleSheet(f"color: {C.ACCENT_INK if vm.recommended else C.TEXT_2};")
        self.name.setText(vm.name)
        self.name.setStyleSheet(f"color: {C.ACCENT_INK if vm.recommended else C.TEXT};")
        self.icon.set_data(vm.name, vm.rarity, api_name=vm.api_name, tier=vm.tier)
        self.tier.setText(f"BẬC {vm.tier}" if vm.tier else "CHƯA XẾP")
        tier_color = theme.tier_ink(vm.tier)
        self.tier.setStyleSheet(f"color: {tier_color};")
        self.score.setText(vm.score_text.replace(".", ","))
        self.bar.set_data(vm.score, C.ACCENT_INK if vm.recommended else tier_color)

        notes = list(vm.reasons)
        if vm.ambiguous:
            notes.append("không phân biệt được với lõi cùng tên")
        if vm.low_confidence:
            notes.append("đọc tên chưa chắc chắn")
        if vm.unread:
            notes = [vm.raw_text or "chưa đọc được thẻ này"]
        shown = notes[:self.MAX_REASONS]
        self.reasons.setText(self._reasons_markup(shown))
        # Ly do bi cat van doc duoc o tooltip - khong giau.
        self.reasons.setToolTip("\n".join(f"• {r}" for r in notes) if len(notes) > len(shown) else "")
        self.reasons.setStyleSheet(f"color: {C.WARN_INK if vm.unread else C.TEXT_2};"
                                   f" font-size: {theme.TYPE['caption']}px;")

        text, key = REROLL_LABELS[vm.reroll]
        self.footer.setText(text)
        self.footer.setStyleSheet(
            f"color: {dict(ok=C.OK_INK, muted=C.TEXT_2, warn=C.WARN_INK)[key]}; font-weight: 600;")
        self._paint_frame(vm, tier)

    def _reasons_markup(self, shown: list[str]) -> str:
        return bullets(shown, self.MAX_REASONS)

    def restyle(self) -> None:
        """Doi theme: ve lai tu du lieu da luu (mau dai / nhan doc lai theo theme moi)."""
        if self._vm is not None:
            self.set_data(self._vm)
            self.set_marks(*self._marks_in)

    def _paint_frame(self, vm: SlotVM, tier: theme.TierStyle) -> None:
        # Than the: gradient rat nhe mau bac tu tren xuong; o duoc khuyen: vien ngoc 2px.
        tier_line = theme.tier_ink(vm.tier)
        top = theme._alpha(tier_line, 0.10) if vm.tier else C.SURFACE_2
        border, width, style = C.BORDER, 1, "solid"
        if vm.recommended:
            top = theme._alpha(C.ACCENT_INK, 0.16)
            border, width = C.ACCENT_INK, 2
        elif vm.unread:
            border, style = C.WARN_INK, "dashed"
        if self._picked_css and not vm.recommended:       # the nguoi choi chon: net dut mau dai
            border, width, style = self._picked_css, 2, "dashed"
        self.setStyleSheet(
            f"QFrame#card {{ background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {top},"
            f" stop:0.45 {C.SURFACE_1}, stop:1 {C.SURFACE_1});"
            f" border: {width}px {style} {border}; border-radius: {theme.RADIUS}px; }}"
        )


class SlotRow(SlotColumn):
    """Cung du lieu va nhan voi `SlotColumn`, xep NGANG: ba the chong doc vua cot phai 1300 px, khong phai cuon."""

    MAX_REASONS = 1

    def _build(self) -> None:
        self.setMinimumWidth(0)
        outer = QtWidgets.QHBoxLayout(self)
        outer.setContentsMargins(8, 8, 12, 8)
        outer.setSpacing(12)
        self.icon = IconTile(self, size=44)
        outer.addWidget(self.icon, alignment=QtCore.Qt.AlignmentFlag.AlignTop)

        col = QtWidgets.QVBoxLayout()
        col.setSpacing(4)
        top = QtWidgets.QHBoxLayout()
        top.setSpacing(8)
        self.slot_label = _overline("ô 1")
        top.addWidget(self.slot_label)
        self.tags = [QtWidgets.QLabel(self) for _ in range(2)]
        for tag in self.tags:
            tag.setVisible(False)
            top.addWidget(tag)
        top.addStretch()
        self.rank = _label("", "title", wrap=False)
        top.addWidget(self.rank)
        self.tier = _label("", "overline", wrap=False)
        top.addWidget(self.tier)
        col.addLayout(top)

        self.name = _label("", "title", wrap=False)
        metric = QtWidgets.QHBoxLayout()
        metric.setSpacing(8)
        metric.addWidget(self.name, stretch=1)
        self.score = _label("", "strong", wrap=False)
        metric.addWidget(self.score)
        self.bar = ScoreBar(self)
        self.bar.setFixedWidth(60)
        metric.addWidget(self.bar, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        col.addLayout(metric)

        self.reasons = ElidedLabel()                       # ly do: o tooltip cua ca dong (de du cho, khong cuon)
        self.reasons.setVisible(False)
        self.footer = _label("", "caption", wrap=False)
        self.footer.setVisible(False)                      # trang thai nut doi da co tren video va o dong ket luan
        self.extra_reason = TwoLineLabel()                 # chi hang goi y: ly do 2 dong + chenh lech so voi the ke
        self.extra_reason.setProperty("role", "caption")
        self.extra_reason.setVisible(False)
        col.addWidget(self.extra_reason)
        self.extra_delta = _label("", "strong", wrap=False)
        self.extra_delta.setVisible(False)
        col.addWidget(self.extra_delta)
        self._extra = ("", "")
        outer.addLayout(col, stretch=1)

    def set_extra(self, reason: str, delta: str) -> None:
        """Hang the duoc goi y mo rong: ly do toi da 2 dong va "hơn rõ lõi đứng sau". Rong = thu lai."""
        self._extra = (reason, delta)
        self.extra_reason.set_full(reason)
        self.extra_reason.setVisible(bool(reason))
        self.extra_delta.setText(delta)
        self.extra_delta.setVisible(bool(delta))
        self.extra_delta.setStyleSheet(f"color: {C.ACCENT_INK};")

    def restyle(self) -> None:
        super().restyle()
        self.set_extra(*self._extra)

    def _reasons_markup(self, shown: list[str]) -> str:
        # `reasons` cua dong la ElidedLabel (an): chi nhan chu thuong - HTML bi cat giua the lam Qt sap.
        return chr(10).join(f"• {r}" for r in shown)

    def set_data(self, vm: SlotVM) -> None:
        super().set_data(vm)
        self.setToolTip(chr(10).join(f"• {r}" for r in vm.reasons))


class PlanRow(QtWidgets.QFrame):
    """Mot dong gon: chip token huong (nen Wong, chu den) · icon · "Ô n · ten loi" · cai gia. Chi tiet o tooltip."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("planrow")
        self._last: PlanLineVM | None = None
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        row.setSpacing(8)
        # Moi huong mot chip rieng: dong da gop nhieu huong van doc ro tung cai.
        self.chips = [QtWidgets.QLabel(self) for _ in range(3)]   # F9 / F8 / R
        for chip in self.chips:
            row.addWidget(chip)
        self.icon = IconTile(self, size=28)
        row.addWidget(self.icon)
        self.name = ElidedLabel()
        self.name.setProperty("role", "strong")
        row.addWidget(self.name, stretch=1)
        self.cost = _label("", "caption", wrap=False)
        self.cost.setTextFormat(QtCore.Qt.TextFormat.RichText)
        row.addWidget(self.cost, alignment=QtCore.Qt.AlignmentFlag.AlignVCenter)
        self.warn = _label("▲", "warn", wrap=False)
        row.addWidget(self.warn)

    def set_data(self, vm: PlanLineVM) -> None:
        self._last = vm
        labels = [part.strip() for part in vm.label.split("/")]
        for i, chip in enumerate(self.chips):
            visible = i < len(labels)
            chip.setVisible(visible)
            if not visible:
                continue
            key = vm.plans[i] if i < len(vm.plans) else ""
            token = vm.tokens[i] if i < len(vm.tokens) and vm.tokens[i] else labels[i]
            chip.setText(PANEL_NAMES.get(key, token))
            chip.setToolTip(labels[i])
            # Chip: nen Wong co dinh + chu den (>= 4,5:1) o ca hai theme.
            chip.setStyleSheet(
                f"color: {theme.CHIP_TEXT}; background: {theme.plan_color(key)}; border: none;"
                f" border-radius: 10px; padding: 1px 8px; font-size: {theme.TYPE['caption']}px;"
                f" font-weight: 600; font-family: {theme.DISPLAY};"
            )
        self.icon.set_data(vm.name, None, api_name=vm.api_name)
        where = f"Ô {vm.slot + 1} · " if vm.slot is not None else ""
        self.name.setText(nb(f"{where}{vm.name}"))
        # Loai loi: vien xam trung tinh - mau Wong danh rieng cho huong (chip ben trai), khong muon lai.
        pill = {"eco": "KINH TẾ", "combat": "COMBAT"}.get(vm.kind)
        self.cost.setVisible(bool(pill))
        self.cost.setText(f"<span style='font-weight:600; letter-spacing:0.6px'>{pill}</span>" if pill else "")
        self.cost.setStyleSheet(
            f"color: {C.TEXT_2}; border: 1px solid {C.TEXT_MUTED}; border-radius: 6px; padding: 1px 6px;")
        tip = [", ".join(labels)]
        if vm.cost:
            tip.append(vm.cost)
        tip.extend(f"▲ {w}" for w in vm.warnings)
        self.setToolTip("\n".join(tip))
        self.warn.setVisible(bool(vm.warnings))
        lead = theme.plan_color(vm.plans[0] if vm.plans else "")
        self.setStyleSheet(
            f"QFrame#planrow {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
            f" stop:0 {theme._alpha(lead, 0.14)}, stop:0.5 {C.SURFACE_2}, stop:1 {C.SURFACE_2});"
            f" border: 1px solid {C.BORDER}; border-radius: 8px; }}"
        )

    def restyle(self) -> None:
        if self._last is not None:
            self.set_data(self._last)


class PlanPanel(QtWidgets.QFrame):
    """Theo huong di: moi dong mot huong (da gop huong cung loi). An khi khong co."""

    MAX_ROWS = 4

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("bar")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        head = QtWidgets.QHBoxLayout()
        head.addWidget(_overline("theo hướng đi"))
        head.addStretch()
        head.addWidget(_label("chọn dòng hợp hướng của bạn", "hint", wrap=False))
        layout.addLayout(head)
        self.rows = [PlanRow(self) for _ in range(self.MAX_ROWS)]
        for row in self.rows:
            layout.addWidget(row)
        self._lines: list[PlanLineVM] = []
        self._folded = False
        self.set_data([])

    def set_data(self, lines: Sequence[PlanLineVM]) -> None:
        for i, row in enumerate(self.rows):
            if i < len(lines):
                row.set_data(lines[i])
            row.setVisible(i < len(lines))
        self._lines = list(lines)
        self.setVisible(bool(lines) and not self._folded)

    def set_folded(self, folded: bool) -> None:
        """An khoi trang de nhuong cho Chi tiet diem khi mo (Chi tiet da ghi lai xep hang theo huong)."""
        self._folded = folded
        self.setVisible(bool(self._lines) and not folded)

    def restyle(self) -> None:
        for row in self.rows:
            row.restyle()


class Timeline(QtWidgets.QWidget):
    """Thanh tua duy nhat duoi video: vach tien do, ● man chon loi (mau theo dai), ▲ lan doi, ▍vi tri dang xem.

    Keo / bam nen = tua; bam trung cham man = nhay toi man do.
    """

    seek = QtCore.pyqtSignal(float)
    round_clicked = QtCore.pyqtSignal(int)
    HEIGHT = 32

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(self.HEIGHT)
        self.setMinimumWidth(160)
        self.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.duration = 1.0
        self.position = 0.0
        self.rounds: list[float] = []
        self.rerolls: list[float] = []
        self.bands: list[Band | None] = []
        self.labels: list[str] = []
        self._dragging = False

    def set_data(self, duration: float, rounds: Sequence[float], rerolls: Sequence[float],
                 labels: Sequence[str] = ()) -> None:
        self.duration = max(1.0, duration)
        self.rounds, self.rerolls = list(rounds), list(rerolls)
        self.labels = list(labels)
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

    def _near_dot(self, x: float) -> int | None:
        near = [(abs(self._x(t) - x), i) for i, t in enumerate(self.rounds)]
        return min(near)[1] if near and min(near)[0] <= DOT_HIT_PX else None

    def tip_at(self, x: float) -> str:
        """Ten man (+ dai neu da biet) o cham gan `x`; rong neu khong trung cham nao."""
        i = self._near_dot(x)
        if i is None:
            return ""
        name = f"Màn {self.labels[i]}" if i < len(self.labels) else f"Màn {i + 1}"
        band = self.bands[i] if i < len(self.bands) else None
        return f"{name} · {band.label}" if band is not None else name

    def event(self, event: QtCore.QEvent) -> bool:
        if event.type() == QtCore.QEvent.Type.ToolTip:
            text = self.tip_at(event.pos().x())
            if text:
                QtWidgets.QToolTip.showText(event.globalPos(), text, self)
            else:
                QtWidgets.QToolTip.hideText()
            return True
        return super().event(event)

    def _seek_at(self, x: float) -> None:
        self.seek.emit(max(0.0, min(1.0, x / max(1, self.width()))) * self.duration)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:   # noqa: N802
        x = event.position().x()
        dot = self._near_dot(x)
        if dot is not None:                                  # bam trung cham man: nhay toi man do
            self.round_clicked.emit(dot)
            return
        self._dragging = True
        self._seek_at(x)

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:    # noqa: N802
        if self._dragging:
            self._seek_at(event.position().x())

    def mouseReleaseEvent(self, _event) -> None:                   # noqa: N802
        self._dragging = False

    def paintEvent(self, _event) -> None:                    # noqa: N802
        if self.width() <= 0 or self.height() <= 0:
            return
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        mid = self.height() / 2
        x = self._x(self.position)

        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(_qcolor(C.SURFACE_3))
        painter.drawRoundedRect(QtCore.QRectF(0, mid - 3, self.width(), 6), 3, 3)
        painter.setBrush(_qcolor(C.PROGRESS))                # phan da xem: xam trung tinh de cham dai khong chim
        painter.drawRoundedRect(QtCore.QRectF(0, mid - 3, max(0.0, x), 6), 3, 3)

        # Vach vi tri ve TRUOC cac cham: cham man nam tren vach, khong bi vach che mot nua.
        painter.setBrush(_qcolor(C.TEXT))        # TEXT la chuoi rgba(): QColor(str) khong doc duoc
        painter.setPen(QtGui.QPen(_qcolor(C.SURFACE_1), 1))                 # vien tach vach khoi phan da xem
        painter.drawRoundedRect(QtCore.QRectF(x - 1.5, mid - 11, 3, 22), 1.5, 1.5)

        for t in self.rerolls:
            self._marker(painter, t, _qcolor(C.TEXT_MUTED), triangle=True)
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
            painter.setBrush(_qcolor(C.SURFACE_1))
            painter.setPen(QtGui.QPen(color, 2))
        else:
            painter.setBrush(color)
            painter.setPen(QtGui.QPen(_qcolor(C.SURFACE_1), 2))        # vien 2 px tach cham khoi vach / phan da xem
        if triangle:
            path = QtGui.QPainterPath()
            path.moveTo(x, mid - 8)
            path.lineTo(x - 4, mid - 2)
            path.lineTo(x + 4, mid - 2)
            path.closeSubpath()
            painter.drawPath(path)
        else:
            painter.drawEllipse(QtCore.QPointF(x, mid), 5.5, 5.5)
        painter.restore()


def _plain(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


class ChoiceBubble(QtWidgets.QLabel):
    """Ket luan: "Bạn chọn ô 2 · gợi ý ô 1 · Lệch (Fast 8)" - 16px/600, nen nhat theo dai, kem dau, <= 2 dong."""

    IDLE = "Chưa tới màn chọn lõi — bấm N để nhảy tới màn kế"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWordWrap(True)
        self.setMinimumHeight(56)
        self._last: tuple[ChoiceVM | None, str] = (None, self.IDLE)
        self.set_choice(None)

    def set_choice(self, choice: ChoiceVM | None, idle: str = IDLE) -> None:
        self._last = (choice, idle)
        band = choice.band if choice is not None else None
        css = theme.band_ink(band.key) if band is not None else C.BORDER_STRONG
        text = idle if choice is None else choice.line
        if band is not None and band is not MATCH:         # dong "Khop" da tu co dau ✓
            text = f"{band.mark} {text}"
        self.setText(nb(text))
        tint = _tint(css, 0.16, C.SURFACE_3)
        self.setStyleSheet(
            f"color: {C.TEXT}; font-family: {theme.DISPLAY}; font-weight: 600;"
            f" font-size: {theme.TYPE['title']}px; padding: 8px 12px;"
            f" background: {tint};"
            f" border: 1px solid {C.BORDER}; border-left: 5px solid {css};"
            f" border-radius: {theme.RADIUS}px;"
        )

    def restyle(self) -> None:
        self.set_choice(*self._last)


class DetailPanel(QtWidgets.QFrame):
    """Mục Chi tiết điểm (thu gọn trong tab Màn này): mỗi thẻ `gốc + Δ hướng = tổng`, câu giải thích, dòng dự phòng hướng khác."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("bar")
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        self.label = QtWidgets.QLabel()
        self.label.setTextFormat(QtCore.Qt.TextFormat.RichText)
        self.label.setWordWrap(True)
        self.label.setAlignment(QtCore.Qt.AlignmentFlag.AlignTop | QtCore.Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.label)
        self.detail: DetailVM | None = None
        self._choice: ChoiceVM | None = None
        self.set_detail(None, None)

    def restyle(self) -> None:
        self.set_detail(self.detail, self._choice)

    def set_detail(self, detail: DetailVM | None, choice: ChoiceVM | None) -> None:
        self.detail, self._choice = detail, choice
        if detail is None or not detail.rows:
            self.label.setText(f"<span style='color:{C.TEXT_2}'>Chưa có màn chọn lõi nào để giải thích.</span>")
            return
        cap, big, total = theme.TYPE["caption"], theme.TYPE["title"], theme.TYPE["display"]
        planned = detail.plan_key is not None
        head = f"Xếp hạng theo hướng {detail.plan_tag}" if planned else "Xếp hạng chung (chưa khai báo hướng)"
        out = [f"<div style='color:{C.TEXT_2}; font-size:{cap}px'>{head}</div>"]
        for row in detail.rows:
            tags = []
            if choice is not None and row.slot == choice.suggested_slot:
                tags.append(f"<span style='color:{C.ACCENT_INK}'>Gợi ý</span>")
            if choice is not None and row.slot == choice.picked_slot:
                band = choice.band
                css = theme.band_ink(band.key) if band else C.TEXT_2
                tags.append(f"<span style='color:{css}'>{band.mark + ' ' if band else ''}Bạn chọn</span>")
            cells = [("gốc", row.base)]
            if planned:
                cells.append((f"<span style='font-family:{theme.DISPLAY_HTML}'>Δ</span> hướng {detail.plan_tag}", row.plan))
                if row.off_damage or abs(row.core) >= 0.005:
                    cells.append(("chấp lõi" if row.off_damage else "lõi", row.core))
            if abs(row.off_plan) >= 0.005:
                cells.append(("lệch hướng lõi", row.off_plan))
            if abs(row.other) >= 0.005:
                cells.append(("khác", row.other))
            muted = f"color:{C.TEXT_2}"
            nbsp = chr(0xA0)
            cap_of = lambda text: f"<span style='{muted}; font-size:{cap}px'>{text.replace(' ', nbsp)}</span>"   # noqa: E731
            parts = []
            for i, (h, v) in enumerate(cells):             # mot dong: "goc 0,56 + Δ huong 0,05 = tong 0,61", tu xuong dong khi hep
                if i:
                    parts.append(f"<span style='{muted}'> {'−' if v < 0 and round(v, 2) != 0 else '+'} </span>")
                parts.append(f"{cap_of(h)}{nbsp}<span style='font-size:{big}px; font-weight:600'>{_plain(abs(v) if i else v)}</span>")
            parts.append(f"<span style='{muted}'> = </span>{cap_of('tổng')}{nbsp}"
                         f"<span style='font-size:{big}px; font-weight:600'>{_plain(row.total)}</span>")
            out.append(
                f"<div style='margin-top:8px; font-weight:600'>{nb(f'Ô {row.slot + 1}')} · {row.name}"
                f" &nbsp;{' '.join(tags)}</div><div>{''.join(parts)}</div>"
            )
        if detail.sentence:
            out.append(f"<div style='margin-top:8px; color:{C.TEXT_2}; line-height:116%'>{detail.sentence}</div>")
        if detail.borrowed:
            out.append(f"<div style='margin-top:8px; color:{C.TEXT_2}; line-height:116%'>{nb(detail.borrowed)}</div>")
        self.label.setText("".join(out))


class ReviewPanel(QtWidgets.QWidget):
    """Tab Toàn ván: tóm tắt "Khớp 2/3", mỗi màn lệch là một dòng bấm được, nút phân tích cả ván."""

    jump = QtCore.pyqtSignal(float)          # giay trong video cua man duoc bam
    analyze = QtCore.pyqtSignal()
    MAX_VISIBLE_ROWS = 8

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.summary = _label("", "display", wrap=False)
        layout.addWidget(self.summary)
        self.note = _label("", "secondary")
        layout.addWidget(self.note)
        self.rows = QtWidgets.QListWidget()
        self.rows.setObjectName("reviewlist")
        self.rows.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.rows.itemClicked.connect(
            lambda item: self.jump.emit(float(item.data(QtCore.Qt.ItemDataRole.UserRole))))
        layout.addWidget(self.rows)
        bar = QtWidgets.QHBoxLayout()
        bar.setSpacing(8)
        self.btn_analyze = QtWidgets.QPushButton("Phân tích cả ván")
        self.btn_analyze.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        self.btn_analyze.clicked.connect(self.analyze.emit)
        bar.addWidget(self.btn_analyze)
        self.progress = _label("", "caption", wrap=False)
        bar.addWidget(self.progress, stretch=1)
        layout.addLayout(bar)
        layout.addStretch(1)
        self.set_review(GameReviewVM())

    def set_review(self, review: GameReviewVM) -> None:
        self.summary.setText(review.summary)
        mismatches = review.mismatches
        self.rows.clear()
        for stage, t, choice in mismatches:
            item = QtWidgets.QListWidgetItem(nb(f"{choice.band.mark} {stage} · {choice.line}"))
            item.setData(QtCore.Qt.ItemDataRole.UserRole, t)
            item.setToolTip("Bấm để nhảy tới màn này")
            self.rows.addItem(item)
        # Danh sach co chieu cao theo so dong - khong co o trong cao co dinh (L6).
        n = self.rows.count()
        self.rows.setVisible(n > 0)
        if n:
            self.rows.setFixedHeight(min(n, self.MAX_VISIBLE_ROWS) * self.rows.sizeHintForRow(0)
                                     + 2 * self.rows.frameWidth() + 2)
        if review.judged and not mismatches:
            self.note.setText("Không có màn nào lệch.")
        elif mismatches:
            self.note.setText("Các màn lệch (bấm một dòng để nhảy tới màn đó):")
        else:
            self.note.setText("Phát qua các màn chọn lõi hoặc bấm “Phân tích cả ván” để có kết quả.")


class FitStack(QtWidgets.QStackedWidget):
    """Chong xep: kich thuoc theo trang DANG HIEN (QStackedWidget mac dinh lay trang cao nhat)."""

    def sizeHint(self) -> QtCore.QSize:                   # noqa: N802
        page = self.currentWidget()
        return page.sizeHint() if page is not None else super().sizeHint()

    def minimumSizeHint(self) -> QtCore.QSize:           # noqa: N802
        page = self.currentWidget()
        return page.minimumSizeHint() if page is not None else super().minimumSizeHint()


class PlanBar(QtWidgets.QWidget):
    """Hang nut pill bam chuot: xem overlay video theo mot huong. Chi doi o CHON, khong doi loi khuyen DOI."""

    changed = QtCore.pyqtSignal(object)            # str | None

    def __init__(self, current: str | None = None, parent=None) -> None:
        super().__init__(parent)
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        caption = QtWidgets.QLabel("Xem theo hướng")
        caption.setProperty("role", "muted")
        layout.addWidget(caption)
        self._group = QtWidgets.QButtonGroup(self)
        self._group.setExclusive(True)
        self._keys: list[str | None] = []
        for key, text, tip in PLAN_CHOICES:
            button = QtWidgets.QPushButton(text)
            button.setProperty("role", "tab")
            button.setCheckable(True)
            button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
            button.setToolTip(tip)
            if key is not None:                    # gach mau huong duoi nut: biet ngay dang xem huong nao
                button.setStyleSheet(f"QPushButton:checked {{ border-bottom: 3px solid {theme.plan_color(key)}; }}")
            self._group.addButton(button, len(self._keys))
            self._keys.append(key)
            layout.addWidget(button)
        layout.addStretch(1)
        self.set_plan(current)
        self._group.idClicked.connect(lambda i: self.changed.emit(self._keys[i]))

    def plan(self) -> str | None:
        return self._keys[self._group.checkedId()] if self._group.checkedId() >= 0 else None

    def set_plan(self, plan_key: str | None) -> None:
        index = self._keys.index(plan_key) if plan_key in self._keys else 0
        self._group.button(index).setChecked(True)

    def buttons(self) -> list[QtWidgets.QPushButton]:
        return [self._group.button(i) for i in range(len(self._keys))]


class PillTabs(QtWidgets.QWidget):
    """Tab dang pill cao 32px; trang cuon duoc, co chieu cao theo noi dung trang dang hien (L6, L8)."""

    currentChanged = QtCore.pyqtSignal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self._bar = QtWidgets.QHBoxLayout()
        self._bar.setSpacing(8)
        self._buttons: list[QtWidgets.QPushButton] = []
        self._bar.addStretch(1)
        layout.addLayout(self._bar)
        self.stack = FitStack()
        self.scroll = QtWidgets.QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QtWidgets.QFrame.Shape.NoFrame)
        self.scroll.setWidget(self.stack)
        layout.addWidget(self.scroll, stretch=1)

    def addTab(self, page: QtWidgets.QWidget, text: str) -> int:         # noqa: N802
        index = self.stack.addWidget(page)
        button = QtWidgets.QPushButton(text)
        button.setProperty("role", "tab")
        button.setCheckable(True)
        button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
        button.clicked.connect(lambda _=False, i=index: self.setCurrentIndex(i))
        self._bar.insertWidget(self._bar.count() - 1, button)
        self._buttons.append(button)
        if index == 0:
            button.setChecked(True)
        return index

    def currentIndex(self) -> int:                                       # noqa: N802
        return self.stack.currentIndex()

    def setCurrentIndex(self, index: int) -> None:                       # noqa: N802
        if not 0 <= index < len(self._buttons):
            return
        for i, button in enumerate(self._buttons):
            button.setChecked(i == index)
        changed = index != self.stack.currentIndex()
        self.stack.setCurrentIndex(index)
        self.stack.updateGeometry()
        if changed:
            self.currentChanged.emit(index)


class VideoView(QtWidgets.QWidget):
    """Vung video co theo TI LE KHUNG (khong co dai den trong) tren nen toi co dinh o moi theme (L1)."""

    resized = QtCore.pyqtSignal()
    MIN_W = 480

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._aspect = 16 / 9
        self._image: QtGui.QImage | None = None
        policy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Policy.Expanding, QtWidgets.QSizePolicy.Policy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    @property
    def aspect(self) -> float:
        return self._aspect

    def set_aspect(self, width: float, height: float) -> None:
        if width > 0 and height > 0:
            self._aspect = width / height
            self.updateGeometry()

    def hasHeightForWidth(self) -> bool:                  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:          # noqa: N802
        return round(width / self._aspect)

    def sizeHint(self) -> QtCore.QSize:                   # noqa: N802
        return QtCore.QSize(self.MIN_W, self.heightForWidth(self.MIN_W))

    def minimumSizeHint(self) -> QtCore.QSize:           # noqa: N802
        return self.sizeHint()

    def set_image(self, image: QtGui.QImage) -> None:
        self._image = image
        self.update()

    def resizeEvent(self, event) -> None:                 # noqa: N802
        super().resizeEvent(event)
        self.resized.emit()

    def paintEvent(self, _event) -> None:                 # noqa: N802
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        clip = QtGui.QPainterPath()
        clip.addRoundedRect(QtCore.QRectF(self.rect()), theme.RADIUS, theme.RADIUS)
        painter.setClipPath(clip)
        painter.fillRect(self.rect(), _qcolor(theme.MEDIA_BG))
        if self._image is not None:
            x = (self.width() - self._image.width()) // 2
            y = (self.height() - self._image.height()) // 2
            painter.drawImage(x, y, self._image)
