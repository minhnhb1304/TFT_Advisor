import sys
from common import *
app = QtWidgets.QApplication(sys.argv)
name = sys.argv[1]
w = open_window(app, name)
for _ in range(3000):
    pump(app, 100)
    if w.markers and not w.scan_worker.isRunning() and not w.analyzing: break
print(name, "markers", [(m.label, m.open_s) for m in w.markers], "full", len(w._full_events), flush=True)
for i, ev in sorted(w._full_events.items()):
    cards = getattr(getattr(ev.bundle, "plans", None), "cards", None) or []
    print(i, ev.stage, [(c.entry.api_name, c.group, c.label) for c in cards], flush=True)
import os; os._exit(0)
