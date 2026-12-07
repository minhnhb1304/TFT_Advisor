"""Cum nut nho NHAN CHUOT tren overlay live: chon huong + doi che do (kieu Blitz, D5).

Overlay ve loi khuyen (`LiveOverlay`) van click xuyen qua; chi cum nut nay nhan chuot:
  - `Mọi hướng | F9 | F8 | R`: overlay theo huong (docs/directional-augment/plan-selector.md);
  - `Gọn | Đầy đủ | Tắt`: che do ve (D4), thay phim `M` vi cua so game khong de phim toi overlay.
Keo o tay nam `⠿` de dat vao cho trong, khong de HUD; vi tri luu theo TI LE vung game.

Cua so khong nhan focus (`WindowDoesNotAcceptFocus` + `WA_ShowWithoutActivating`): bam nut khong
keo focus khoi game. **Chua kiem tren game that** (dung test live tu 2026-12-02): chi kiem bang
`run_live.py --video` va test offscreen.
"""

from __future__ import annotations

from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from ..replay import theme
from ..replay.overlay import OverlayMode
from ..replay.viewmodel import PLAN_CHOICES

POS_KEY = "live/controls_pos"
# Mac dinh: giua, phia tren tieu de "Chọn Một" - duoi dong ket luan (VERDICT_TOP + VERDICT_H ~ 0,133).
DEFAULT_POS = (0.5, 0.16)
MODE_CHOICES = ((OverlayMode.COMPACT, "Gọn"), (OverlayMode.FULL, "Đầy đủ"), (OverlayMode.OFF, "Tắt"))


def place(frac: tuple[float, float], area: QtCore.QRect, size: QtCore.QSize) -> QtCore.QPoint:
    """Ti le (tam cum nut) -> goc trai tren, kep trong `area`. Thuan, test duoc."""
    x = area.left() + frac[0] * area.width() - size.width() / 2
    y = area.top() + frac[1] * area.height() - size.height() / 2
    x = min(max(x, area.left()), area.right() + 1 - size.width())
    y = min(max(y, area.top()), area.bottom() + 1 - size.height())
    return QtCore.QPoint(round(x), round(y))


def fraction(pos: QtCore.QPoint, area: QtCore.QRect, size: QtCore.QSize) -> tuple[float, float]:
    """Nguoc cua `place`: goc trai tren -> ti le tam trong `area`."""
    if area.width() <= 0 or area.height() <= 0:
        return DEFAULT_POS
    return ((pos.x() + size.width() / 2 - area.left()) / area.width(),
            (pos.y() + size.height() / 2 - area.top()) / area.height())


def load_pos(path: Path) -> tuple[float, float]:
    try:
        raw = str(QtCore.QSettings(str(path), QtCore.QSettings.Format.IniFormat).value(POS_KEY, ""))
        x, y = (float(v) for v in raw.split(","))
    except Exception:                                    # noqa: BLE001 - thieu / hong -> mac dinh
        return DEFAULT_POS
    return (x, y) if 0 <= x <= 1 and 0 <= y <= 1 else DEFAULT_POS


def save_pos(frac: tuple[float, float], path: Path) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        settings = QtCore.QSettings(str(path), QtCore.QSettings.Format.IniFormat)
        settings.setValue(POS_KEY, f"{frac[0]:.4f},{frac[1]:.4f}")
        settings.sync()
    except OSError:
        pass


