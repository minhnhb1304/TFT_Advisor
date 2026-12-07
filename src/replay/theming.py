"""Theme sang / toi / theo he thong cho cua so replay (docs/ui-overhaul/visual-polish.md, V1).

`ThemeManager` giu LUA CHON cua nguoi dung (system | light | dark), tinh che do HIEU LUC,
dat QPalette + style Fusion cho app roi phat tin hieu `changed`. Cua so nghe tin hieu do de
render lai QSS va ve lai cac widget tu ve. Overlay tren video khong doi theo theme.

Qt 6.8+: `QStyleHints.setColorScheme` cho phep ep sang/toi (keo theo thanh tieu de), va
`Unknown` tra ve che do theo he thong. `colorSchemeChanged` ban TRUOC khi palette he thong
cap nhat -> doc lai bang mot lan goi xep hang (QTimer 0) thay vi doc ngay trong slot.
"""

from __future__ import annotations

from pathlib import Path

from PyQt6 import QtCore, QtGui, QtWidgets

from . import theme

MODES = ("system", "light", "dark")
MODE_LABELS = {"system": "Tự động", "light": "Sáng", "dark": "Tối"}
PREFS_PATH = Path(__file__).resolve().parents[2] / ".cache" / "ui_prefs.ini"   # .cache/ da nam trong .gitignore
PREFS_KEY = "replay/theme"


def load_mode(path: Path | None = None) -> str:
    """Lua chon da luu; thieu / sai -> 'system'."""
    try:
        value = str(QtCore.QSettings(str(path or PREFS_PATH), QtCore.QSettings.Format.IniFormat)
                    .value(PREFS_KEY, "system"))
    except Exception:                                    # noqa: BLE001 - mat file tuy chon khong duoc lam hong cua so
        return "system"
    return value if value in MODES else "system"


def save_mode(mode: str, path: Path | None = None) -> None:
    target = Path(path or PREFS_PATH)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        settings = QtCore.QSettings(str(target), QtCore.QSettings.Format.IniFormat)
        settings.setValue(PREFS_KEY, mode)
        settings.sync()
    except OSError:
        pass


PLAN_KEY = "replay/plan"
PLAN_KEYS = ("fast9", "fast8", "reroll")          # "" / thieu = Moi huong (D2)


def load_plan(path: Path | None = None) -> str | None:
    """Huong dang xem tren thanh chon huong; thieu / sai -> None (Moi huong)."""
    try:
        value = str(QtCore.QSettings(str(path or PREFS_PATH), QtCore.QSettings.Format.IniFormat)
                    .value(PLAN_KEY, ""))
    except Exception:                                    # noqa: BLE001 - mat file tuy chon khong duoc lam hong cua so
        return None
    return value if value in PLAN_KEYS else None


def save_plan(plan_key: str | None, path: Path | None = None) -> None:
    target = Path(path or PREFS_PATH)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        settings = QtCore.QSettings(str(target), QtCore.QSettings.Format.IniFormat)
        settings.setValue(PLAN_KEY, plan_key or "")
        settings.sync()
    except OSError:
        pass


def build_palette(mode: str) -> QtGui.QPalette:
    """QPalette khop token: widget Qt chua duoc QSS phu (menu, dialog goc, hop chon) van dung mau."""
    tok = theme.tokens(mode)
    q = theme.qcolor
    pal = QtGui.QPalette()
    role, group = QtGui.QPalette.ColorRole, QtGui.QPalette.ColorGroup
    for r, key in ((role.Window, "BG"), (role.WindowText, "TEXT"), (role.Base, "SURFACE_1"),
                   (role.AlternateBase, "SURFACE_2"), (role.Text, "TEXT"), (role.Button, "SURFACE_2"),
                   (role.ButtonText, "TEXT"), (role.ToolTipBase, "SURFACE_3"), (role.ToolTipText, "TEXT"),
                   (role.PlaceholderText, "TEXT_MUTED"), (role.Highlight, "ACCENT"),
                   (role.HighlightedText, "ON_ACCENT"), (role.Link, "ACCENT_INK")):
        pal.setColor(r, q(str(tok[key])))
    for r in (role.WindowText, role.Text, role.ButtonText):
        pal.setColor(group.Disabled, r, q(str(tok["TEXT_FAINT"])))
    return pal


