import sys
from common import *
from PyQt6 import QtGui
from src.replay import widgets
app = QtWidgets.QApplication(sys.argv)
OUT = Path(__file__).parent
w = open_window(app, "minh_03")
for _ in range(3000):
    pump(app, 100)
    if w.markers and not w.scan_worker.isRunning() and not w.analyzing: break
w.go_to_screen(0)
w.seek_to_seconds(w.markers[0].open_s + 1.0)
pump(app, 1500)
w._show_advice(w._event_of_marker(0))
pump(app, 300)

bar = w.findChild(widgets.PlanBar)
btns = bar.buttons()                      # Moi huong, F9, F8, R
f9, f8 = btns[1], btns[2]
hint = next(l for l in w.findChildren(QtWidgets.QLabel) if l.text() == "chọn dòng hợp hướng của bạn")
print("bar", bar.geometry(), "hint visible", hint.isVisible(), flush=True)
base_hint = hint.text()
F9_TIP = "Muốn lên 9: viền và điểm theo hướng Fast9. Thẻ ghi Fast8/9 hợp cả F9 lẫn F8"
F8_TIP = "Mạnh ngay, chơi ở 8: viền và điểm theo hướng Fast8. Thẻ ghi Fast8/9 hợp cả F9 lẫn F8"

def grab():
    pump(app, 300)
    w._show_advice(w._event_of_marker(0)); pump(app, 100)
    return w.grab()

def rect_in_window(widget):
    tl = widget.mapTo(w, QtCore.QPoint(0, 0))
    return QtCore.QRect(tl, widget.size())

def with_tooltip(pm):
    pm = QtGui.QPixmap(pm); p = QtGui.QPainter(pm)
    p.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
    r = rect_in_window(f9)
    p.setPen(QtGui.QPen(QtGui.QColor("#ffd400"), 2)); p.setBrush(QtCore.Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(r.adjusted(-2, -2, 2, 2), 6, 6)
    font = QtGui.QFont(w.font()); font.setPointSize(9); p.setFont(font)
    fm = QtGui.QFontMetrics(font)
    box = QtCore.QRect(0, 0, 330, 0)
    br = fm.boundingRect(QtCore.QRect(0, 0, 300, 400), QtCore.Qt.TextFlag.TextWordWrap, F9_TIP)
    box = QtCore.QRect(r.left(), r.bottom() + 8, br.width() + 14, br.height() + 10)
    pal = QtWidgets.QToolTip.palette()
    p.setPen(QtGui.QPen(pal.color(QtGui.QPalette.ColorRole.ToolTipText).darker(300) if False else QtGui.QColor("#767676"), 1))
    p.setBrush(QtGui.QColor("#ffffe1"))
    p.drawRect(box)
    p.setPen(QtGui.QColor("#000000"))
    p.drawText(box.adjusted(7, 5, -7, -5), QtCore.Qt.TextFlag.TextWordWrap, F9_TIP)
    p.end()
    return pm

variants = {}
variants["c_hien_tai"] = grab()
f9.setToolTip(F9_TIP); f8.setToolTip(F8_TIP)
variants["b_tooltip"] = with_tooltip(grab())
hint.setText(base_hint + " · Fast8/9 = F9 + F8")
variants["a_ca_hai"] = with_tooltip(grab())

# vung cat chung: cot the (chip) + thanh nut + panel huong
rects = [rect_in_window(bar), rect_in_window(hint)]
panel = hint.parentWidget()
while panel is not None and not isinstance(panel, widgets.PlanPanel):
    panel = panel.parentWidget()
rects.append(rect_in_window(panel))
cards = w.video_label.geometry()
print("video_label", cards, "bar", rects[0], "panel", rects[2], flush=True)
for k, pm in variants.items():
    pm.save(str(OUT / f"{k}.png"))
import json
json.dump({"bar": list(rects[0].getRect()), "panel": list(rects[2].getRect()), "video": list(rect_in_window(w.video_label).getRect()),
           "win": [w.width(), w.height()]}, open(OUT / "rects.json", "w"))
os._exit(0)