class PlanControls(QtWidgets.QWidget):
    """Cum nut keo tha. Phat `plan_changed(str | None)` va `mode_changed(OverlayMode)`."""

    plan_changed = QtCore.pyqtSignal(object)
    mode_changed = QtCore.pyqtSignal(object)

    def __init__(self, prefs_path: Path, mode: OverlayMode = OverlayMode.COMPACT) -> None:
        super().__init__()
        self.prefs_path = prefs_path
        self.frac = load_pos(prefs_path)
        self.area = QtCore.QRect()
        self._drag: QtCore.QPoint | None = None
        self.setWindowFlags(QtCore.Qt.WindowType.FramelessWindowHint
                            | QtCore.Qt.WindowType.WindowStaysOnTopHint
                            | QtCore.Qt.WindowType.Tool
                            | QtCore.Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 6, 4)
        layout.setSpacing(4)
        self.handle = QtWidgets.QLabel("⠿")
        self.handle.setObjectName("handle")
        self.handle.setToolTip("Kéo để đặt vào chỗ trống")
        self.handle.setCursor(QtCore.Qt.CursorShape.SizeAllCursor)
        layout.addWidget(self.handle)

        self.plans = self._group(layout, [(key, text, tip) for key, text, tip in PLAN_CHOICES], plan=True)
        sep = QtWidgets.QLabel("│")
        sep.setObjectName("sep")
        layout.addWidget(sep)
        self.modes = self._group(layout, [(m, text, "") for m, text in MODE_CHOICES], plan=False)
        self.plans.idClicked.connect(lambda i: self.plan_changed.emit(PLAN_CHOICES[i][0]))
        self.modes.idClicked.connect(lambda i: self.mode_changed.emit(MODE_CHOICES[i][0]))
        self.set_plan(None)
        self.set_mode(mode)
        self.setStyleSheet(self._qss())
        self.adjustSize()

    def _group(self, layout, items, plan: bool) -> QtWidgets.QButtonGroup:
        group = QtWidgets.QButtonGroup(self)
        group.setExclusive(True)
        for i, (key, text, tip) in enumerate(items):
            button = QtWidgets.QPushButton(text)
            button.setCheckable(True)
            button.setFocusPolicy(QtCore.Qt.FocusPolicy.NoFocus)
            button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
            if tip:
                button.setToolTip(tip)
            if plan and key is not None:            # gach mau huong: biet ngay dang xem huong nao
                button.setStyleSheet(f"QPushButton:checked {{ border-bottom: 2px solid {theme.plan_color(key)}; }}")
            group.addButton(button, i)
            layout.addWidget(button)
        return group

    @staticmethod
    def _qss() -> str:
        return (
            "QPushButton { background: transparent; color: #b4b8c2; border: none; border-radius: 6px;"
            " padding: 3px 8px; font-weight: 600; }"
            "QPushButton:hover { background: rgba(255,255,255,0.10); color: #f0f0f0; }"
            "QPushButton:checked { background: rgba(255,255,255,0.16); color: #f0f0f0; }"
            "QLabel#handle { color: #8a8f99; padding: 0 4px; }"
            "QLabel#sep { color: #4a4f59; }"
        )

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor(255, 255, 255, 40), 1))
        painter.setBrush(QtGui.QColor(12, 12, 16, 225))
        rect = QtCore.QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        painter.end()

    # -- trang thai -------------------------------------------------------

    def plan(self) -> str | None:
        return PLAN_CHOICES[self.plans.checkedId()][0]

    def set_plan(self, plan_key: str | None) -> None:
        keys = [key for key, _, _ in PLAN_CHOICES]
        self.plans.button(keys.index(plan_key) if plan_key in keys else 0).setChecked(True)

    def set_mode(self, mode: OverlayMode) -> None:
        self.modes.button([m for m, _ in MODE_CHOICES].index(mode)).setChecked(True)

    # -- vi tri -----------------------------------------------------------

    def follow(self, area: QtCore.QRect) -> None:
        """Dat lai theo vung game (doi kich thuoc / di chuyen cua so game). Vung khong doi thi de yen (dang keo)."""
        if area == self.area and self.isVisible():
            return
        self.area = QtCore.QRect(area)
        self.move(place(self.frac, self.area, self.sizeHint()))

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._drag is not None:
            target = event.globalPosition().toPoint() - self._drag
            self.move(place(fraction(target, self.area, self.size()), self.area, self.size())
                      if self.area.isValid() else target)

    def mouseReleaseEvent(self, _event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._drag is not None:
            self._drag = None
            if self.area.isValid():
                self.frac = fraction(self.pos(), self.area, self.size())
                save_pos(self.frac, self.prefs_path)