def theme_icon(kind: str, color: str, size: int = 16) -> QtGui.QIcon:
    """Icon ve tay (khong dung glyph font): 'light' = mat troi, 'dark' = trang khuyet, 'system' = nua sang nua toi."""
    scale = 2
    pix = QtGui.QPixmap(size * scale, size * scale)
    pix.setDevicePixelRatio(scale)
    pix.fill(QtCore.Qt.GlobalColor.transparent)
    p = QtGui.QPainter(pix)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    col = theme.qcolor(color)
    c = size / 2
    pen = QtGui.QPen(col, 1.5)
    pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    if kind == "light":
        p.setBrush(col)
        p.drawEllipse(QtCore.QPointF(c, c), size * 0.19, size * 0.19)
        import math  # noqa: PLC0415
        for i in range(8):
            a = math.radians(i * 45)
            p.drawLine(QtCore.QPointF(c + math.cos(a) * size * 0.32, c + math.sin(a) * size * 0.32),
                       QtCore.QPointF(c + math.cos(a) * size * 0.46, c + math.sin(a) * size * 0.46))
    elif kind == "dark":
        moon = QtGui.QPainterPath()
        moon.addEllipse(QtCore.QPointF(c, c), size * 0.38, size * 0.38)
        cut = QtGui.QPainterPath()
        cut.addEllipse(QtCore.QPointF(c + size * 0.2, c - size * 0.14), size * 0.32, size * 0.32)
        p.setPen(QtCore.Qt.PenStyle.NoPen)
        p.setBrush(col)
        p.drawPath(moon.subtracted(cut))
    else:
        rect = QtCore.QRectF(c - size * 0.38, c - size * 0.38, size * 0.76, size * 0.76)
        p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)
        p.setBrush(col)
        p.drawPie(rect, 90 * 16, 180 * 16)
    p.end()
    return QtGui.QIcon(pix)


class ThemeManager(QtCore.QObject):
    """Che do theme: system | light | dark. `effective` luon la 'light' hoac 'dark'."""

    changed = QtCore.pyqtSignal(str)                    # che do hieu luc moi

    def __init__(self, mode: str | None = None, prefs_path: Path | None = None, parent=None) -> None:
        super().__init__(parent)
        self.prefs_path = prefs_path
        self._mode = mode if mode in MODES else load_mode(prefs_path)
        self._effective = ""
        hints = QtGui.QGuiApplication.styleHints()
        hints.colorSchemeChanged.connect(self._on_system_scheme)
        self._sync_hint()
        self._refresh(force=True)

    # -- trang thai ------------------------------------------------------

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def effective(self) -> str:
        return self._effective

    @property
    def label(self) -> str:
        return MODE_LABELS[self._mode]

    def set_mode(self, mode: str, save: bool = True) -> None:
        if mode not in MODES:
            raise ValueError(f"che do theme khong hop le: {mode!r}")
        self._mode = mode
        self._sync_hint()
        self._refresh(force=True)
        if save:
            save_mode(mode, self.prefs_path)

    def cycle(self) -> str:
        """Tu dong -> Sang -> Toi -> Tu dong."""
        self.set_mode(MODES[(MODES.index(self._mode) + 1) % len(MODES)])
        return self._mode

    # -- he thong --------------------------------------------------------

    def _sync_hint(self) -> None:
        """Ep he mau cua Qt (keo theo thanh tieu de) khi chon sang/toi; 'system' tra quyen ve he dieu hanh."""
        hints = QtGui.QGuiApplication.styleHints()
        if not hasattr(hints, "setColorScheme"):
            return
        scheme = QtCore.Qt.ColorScheme
        try:
            hints.setColorScheme({"system": scheme.Unknown, "light": scheme.Light, "dark": scheme.Dark}[self._mode])
        except Exception:                                 # noqa: BLE001 - nen tang khong ho tro thi bo qua
            pass

    def _detect_system(self) -> str:
        scheme = QtGui.QGuiApplication.styleHints().colorScheme()
        return "light" if scheme == QtCore.Qt.ColorScheme.Light else "dark"       # Unknown -> toi (nhu truoc day)

    def _on_system_scheme(self, *_args) -> None:
        if self._mode == "system":
            QtCore.QTimer.singleShot(0, self._refresh)

    def _refresh(self, force: bool = False) -> None:
        effective = self._detect_system() if self._mode == "system" else self._mode
        if effective == self._effective and not force:
            return
        self._effective = effective
        theme.set_mode(effective)
        app = QtWidgets.QApplication.instance()
        if app is not None:
            if app.style().objectName().lower() != "fusion":      # setStyle xoa style cu: chi doi khi that su can
                app.setStyle("Fusion")
            app.setPalette(build_palette(effective))
        self.changed.emit(effective)
