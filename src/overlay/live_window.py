"""Overlay trong tran: cua so trong suot, click xuyen qua, phu dung vung client game.

Ve CUNG bo ve voi overlay tren video cua replay (`src/replay/overlay.py`):
huy hieu bac tren moi the, vien o duoc khuyen, vong nut doi, vien huong duoi
the, widget ket luan. Mot ngon ngu hinh anh cho ca replay lan tran that.

Khac voi replay o mot cho: cua so trong suot khong co pixel game de lam mo
("kinh mo"), nen widget ket luan duoc dat tren mot nen toi ban trong.

Che do `preview`: ve khung hinh len chinh cua so (de thu vo live tren video
khi khong co game, va de chup anh kiem tra). Che do thuong: chi ve overlay.
"""

from __future__ import annotations

from typing import Any

from PyQt6 import QtCore, QtGui, QtWidgets

from ..replay import overlay, theme
from ..replay.overlay import OverlayMode
from ..replay.viewmodel import apply_plan, build_card_labels, build_view, plan_marks, plan_strip


class LiveOverlay(QtWidgets.QWidget):
    """Lop ve loi khuyen. Nhan su kien LiveSession qua `on_event` (luong Qt)."""

    mode_changed = QtCore.pyqtSignal(object)     # phim M o preview -> cum nut cap nhat theo

    def __init__(self, regions: Any, preview: bool = False,
                 mode: OverlayMode = OverlayMode.COMPACT) -> None:
        super().__init__()
        self.regions = regions
        self.preview = preview
        self.mode = mode
        # Huong nguoi choi bam tren cum nut (None = Moi huong, D2); giu ca phien, khong luu qua lan chay.
        self.plan_choice: str | None = None
        self._event: Any = None
        self._advice: tuple[list, Any, list, list] | None = None
        # Chi ve loi khuyen khi man chon loi DANG HIEN; man an tam thi giu du
        # lieu (de hien lai ngay khi mo lai) nhung khong ve len ban co.
        self.visible = False
        self._frame: QtGui.QImage | None = None
        self.status = "đang chờ màn chọn lõi"
        flags = (QtCore.Qt.WindowType.FramelessWindowHint
                 | QtCore.Qt.WindowType.WindowStaysOnTopHint
                 | QtCore.Qt.WindowType.Tool)
        if not preview:
            # Click xuyen qua: nguoi choi thao tac voi game nhu khong co overlay.
            self.setWindowFlags(flags | QtCore.Qt.WindowType.WindowTransparentForInput)
            self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        else:
            self.setWindowTitle("TFT Advisor — live (mô phỏng)")

    # -- du lieu -----------------------------------------------------------

    def on_event(self, event: Any, visible: bool | None = None) -> None:
        from ..live.events import AdviceReady, Cleared, Status  # noqa: PLC0415

        if visible is not None and visible != self.visible:
            self.visible = visible
            self.update()

        if isinstance(event, AdviceReady):
            self._event = event
            strip = self._compose()
            held = len(strip.held)
            self.status = f"{event.stage} · đã cầm {held} lõi" if held else f"{event.stage}"
        elif isinstance(event, Cleared):
            self._event = self._advice = None
            self.status = "đã rời màn chọn lõi"
        elif isinstance(event, Status):
            self.status = event.message
        elif isinstance(event, Exception):
            self.status = "lỗi phân tích, xem log"   # khong in loi Python tho (audit A4)
        self.update()

    def _compose(self):
        """Loi khuyen theo huong dang chon: Moi huong = xep hang chung + dau huong tren the."""
        strip, verdict, slots = build_view(self._event)
        slots, verdict = apply_plan(slots, verdict, self._event, self.plan_choice)
        marks = plan_marks(self._event) if self.plan_choice is None else []
        self._advice = (slots, verdict, build_card_labels(self._event), marks)
        return plan_strip(strip, self.plan_choice)

    def set_plan(self, plan_key: str | None) -> None:
        """Tu cum nut: doi huong, giu qua cac man sau toi khi bam doi."""
        self.plan_choice = plan_key
        if self._event is not None:
            self._compose()
        self.update()

    def set_mode(self, mode: OverlayMode) -> None:
        self.mode = mode
        self.update()

    def wants_controls(self) -> bool:
        """Cum nut chi hien o man chon loi dang mo, co loi khuyen."""
        return self.visible and self._event is not None

    def set_frame(self, image_bgr) -> None:
        """Chi dung o che do preview."""
        import cv2  # noqa: PLC0415

        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        self._frame = QtGui.QImage(rgb.data, w, h, w * 3, QtGui.QImage.Format.Format_RGB888).copy()
        self.update()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        """Chi cua so preview (--video) nhan phim; `M` xoay vong gon -> day du -> tat."""
        if event.key() == QtCore.Qt.Key.Key_M:
            self.set_mode(self.mode.next())
            self.mode_changed.emit(self.mode)
        else:
            super().keyPressEvent(event)

    # -- ve ----------------------------------------------------------------

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        if self.preview and self._frame is not None:
            painter.drawImage(QtCore.QRect(0, 0, w, h), self._frame)

        if self._advice is not None and self.visible and self.mode is not OverlayMode.OFF:
            lay = overlay.layout(self.regions, w, h)
            slots, verdict, plans, marks = self._advice
            if verdict.action and self.mode is OverlayMode.FULL:     # che do gon tu ve nen dac
                left, top, right, bottom = lay.verdict
                painter.setPen(QtCore.Qt.PenStyle.NoPen)
                painter.setBrush(QtGui.QColor(10, 13, 19, 215))
                painter.drawRoundedRect(QtCore.QRectF(left, top, right - left, bottom - top), 8, 8)
            overlay.paint(painter, lay, slots, verdict, plans, self.mode, marks=marks)
        self._paint_status(painter, h)
        painter.end()

    def _paint_status(self, painter: QtGui.QPainter, h: int) -> None:
        """Vien nho goc trai tren: ten ung dung + trang thai. Khong che UI game."""
        text = f"TFT ADVISOR  ·  {self.status}"
        font = QtGui.QFont("Chakra Petch")
        font.setPixelSize(max(11, int(h * 0.013)))
        font.setBold(True)
        painter.setFont(font)
        tw = painter.fontMetrics().horizontalAdvance(text)
        ph = int(h * 0.026)
        rect = QtCore.QRectF(int(h * 0.075), int(h * 0.012), tw + ph, ph)
        painter.setPen(QtGui.QPen(QtGui.QColor(theme.ACCENT), 1))
        painter.setBrush(QtGui.QColor(10, 13, 19, 200))
        painter.drawRoundedRect(rect, ph / 2, ph / 2)
        painter.setPen(QtGui.QColor(theme.ACCENT))
        painter.drawText(rect, QtCore.Qt.AlignmentFlag.AlignCenter, text)
