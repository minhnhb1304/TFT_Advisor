"""Hai luong nen cua vo replay (moc M1).

Qt chi duoc dung o day va trong window.py. `src/live/` khong biet gi ve Qt, va
`tests/test_live_session.py` khoa dieu do lai.

Luong phan tich giu HOP THU MOT CHO: khung moi de len khung cu chua kip xu ly.
Doc mot the mat vai tram ms, con video chay 60 fps - xep hang day lai thi panel
se tut hau ca chuc giay sau hinh anh, dung kieu loi ma nguoi choi khong hieu noi.
"""

from __future__ import annotations

import queue
from typing import Any

import cv2
from PyQt6 import QtCore

from ..capture.frame_source import Frame, format_ref
from ..capture.regions import ScreenRegions
from ..live.events import AdviceReady, Idle
from ..live.session import LiveSession
from .scan import ScreenMarker, find_screens

# Phan tich ca van: moi man chay tu LEAD s truoc khi mo (de doc HUD: vang/cap/stage) toi TAIL s sau
# khi dong (de dai icon thay loi vua chon, nuoi `held_tracker` cho man ke tiep).
BATCH_LEAD_S = 10.0
BATCH_TAIL_S = 8.0


class ScanWorker(QtCore.QThread):
    """Quet ca video tim cac vong chon augment."""

    progress = QtCore.pyqtSignal(float, str)
    finished_scan = QtCore.pyqtSignal(list)

    def __init__(self, video: str, regions: ScreenRegions, parent: Any = None) -> None:
        super().__init__(parent)
        self.video = video
        self.regions = regions
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:                                  # noqa: D102
        try:
            markers = find_screens(
                self.video,
                self.regions,
                progress=lambda p, msg: self.progress.emit(p, msg),
                cancelled=lambda: self._cancelled,
            )
        except Exception as exc:                            # noqa: BLE001 - loi quet khong duoc giet app
            self.progress.emit(1.0, f"quét lỗi: {exc}")
            markers = []
        self.finished_scan.emit(list(markers))


class AnalysisWorker(QtCore.QThread):
    """Chay `LiveSession.step` ngoai luong giao dien."""

    event = QtCore.pyqtSignal(object)                       # LiveEvent, du lieu thuan
    batch_event = QtCore.pyqtSignal(int, object)            # (chi so moc, AdviceReady | Idle co state)
    batch_done = QtCore.pyqtSignal(bool)                    # True = chay het, False = bi huy

    def __init__(self, session: LiveSession, parent: Any = None) -> None:
        super().__init__(parent)
        self.session = session
        self._mailbox: queue.Queue[Frame | None] = queue.Queue(maxsize=1)
        # Lenh dieu khien di duong RIENG va duoc xu ly truoc: tua/doc lai phai
        # tac dung ngay, khong duoc xep hang sau mot khung dang doc do.
        self._control: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._running = True
        self._batch_cancel = False

    def submit(self, frame: Frame) -> None:
        """Gui mot khung. Con khung cu chua xu ly thi VUT no di, lay khung moi."""
        try:
            self._mailbox.put_nowait(frame)
        except queue.Full:
            try:
                self._mailbox.get_nowait()
            except queue.Empty:
                pass
            try:
                self._mailbox.put_nowait(frame)
            except queue.Full:
                pass

    def seek(self, t: float) -> None:
        self._control.put(("seek", t))

    def force_refresh(self) -> None:
        self._control.put(("refresh", 0.0))

    def new_game(self) -> None:
        self._control.put(("new_game", 0.0))

    def set_source(self, source_id: str) -> None:
        """Doi video: dat lai `source_id` + bo dem van. Di qua HANG DOI dieu khien
        chu khong gan thang thuoc tinh, de thay doi xay ra trong luong doc chu
        khong giua hai lan doc."""
        self._control.put(("source", source_id))

    def analyze_markers(self, video: str, markers: list[ScreenMarker], prefix: str, fps: float) -> None:
        """Chay tung man qua CHINH session nay (khong phat video), tra ket qua qua `batch_event`."""
        self._batch_cancel = False
        self._control.put(("batch", (video, list(markers), prefix, fps)))

    def warm_up(self, video: str, t: float, prefix: str) -> None:
        """Doc HUD (vang/cap/stage) tai `t` TRUOC khi tua toi sat man: nhay 'toi truoc man 2 s' khong kip doc HUD."""
        self._control.put(("warm", (video, t, prefix)))

    def _warm(self, video: str, t: float, prefix: str) -> None:
        cap = cv2.VideoCapture(video)
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
        ok, image = cap.read()
        cap.release()
        if ok:
            self.session.seek(t)
            self.event.emit(self.session.step(Frame(image=image, t=t, ref=format_ref(prefix, t))))

    def cancel_batch(self) -> None:
        self._batch_cancel = True

    def _run_batch(self, video: str, markers: list[ScreenMarker], prefix: str, fps: float) -> None:
        cap = cv2.VideoCapture(video)
        native = (cap.get(cv2.CAP_PROP_FPS) or 60.0) if cap.isOpened() else 60.0
        stride = max(1, round(native / fps))
        done = cap.isOpened()
        for i, marker in enumerate(markers):
            if self._batch_cancel or not done:
                break
            start = max(0.0, marker.open_s - BATCH_LEAD_S)
            self.session.seek(start)
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(start * native))
            n = 0
            while not self._batch_cancel and cap.grab():
                t = (int(cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1) / native
                if t > marker.close_s + BATCH_TAIL_S:
                    break
                n += 1
                if n % stride:
                    continue
                ok, image = cap.retrieve()
                if not ok:
                    break
                event = self.session.step(Frame(image=image, t=t, ref=format_ref(prefix, t)))
                if isinstance(event, AdviceReady) or (isinstance(event, Idle) and event.state is not None):
                    self.batch_event.emit(i, event)
        cap.release()
        self.batch_done.emit(done and not self._batch_cancel)

    def _drain_control(self) -> None:
        while True:
            try:
                name, value = self._control.get_nowait()
            except queue.Empty:
                return
            if name == "seek":
                self.session.seek(value)
            elif name == "refresh":
                self.session.force_refresh()
            elif name == "new_game":
                self.session.new_game()
            elif name == "source":
                self.session.set_source(str(value))
            elif name == "warm":
                self._warm(*value)
            elif name == "batch":
                try:
                    self._run_batch(*value)
                except Exception as exc:                    # noqa: BLE001 - loi phan tich ca van khong duoc giet luong
                    from ..live.events import Status

                    self.event.emit(Status(0.0, f"lỗi phân tích cả ván: {exc}"))
                    self.batch_done.emit(False)

    def stop(self) -> None:
        self._running = False
        self.submit_sentinel()

    def submit_sentinel(self) -> None:
        try:
            self._mailbox.put_nowait(None)
        except queue.Full:
            pass

    def run(self) -> None:                                  # noqa: D102
        while self._running:
            self._drain_control()
            try:
                frame = self._mailbox.get(timeout=0.2)
            except queue.Empty:
                continue
            self._drain_control()
            if frame is None:
                break
            try:
                self.event.emit(self.session.step(frame))
            except Exception as exc:                        # noqa: BLE001 - mot khung hong khong duoc dung vong lap
                from ..live.events import Status

                self.event.emit(Status(frame.t, f"lỗi phân tích: {exc}"))
