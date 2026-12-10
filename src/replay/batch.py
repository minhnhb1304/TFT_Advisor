"""Phan tich ca van mot man: vong lap doc khung dung chung cho replay PyQt (worker) va web - khong Qt.

Moi man chay tu LEAD s truoc khi mo (de doc HUD: vang/cap/stage) toi TAIL s sau khi dong
(de dai icon thay loi vua chon, nuoi `held_tracker` cho man ke tiep). Chi tra su kien co
nghia: `AdviceReady`, hoac `Idle` co `state` (HUD / loi da cam vua doc).
"""

from __future__ import annotations

from typing import Any, Callable, Iterator

import cv2

from ..capture.frame_source import Frame, format_ref
from ..live.events import AdviceReady, Idle
from .scan import ScreenMarker

BATCH_LEAD_S = 10.0
BATCH_TAIL_S = 8.0


def native_fps(cap: Any) -> float:
    return (cap.get(cv2.CAP_PROP_FPS) or 60.0) if cap.isOpened() else 60.0


def screen_events(session: Any, cap: Any, native: float, stride: int, marker: ScreenMarker, prefix: str,
                  cancelled: Callable[[], bool]) -> Iterator[Any]:
    """Tua `session` + `cap` toi `open_s - LEAD`, chay tung `stride` khung toi `close_s + TAIL`."""
    start = max(0.0, marker.open_s - BATCH_LEAD_S)
    session.seek(start)
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(start * native))
    n = 0
    while not cancelled() and cap.grab():
        t = (int(cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1) / native
        if t > marker.close_s + BATCH_TAIL_S:
            break
        n += 1
        if n % stride:
            continue
        ok, image = cap.retrieve()
        if not ok:
            break
        event = session.step(Frame(image=image, t=t, ref=format_ref(prefix, t)))
        if isinstance(event, AdviceReady) or (isinstance(event, Idle) and event.state is not None):
            yield event
