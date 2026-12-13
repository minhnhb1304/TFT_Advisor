"""Cau thay the (Gemini) cho replay web: chi DOC `data/reason_llm/<video>.json`, khong mang (plan-reason-phrasing.md D4).

Khi `phrasing.replay_rewrite` bat, `plan_views` gan them vao JSON tung huong (khong co khi tat - JSON y het cu):
  slot  -> `reasons_alt`  {"gemini": [{text, src}]}      verdict -> `edge_alt` {"gemini": {text, src}}, `note_alt`
  huong -> `strip_alt`    {"gemini": {shared, econ}}     hud     -> `econ_alt`;  moc -> `phrasing` {toggle, phrasebook}
`src`: "gemini" = qua cong kiem (hien dau "da kiem"), "template" = cau mau (khoi truot / thieu cache).
Chi gan khi co muc cache cho dau vao do; khong co thi khong co khoa `*_alt` va web dung cau mau.
"""

from __future__ import annotations

from typing import Any

from ..phrasing import cache
from ..phrasing.apply import GEMINI, Phrased, phrase_view
from ..phrasing.client import PROMPT_VERSION


class Phraser:
    def __init__(self, video: str, cfg: dict[str, Any], root=cache.CACHE_DIR) -> None:
        self.video, self.cfg, self.root = video, cfg, root

    @classmethod
    def load(cls, video: str, settings: Any | None = None) -> "Phraser | None":
        from ..utils.settings import Settings  # noqa: PLC0415

        cfg = (settings or Settings.load()).phrasing
        return cls(video, cfg) if cfg.get("replay_rewrite") else None

    @property
    def flags(self) -> dict[str, bool]:
        return {"toggle": bool(self.cfg.get("show_toggle")), "phrasebook": False}

    def view(self, event: Any, strip: Any, verdict: Any, slots: list[Any], plan_key: str | None) -> Phrased:
        return phrase_view(event, strip, verdict, slots, plan_key, GEMINI, cache.load(self.video, self.root),
                           model=str(self.cfg["model"]), prompt_version=PROMPT_VERSION,
                           max_line_chars=int(self.cfg["max_line_chars"]))

    def attach(self, out: dict, event: Any, strip: Any, verdict: Any, slots: list[Any], plan_key: str | None) -> None:
        """Them `*_alt` vao JSON mot huong (`out` = {slots, verdict, ...}). Khong co cache -> khong them gi."""
        ph = self.view(event, strip, verdict, slots, plan_key)
        if not ph.cached:
            return
        for data in out["slots"]:
            data["reasons_alt"] = {GEMINI: [x.to_dict() for x in ph.cards.get(data["slot"], [])]}
        if ph.edge is not None:
            out["verdict"]["edge_alt"] = {GEMINI: ph.edge.to_dict()}
        out["verdict"]["note_alt"] = {GEMINI: [x.to_dict() for x in ph.note]}
        out["strip_alt"] = {GEMINI: {"shared": [x.to_dict() for x in ph.shared],
                                     "econ": [x.to_dict() for x in ph.econ]}}
