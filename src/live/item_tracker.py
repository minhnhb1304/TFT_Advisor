"""Nho do tren tuong minh giua cac lan doc (docs/item-reading/unit-items.md I1.5).

Doc trong luc CHUAN BI (ngoai man chon loi, khong co thanh mau do), toi da mot
lan moi `every_s` giay, giu lan doc gan nhat. Man chon loi che mot phan ban co
nen luc do dung lai lan doc truoc. Moi vong deu co the tra do (augment, su kien),
nen doc lai lien tuc chu khong chot mot lan.

Chi do THUONG: o khong chac (do anh sang, do tao tac, icon mo) bi bo, khong doan.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import time
from typing import Any, Callable

COMPONENT_PREFIX = "DA_Component_"
# Tuong cam Gang Dao Tac khong lap them duoc do: 2 mon con lai tren tuong do la
# do ngau nhien doi moi vong, khong phai do dang cam.
THIEFS_GLOVES = "DA_ThiefsGloves"


def item_weight(completed: list[str], components: list[str]) -> int:
    """So manh quy doi: mon ghep = 2 manh. Trong mot vong so nay khong giam (do khong
    tu mat), nen lan doc it hon la lan doc bi che."""
    return 2 * len(completed) + len(components)


def held_items(units: Any, bench: Any = ()) -> tuple[list[str], list[str]]:
    """(do da ghep, manh) dang cam: tren cac tuong + tren thanh do chua lap.
    Bo do ngau nhien cua Gang Dao Tac."""
    items = [i for u in units
             for i in ([THIEFS_GLOVES] if THIEFS_GLOVES in u.items else u.items)] + list(bench)
    return ([i for i in items if not i.startswith(COMPONENT_PREFIX)],
            [i for i in items if i.startswith(COMPONENT_PREFIX)])


@dataclass
class ItemTracker:
    reader: Any                                    # UnitItemReader-like: .read(image) -> [UnitItems]
    every_s: float = 5.0
    # Giu lan doc NHIEU do nhat trong cua so nay (bang nhau: lan muon nhat). Lan doc ngay
    # sau giao tranh hay bi che mat vai o (minh_07 4-1: 6 thay vi 8 mon ghep quy ra manh).
    window_s: float = 60.0
    # Co thanh mau do -> giao tranh / dang xem nha khac: khong phai do cua minh luc chuan bi.
    in_combat: Callable[[Any], bool] | None = None
    # Thanh do chua lap o mep trai: image -> [apiName].
    bench: Callable[[Any], list[str]] | None = None
    # So o do tren thanh do co do nhung khong nhan ra, cua lan `bench` vua goi (de bao items_partial).
    bench_unknown: Callable[[], int] | None = None
    completed: list[str] = field(default_factory=list)
    components: list[str] = field(default_factory=list)
    uncertain: int = 0
    seen: bool = False                             # da doc duoc it nhat mot lan trong van
    last_ms: float | None = None
    _last_t: float = float("-inf")
    _reads: list = field(default_factory=list)      # (t, completed, components, uncertain)

    def reset(self) -> None:
        self.completed, self.components, self.uncertain = [], [], 0
        self.seen = False
        self._last_t = float("-inf")
        self._reads = []

    def observe(self, image: Any, t: float) -> bool:
        """Doc neu da toi luot. True khi vua cap nhat."""
        if t - self._last_t < self.every_s:
            return False
        self._last_t = t
        t0 = time.perf_counter()
        try:
            if self.in_combat is not None and self.in_combat(image):
                return False
            units = self.reader.read(image)
            if not units:
                # Khong thay tuong minh (chuyen canh...): thanh do van hien nen
                # doc rieng no se de mat do tren tuong cua lan doc truoc.
                return False
            bench = self.bench(image) if self.bench is not None else []
        except Exception:                              # noqa: BLE001 - do la phu, khong lam hong vong lap
            return False
        finally:
            self.last_ms = (time.perf_counter() - t0) * 1000.0
        completed, components = held_items(units, bench)
        uncertain = sum(1 for u in units for c in u.cells if c.api_name is None)
        if self.bench_unknown is not None and self.bench is not None:
            uncertain += self.bench_unknown()
        self._reads = [r for r in self._reads if r[0] >= t - self.window_s]
        self._reads.append((t, completed, components, uncertain))
        _, self.completed, self.components, self.uncertain = max(
            self._reads, key=lambda r: (item_weight(r[1], r[2]), r[0]))
        self.seen = True
        return True

    def apply(self, state: Any) -> Any:
        """Ghi do da doc vao GameState (state tracker khong biet gi ve do).
        Chua doc lan nao thi danh dau `items` chua doc, khong coi la trang tay."""
        state.completed_items = list(self.completed)
        state.item_components = list(self.components)
        if not self.seen:
            state.unread = mark_items_unread(state.unread)
        elif self.uncertain and "items_partial" not in state.unread:
            # Con o khong nhan ra: diem van dung so da doc, cau ly do khong ke so mon.
            state.unread = (*state.unread, "items_partial")
        return state


def mark_items_unread(unread: tuple[str, ...]) -> tuple[str, ...]:
    return unread if "items" in unread else (*unread, "items")


def default_item_tracker(root: Any = ".") -> ItemTracker:
    """Bo doc that: icon CDragon + mau cat tu game (neu da co)."""
    from pathlib import Path  # noqa: PLC0415

    from ..vision.bench_items import bench_read  # noqa: PLC0415
    from ..vision.unit_items import UnitItemReader, find_health_bars  # noqa: PLC0415

    base = Path(root)
    reader = UnitItemReader(base / "data/item_icons", base / "data/item_templates")
    last_unknown = [0]

    def bench(image: Any) -> list[str]:
        names, last_unknown[0] = bench_read(image, reader)
        return names

    return ItemTracker(reader, in_combat=lambda image: bool(find_health_bars(image, own=False)),
                       bench=bench, bench_unknown=lambda: last_unknown[0])
