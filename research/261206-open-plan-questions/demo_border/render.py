import sys, json
from common import *
from PyQt6 import QtGui
from src.replay import widgets
app = QtWidgets.QApplication(sys.argv)
OUT = Path(__file__).parent
w = open_window(app, "minh_04")
for _ in range(3000):
    pump(app, 100)
    if w.markers and not w.scan_worker.isRunning() and not w.analyzing: break
print([m.label for m in w.markers], flush=True)
idx = next(i for i, m in enumerate(w.markers) if m.label.startswith("4-2"))
w.go_to_screen(idx)
w.seek_to_seconds(w.markers[idx].open_s + 1.0)
pump(app, 1500)
w._show_advice(w._event_of_marker(idx)); pump(app, 300)
btns = w.plan_bar.buttons()
print([b.text() for b in btns], flush=True)
want = {"all": 0, "F9": 1, "R": 3}
shots = {}
for name, i in want.items():
    btns[i].click(); pump(app, 500)
    w._show_advice(w._event_of_marker(idx)); pump(app, 300)
    print(name, "plan_choice", w.plan_choice, flush=True)
    shots[name] = w.grab()
vl = w.video_label
tl = vl.mapTo(w, QtCore.QPoint(0, 0))
r = QtCore.QRect(tl, vl.size())
print("video rect", r, flush=True)
crop = QtCore.QRect(150, 125, 510, 360)
for name, pm in shots.items():
    pm.save(str(OUT / f"minh04_42_{name}.png"))
    pm.copy(crop).save(str(OUT / f"minh04_42_{name}_crop.png"))
os._exit(0)
