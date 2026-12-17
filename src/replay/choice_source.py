"""Nguon "Ban chon" cho replay: loi nguoi choi THUC SU chon o moi man (P2/R1) - thuan Python.

Hai nguon, theo thu tu tin cay:
  1. File nhan `data/eval/playtest/<video>.json`: `screens[].picked`, ghep man theo
     thoi gian. Chinh xac, nhung chi co o video da gan nhan.
  2. `IconChoices`: cua so replay bao "vua thay them mot loi dang cam" tu
     `HeldAugmentTracker`; loi do thuoc ve man vua dong gan nhat chua co lua chon.
     Den tre vai giay sau man.

`ChoiceSource` ghep hai nguon sau mot ham `pick_for(t, stage)`. Cua so replay chi
viec goi `note_screen` / `note_held` va hoi - khong tu suy ra gi.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LABEL_DIR = ROOT / "data" / "eval" / "playtest"


@dataclass(frozen=True)
class Pick:
    """Loi da chon o mot man, kem huong dung de so sanh (Q6) va nguon."""

    api_name: str
    plan_key: str | None      # khoa huong trong `bundle.plans.rankings`, None = xep hang chung
    source: str               # "label" | "icons"


@dataclass(frozen=True)
class LabelScreen:
    stage: str
    open_s: float
    close_s: float
    picked: str | None


def _stage_key(stage: str) -> tuple[int, int]:
    """'3-2' -> (3, 2) de so sanh; khong doc duoc thi (0, 0)."""
    try:
        major, minor = stage.split("-")
        return int(major), int(minor)
    except (ValueError, AttributeError):
        return 0, 0


@lru_cache(maxsize=1)
def _plan_settings():
    from ..decision.scoring.plan_fit import PlanSettings
    from ..decision.scoring.types import ScoringConfig

    return PlanSettings.from_config(ScoringConfig.load(ROOT / "config" / "scoring_weights.yaml"))


def plan_key_for_route(route: str | None) -> str | None:
    """`plan.route` cua nhan (vd `standard`) -> khoa huong cua engine (vd `fast8`)."""
    plan = _plan_settings().plan_for_route(route)
    return plan.key if plan else None


@dataclass(frozen=True)
class ChoiceLabel:
    """Phan cua file nhan ma replay can: huong va lua chon theo man."""

    video: str
    route: str | None
    since: str | None
    screens: tuple[LabelScreen, ...]
    before: str | None = None       # huong truoc `since` khi doi huong giua van

    def screen_at(self, t: float, stage: str | None = None) -> LabelScreen | None:
        """Man chua thoi diem `t`; neu khong co thi man cung `stage` co `open_s` gan nhat."""
        inside = [s for s in self.screens if s.open_s <= t <= s.close_s]
        if stage is None:
            return inside[0] if inside else None
        same = [s for s in inside if s.stage == stage]
        if same:
            return same[0]
        candidates = [s for s in self.screens if s.stage == stage]
        if not candidates:
            return None
        return min(candidates, key=lambda s: abs(s.open_s - t))

    def plan_key_at(self, stage: str) -> str | None:
        """Huong da khai bao, chi tinh tu man `since` tro di; truoc `since` la `before` neu co (doi huong)."""
        if self.route is None:
            return None
        if self.since and _stage_key(stage) < _stage_key(self.since):
            return plan_key_for_route(self.before) if self.before else None
        return plan_key_for_route(self.route)

    def pick_for(self, t: float, stage: str | None = None) -> Pick | None:
        screen = self.screen_at(t, stage)
        if screen is None or not screen.picked:
            return None
        return Pick(screen.picked, self.plan_key_at(screen.stage), "label")


def _parse(path: Path) -> ChoiceLabel:
    data = json.loads(path.read_text(encoding="utf-8"))
    plan = data.get("plan") or {}
    screens = tuple(
        LabelScreen(
            stage=str(s.get("stage", "")),
            open_s=float(s["open_s"]),
            close_s=float(s["close_s"]),
            picked=s.get("picked") or None,
        )
        for s in data.get("screens") or ()
        if s.get("open_s") is not None and s.get("close_s") is not None
    )
    return ChoiceLabel(
        video=str(data.get("video") or ""),
        route=plan.get("route") or None,
        since=plan.get("since") or None,
        before=plan.get("before") or None,
        screens=screens,
    )


def load_label(video_path: str | Path, label_dir: str | Path = DEFAULT_LABEL_DIR) -> ChoiceLabel | None:
    """Nhan cua video: `<ten video>.json`, neu khong thi file co truong `video` trung ten. None = chua gan nhan."""
    label_dir = Path(label_dir)
    video = Path(video_path)
    direct = label_dir / f"{video.stem}.json"
    if direct.exists():
        return _parse(direct)
    if not label_dir.is_dir():
        return None
    for path in sorted(label_dir.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("video") == video.name:
            return _parse(path)
    return None


@dataclass
class IconChoices:
    """Lua chon suy ra tu dai icon: loi moi xuat hien thuoc man gan nhat chua co lua chon."""

    _stages: list[str] = field(default_factory=list)
    _picks: dict[str, str] = field(default_factory=dict)

    def note_screen(self, stage: str) -> None:
        """Cua so thay mot man chon loi o `stage` (goi moi lan co AdviceReady). Vao lai thi xoa lua chon cu."""
        if stage in self._stages:
            self._stages.remove(stage)
        self._stages.append(stage)
        self._picks.pop(stage, None)

    def note_held(self, api_name: str) -> str | None:
        """Loi dang cam moi xuat hien. Tra ve man duoc gan, None neu khong con man nao trong."""
        if api_name in self._picks.values():
            return None
        for stage in reversed(self._stages):
            if stage not in self._picks:
                self._picks[stage] = api_name
                return stage
        return None

    def pick_for(self, stage: str) -> Pick | None:
        api = self._picks.get(stage)
        return Pick(api, None, "icons") if api else None

    def reset(self) -> None:
        self._stages.clear()
        self._picks.clear()


class ChoiceSource:
    """Mot cua vao cho cua so replay: nhan truoc, dai icon sau."""

    def __init__(self, label: ChoiceLabel | None = None, icons: IconChoices | None = None,
                 locked: bool = False) -> None:
        self.label = label
        self.icons = icons or IconChoices()
        # locked = video held-out chua cham: giu huong (plan_key) nhung giau loi nguoi choi chon
        self.locked = locked

    @classmethod
    def for_video(cls, video_path: str | Path, label_dir: str | Path = DEFAULT_LABEL_DIR,
                  locked: bool | None = None) -> "ChoiceSource":
        if locked is None:
            from ..eval.heldout_lock import heldout_locked

            locked = heldout_locked(Path(video_path).stem)
        return cls(load_label(video_path, label_dir), locked=locked)

    def note_screen(self, stage: str) -> None:
        self.icons.note_screen(stage)

    def note_held(self, api_name: str) -> str | None:
        return self.icons.note_held(api_name)

    def reset(self) -> None:
        self.icons.reset()

    def pick_for(self, t: float, stage: str | None = None) -> Pick | None:
        pick = self._pick(t, stage)
        if pick is not None and self.locked:
            # api rong -> `build_choice` ra dong trung tinh "chua ro", khong co o chon, khong co khop/lech
            return Pick("", pick.plan_key, "none")
        return pick

    def _pick(self, t: float, stage: str | None) -> Pick | None:
        if self.label is not None:
            pick = self.label.pick_for(t, stage)
            if pick is not None:
                return pick
        return self.icons.pick_for(stage) if stage else None
