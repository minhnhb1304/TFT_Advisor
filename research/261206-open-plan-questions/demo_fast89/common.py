"""Helper: mo ReplayWindow offscreen, khong dung ui_prefs.ini that."""
import os, sys, tempfile
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from PyQt6 import QtWidgets, QtCore
from src.replay import theming
theming.PREFS_PATH = Path(tempfile.mkdtemp()) / "ui_prefs.ini"   # khong dung file that

def pump(app, ms):
    import time
    end = time.time() + ms / 1000
    while time.time() < end:
        app.processEvents(); time.sleep(0.01)

def open_window(app, name):
    from src.replay.window import ReplayWindow
    w = ReplayWindow(f"D:/workspace/tft_record/{name}.mp4", theme_mode="dark")
    w.show()
    return w
