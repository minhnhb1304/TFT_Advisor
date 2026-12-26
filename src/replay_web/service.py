"""ReplayService: mo video, quet, phan tich ca van, cache dia - khong Qt (docs/replay-web/service.md).

`LiveSession` khong an toan da luong, nen MOI lenh (mo, doc lai, quet lai) di qua MOT luong
lam viec + hang doi. Server chi doc trang thai (`status`, `game`) duoi khoa; dict cua mot
man da cong bo khong bao gio bi sua tai cho (luon thay bang dict moi).

Phan tich ca van dung chung vong lap voi replay PyQt (`replay.batch.screen_events`), nen
ket qua giong `worker._run_batch`. "Ban chon" lay nhu cua so PyQt: nhan truoc, dai icon sau
(`ChoiceSource`); loi da cam moi tu `Idle` -> cham lai man duoc gan.
"""

from __future__ import annotations

import hashlib
import json
import queue
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import cv2

from ..admin_hub.server import atomic_write_json
from ..capture.regions import ScreenRegions
from ..game_state.state_tracker import HUD_TRACKED_FIELDS
from ..live.events import AdviceReady
from ..replay.batch import native_fps, screen_events
from ..eval import heldout_lock
from ..replay.choice_source import DEFAULT_LABEL_DIR, ChoiceSource, plan_key_for_route
from ..replay.scan import ScreenMarker, find_screens
from ..utils.paths import video_dir
from . import serialize
from .alt import Phraser

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / ".cache" / "replay_web"
ICON_DIR = ROOT / "data" / "augment_icons"
# icon chi de hien thi (scripts/fetch_web_icons.py), bo nhan dien loi khong doc thu muc nay
WEB_ICON_DIR = ROOT / "data" / "augment_icons_web"
SCHEMA_VERSION = 3  # 3: guess_ev - doan truoc cham tren moc doc du 3 the
VIDEO_SUFFIXES = (".mp4", ".mkv", ".avi", ".mov", ".webm")
# Thu muc record da biet (scripts/eval_held_augments.py, draft_playtest_labels.py): tim video theo ten trong nhan.
VIDEO_DIRS = (video_dir(), Path("D:/tft_records"))
# Codec trinh duyet phat duoc (fourcc cua cv2, chu thuong).
BROWSER_CODECS = ("h264", "avc1", "avc3", "x264", "vp09", "vp80", "vp90", "av01")
RECENT_MAX = 12
CARD_READERS = ("ocr", "hybrid", "gemini")


def has_gemini_key() -> bool:
    """Co GEMINI_API_KEY / GOOGLE_API_KEY (bien moi truong hoac .env)? Khong bao gio tra gia tri key."""
    from ..utils.env import describe, load_env  # noqa: PLC0415

    load_env()
    return any(describe(("GEMINI_API_KEY", "GOOGLE_API_KEY")).values())

Scanner = Callable[[str, Callable[[float, str], None], Callable[[], bool]], list]
SessionFactory = Callable[[str, "str | None"], Any]


@dataclass(frozen=True)
class VideoInfo:
    id: str
    path: Path
    size: tuple[int, int]
    fps: float
    duration: float
    fourcc: str
    patch: str | None

    @property
    def codec_ok(self) -> bool:
        return self.fourcc.lower() in BROWSER_CODECS

    def to_json(self) -> dict:
        hint = "" if self.codec_ok else (
            f"Trình duyệt không phát được codec '{self.fourcc}'. Chuyển sang H.264: "
            f'ffmpeg -i "{self.path}" -c:v libx264 -crf 18 -c:a copy "{self.path.with_suffix("")}_h264.mp4"')
        return {"id": self.id, "video": self.path.name, "path": str(self.path), "size": list(self.size),
                "fps": self.fps, "duration": self.duration, "fourcc": self.fourcc,
                "codec_ok": self.codec_ok, "codec_hint": hint, "patch": self.patch}


def video_key(path: Path) -> str:
    """sha1(duong dan + kich thuoc + mtime), 12 ky tu: doi file thi cache tu het gia tri."""
    st = path.stat()
    raw = f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


# (duong dan tuyet doi) -> (mtime_ns, kich thuoc, sha1 noi dung): mo lai video khong phai doc lai hang nghin icon
_DIGESTS: dict[str, tuple[int, int, str]] = {}


def _file_digest(path: Path) -> str | None:
    try:
        st = path.stat()
        key = str(path)
        hit = _DIGESTS.get(key)
        if hit and hit[0] == st.st_mtime_ns and hit[1] == st.st_size:
            return hit[2]
        digest = hashlib.sha1(path.read_bytes()).hexdigest()
    except OSError:
        return None
    _DIGESTS[key] = (st.st_mtime_ns, st.st_size, digest)
    return digest


def inputs_fingerprint(label: Path | None, root: Path = ROOT) -> str:
    """sha1(duong dan tuong doi + NOI DUNG) cua moi thu lam doi ket qua ngoai video: code `src/`, `config/`,
    du lieu `data/*` (file cap 1) + `data/patches/` + thu muc icon/template, va file nhan cua video (`picked`).
    Chi doi noi dung moi doi cache: git checkout / cham file (doi mtime) khong lam mat cache."""
    files = [*root.glob("src/**/*.py"), *root.glob("config/*"), *root.glob("data/*"),
             *root.glob("data/patches/**/*"), *root.glob("data/reason_llm/*"),
             *root.glob("data/item_icons/**/*"), *root.glob("data/item_templates/**/*"),
             *root.glob("data/augment_icons/**/*")]
    entries = [(f.relative_to(root).as_posix(), f) for f in files]
    if label is not None:
        entries.append((f"label/{label.name}", label))
    h = hashlib.sha1()
    for rel, f in sorted(entries):
        if not f.is_file():
            continue
        digest = _file_digest(f)
        if digest is not None:
            h.update(f"{rel}|{digest};".encode("utf-8"))
    return h.hexdigest()[:12]


def probe(path: str | Path, patch: str | None = None) -> VideoInfo:
    """Doc thong tin video bang cv2. Sai duoi / khong ton tai / khong mo duoc -> ValueError."""
    if str(path).startswith(("\\\\", "//")):          # UNC: stat se mo ket noi SMB toi may khac
        raise ValueError(f"không nhận đường dẫn mạng: {path}")
    path = Path(path)
    if path.suffix.lower() not in VIDEO_SUFFIXES:
        raise ValueError(f"không phải file video ({', '.join(VIDEO_SUFFIXES)}): {path.name}")
    if not path.is_file():
        raise ValueError(f"không thấy file: {path}")
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise ValueError(f"cv2 không mở được video: {path}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 60.0
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        code = int(cap.get(cv2.CAP_PROP_FOURCC))
    finally:
        cap.release()
    fourcc = code.to_bytes(4, "little").decode("ascii", "replace").strip("\x00 ")
    return VideoInfo(video_key(path), path.resolve(), size, fps, frames / fps if fps else 0.0, fourcc, patch)


class ReplayService:
    """Mot video tai mot thoi diem. Moi viec nang chay trong luong lam viec."""

    def __init__(self, *, regions_path: str | Path = "config/screen_regions.yaml", card_reader: str = "ocr",
                 analysis_fps: float = 5.0, patch: str | None = "auto", cache_dir: str | Path = CACHE_DIR,
                 label_dir: str | Path = DEFAULT_LABEL_DIR, icon_dir: str | Path = ICON_DIR,
                 web_icon_dir: str | Path | None = WEB_ICON_DIR,
                 video_dirs: tuple[Path, ...] = VIDEO_DIRS,
                 session_factory: SessionFactory | None = None, scanner: Scanner | None = None,
                 gemini_available: Callable[[], bool] | None = None, trust_cache: bool = False) -> None:
        self.regions = ScreenRegions.load(ROOT / regions_path if not Path(regions_path).is_absolute()
                                          else regions_path)
        self.card_reader = card_reader
        self.trust_cache = trust_cache              # --trust-cache: nap cache cu du dau van tay doi (pill ghi 'cache cu')
        self._stale = False
        self._gemini_available = gemini_available or has_gemini_key
        self.analysis_fps = analysis_fps
        self.patch_mode = patch
        self.cache_dir = Path(cache_dir)
        self._read_ts: dict[int, dict[str, float]] = {}
        self._phraser: Any = None                   # Phraser (cau Gemini tu cache) khi phrasing.replay_rewrite bat
        self.label_dir = Path(label_dir)
        self.icon_dir = Path(icon_dir)
        self.web_icon_dir = Path(web_icon_dir) if web_icon_dir else None
        self.video_dirs = tuple(Path(d) for d in video_dirs)
        self._session_factory = session_factory or self._default_session
        self._scanner = scanner or self._default_scan
        self._sessions: dict[tuple[str | None, str], Any] = {}
        self._lock = threading.RLock()
        self._queue: queue.Queue = queue.Queue()
        self._gen = 0
        self._video: VideoInfo | None = None
        self._opened: dict[str, Path] = {}
        self._markers: list[ScreenMarker] = []
        self._screens: list[dict] = []
        self._status = {"phase": "idle", "done": 0, "total": 0, "message": "Chưa mở video"}
        self._icons: dict[str, bytes] = {}
        self._route: str | None = None
        self._thread = threading.Thread(target=self._loop, name="replay-web", daemon=True)
        self._thread.start()

    # -- API cho server (goi tu luong HTTP) -----------------------------------

    def readers_json(self) -> dict:
        """Bo doc the hien tai + co key Gemini hay chua (trang tat 2 lua chon Gemini khi chua co)."""
        return {"current": self.card_reader, "available": list(CARD_READERS), "gemini": self._gemini_available()}

    def _check_reader(self, card_reader: str) -> None:
        if card_reader not in CARD_READERS:
            raise ValueError(f"bộ đọc thẻ không hợp lệ: {card_reader!r} (chọn {', '.join(CARD_READERS)})")
        if card_reader != "ocr" and not self._gemini_available():
            raise ValueError("chưa có GEMINI_API_KEY")

    def set_reader(self, card_reader: str) -> dict | None:
        """Doi bo doc the. Dang mo video thi mo lai video do (nap cache cua bo doc moi, khong co thi phan tich);
        chua mo thi chi nho cho lan mo sau (None). ValueError neu bo doc khong hop le / thieu key."""
        self._check_reader(card_reader)
        with self._lock:
            path = self._video.path if self._video else None
            if path is None:
                self.card_reader = card_reader
        return self.open(path, card_reader) if path is not None else None

    def open(self, path: str | Path, card_reader: str | None = None) -> dict:
        """Mo video, cap `id`; luong lam viec nap cache hoac quet + phan tich. ValueError neu duong dan
        sai hoac bo doc khong hop le. `card_reader` doi bo doc cho video nay (va cac video sau)."""
        if card_reader is not None:
            self._check_reader(card_reader)
        path = Path(path)
        patch = self._resolve_patch(path)
        info = probe(path, patch)
        label = ChoiceSource.for_video(info.path, self.label_dir).label
        with self._lock:
            self._gen += 1
            self._video = info
            self._opened[info.id] = info.path
            self._route = label.route if label else None
            self._markers, self._screens = [], []
            self._stale = False
            self._set_status("scanning", 0, 0, "Đang mở video…")
            gen = self._gen
            if card_reader is not None:
                self.card_reader = card_reader
        self._remember_recent(info.path)
        self._queue.put(("open", gen, None))
        return info.to_json()

    def reread(self, index: int) -> bool:
        """F3: phan tich lai mot man. False neu chua co video / chi so sai / dang quet, phan tich."""
        with self._lock:
            if (self._video is None or not 0 <= index < len(self._markers)
                    or self._status["phase"] in ("scanning", "analyzing")):
                return False
            self._screens[index] = {**self._screens[index], "status": "pending", "events": []}
            # dat trang thai ngay: trang hoi /api/status lien sau POST, thay "ready" cu se thoi polling
            self._set_status("analyzing", 0, 1, f"Chờ đọc lại màn {self._markers[index].label}…")
            self._queue.put(("reread", self._gen, index))
        return True

    def rescan(self) -> bool:
        """Xoa cache cua video dang mo, quet + phan tich lai tu dau."""
        with self._lock:
            if self._video is None:
                return False
            self._gen += 1
            self.cache_path(self._video).unlink(missing_ok=True)
            self._markers, self._screens = [], []
            self._stale = False
            self._set_status("scanning", 0, 0, "Đang quét lại…")
            self._queue.put(("open", self._gen, None))
        return True

    def status(self) -> dict:
        with self._lock:
            return {**self._status, "video": self._video.id if self._video else None, "stale": self._stale}

    def game(self) -> dict | None:
        """JSON toan van, ca man dang do. None = chua mo video."""
        with self._lock:
            if self._video is None:
                return None
            info, screens, route = self._video, list(self._screens), self._route
        return {
            "schema": SCHEMA_VERSION,
            **info.to_json(),
            "card_reader": self.card_reader,
            "analysis_fps": self.analysis_fps,
            "plan_route": route,
            "plan_key": plan_key_for_route(route) if route else None,
            "heldout_locked": heldout_lock.heldout_locked(info.path.stem),
            "heldout_note": heldout_lock.LOCK_NOTE,
            "screens": screens,
            "summary": serialize.summary_json(
                [(serialize.choice_from_json(s.get("choice")), s["open_s"]) for s in screens]),
        }

    def video_path(self, video_id: str) -> Path | None:
        """Chi file da mo qua `open` - khong bao gio nhan duong dan tu URL."""
        with self._lock:
            return self._opened.get(video_id)

    def icon(self, api_name: str) -> bytes | None:
        for folder in self._icon_dirs():
            path = folder / f"{api_name}.png"
            if path.is_file():
                return path.read_bytes()
        with self._lock:
            return self._icons.get(api_name)

    def _icon_dirs(self) -> tuple[Path, ...]:
        # icon goc truoc, roi icon chi de hien thi
        return (self.icon_dir,) + ((self.web_icon_dir,) if self.web_icon_dir else ())

    def regions_json(self) -> dict:
        """O the / nut doi cua man chon loi, ti le 0..1 cua KHUNG video dang mo (da quy doi diem neo)."""
        with self._lock:
            width, height = self._video.size if self._video else (1920, 1080)
        out: dict[str, Any] = {"size": [width, height]}
        for kind in ("card_text", "reroll"):
            boxes = []
            for i in range(3):
                left, top, right, bottom = self.regions.region("augment_select", f"{kind}_{i}").to_pixels(width, height)
                boxes.append({"x": left / width, "y": top / height, "w": (right - left) / width,
                              "h": (bottom - top) / height})
            out[kind] = boxes
        return out

    def videos(self) -> list[dict]:
        """Video da biet: tu file nhan `data/eval/playtest/*.json` + video mo gan day."""
        out: dict[str, dict] = {}
        for path in self._recent():
            out[path.name] = {"video": path.name, "path": str(path), "exists": path.is_file(),
                              "labelled": False, "recent": True}
        for label in sorted(self.label_dir.glob("*.json")) if self.label_dir.is_dir() else []:
            try:
                name = json.loads(label.read_text(encoding="utf-8")).get("video") or f"{label.stem}.mp4"
            except (OSError, ValueError, AttributeError):
                continue
            found = out.get(name) or {"video": name, "path": None, "exists": False, "recent": False}
            if not found["exists"]:
                hit = next((d / name for d in self.video_dirs if (d / name).is_file()), None)
                found.update(path=str(hit) if hit else None, exists=hit is not None)
            out[name] = {**found, "labelled": True}
        return sorted(out.values(), key=lambda v: (not v["recent"], v["video"]))

    def stop(self) -> None:
        with self._lock:
            self._gen += 1
        self._queue.put(None)
        self._thread.join(timeout=5.0)

    def wait_idle(self, timeout: float = 30.0) -> bool:
        """Cho hang doi rong va luong lam viec xong viec (test / script)."""
        done = threading.Event()
        self._queue.put(("ping", None, done))
        return done.wait(timeout)

    def cache_path(self, info: VideoInfo) -> Path:
        return self.cache_dir / f"{info.path.stem}-{info.id}-{self.card_reader}.json"      # moi bo doc 1 cache

    # -- luong lam viec --------------------------------------------------------

    def _loop(self) -> None:
        while True:
            cmd = self._queue.get()
            if cmd is None:
                return
            name, gen, arg = cmd
            if name == "ping":
                arg.set()
                continue
            if gen != self._gen:
                continue                                    # lenh cua video / lan quet cu
            try:
                if name == "open":
                    self._do_open(gen)
                elif name == "reread":
                    self._do_analyze(gen, only=arg)
            except Exception as exc:                        # noqa: BLE001 - loi mot video khong duoc giet luong
                with self._lock:
                    if gen == self._gen:
                        self._set_status("error", 0, 0, f"lỗi: {exc}")

    def _cancelled(self, gen: int) -> Callable[[], bool]:
        return lambda: gen != self._gen

    def _do_open(self, gen: int) -> None:
        with self._lock:
            if gen != self._gen:
                return
            info = self._video
        if self._load_cache(info, gen):
            return
        self._set_status("scanning", 0, 100, "Đang quét video tìm màn chọn lõi…")

        def progress(fraction: float, message: str) -> None:
            if gen == self._gen:
                self._set_status("scanning", int(fraction * 100), 100, message)

        markers = list(self._scanner(str(info.path), progress, self._cancelled(gen)))
        with self._lock:
            if gen != self._gen:
                return
            self._markers = markers
            self._screens = [self._screen_stub(i, m) for i, m in enumerate(markers)]
        if not markers:
            self._set_status("ready", 0, 0, "Không thấy vòng chọn lõi nào")
            return
        self._do_analyze(gen)

    def _do_analyze(self, gen: int, only: int | None = None) -> None:
        """Chay cac man qua session nhu `worker._run_batch`. `only` = doc lai man do: van chay tu man 0
        (dung lai loi da cam - tua lui la van moi), nhung chi cong bo ket qua cua man `only`."""
        with self._lock:
            if gen != self._gen:
                return
            info, markers = self._video, list(self._markers)
        cancelled = self._cancelled(gen)
        session = self._session(info)
        session.set_source(info.path.stem)
        session.force_refresh()
        self._phraser = Phraser.load(info.path.stem)
        rarity_of = _rarity_of(session)
        choices = ChoiceSource.for_video(info.path, self.label_dir)
        stage_screen: dict[str, int] = {}
        read_t: dict[str, float] = {}               # giay doc HUD thanh cong gan nhat cua tung truong
        self._read_ts = {}                          # id(moc) -> ban chup read_t luc moc ra
        events: list[list[Any]] = [[] for _ in markers]
        held_after: list[list[str]] = [[] for _ in markers]
        held_seen: set[str] = set()
        last = len(markers) - 1 if only is None else only
        publish = (lambda j: True) if only is None else (lambda j: j == only)
        total = len(markers) if only is None else 1

        cap = cv2.VideoCapture(str(info.path))
        native = native_fps(cap)
        stride = max(1, round(native / self.analysis_fps))
        opened = cap.isOpened()
        try:
            for i, marker in enumerate(markers[:last + 1]):
                if cancelled() or not opened:
                    break
                if only is None:
                    self._set_status("analyzing", i, total, f"Đang phân tích {i + 1}/{total} màn ({marker.label})")
                else:
                    self._set_status("analyzing", 0, 1, f"Đọc lại màn {markers[only].label}: "
                                                        f"chạy lại từ đầu ({i + 1}/{only + 1})")
                if publish(i):
                    self._publish(gen, i, events[i], choices, held_after[i], rarity_of, "analyzing")
                for event in screen_events(session, cap, native, stride, marker, f"replay:{info.path.stem}",
                                           cancelled):
                    if isinstance(event, AdviceReady):
                        events[i].append(event)
                        self._read_ts[id(event)] = dict(read_t)
                        choices.note_screen(event.stage)
                        stage_screen[event.stage] = i
                        self._remember_icons(event)
                        if publish(i):
                            self._publish(gen, i, events[i], choices, held_after[i], rarity_of, "analyzing")
                        continue
                    held_after[i] = list(getattr(event.state, "augments", None) or [])
                    for f in HUD_TRACKED_FIELDS:
                        if f not in event.stale_fields and f not in event.never_seen:
                            read_t[f] = event.t
                    for api in held_after[i]:
                        if api in held_seen:
                            continue
                        held_seen.add(api)
                        stage = choices.note_held(api)
                        j = stage_screen.get(stage) if stage else None
                        if j is not None and publish(j):
                            self._publish(gen, j, events[j], choices, held_after[j], rarity_of,
                                          "done" if j != i else "analyzing")
                if cancelled():
                    break
                if publish(i):
                    self._publish(gen, i, events[i], choices, held_after[i], rarity_of, "done")
        finally:
            cap.release()
        if cancelled():
            return
        if not opened:
            self._set_status("error", 0, 0, f"cv2 không mở được video: {info.path}")
            return
        game = self.game()
        self._set_status("ready", total, total, game["summary"]["text"] if game else "")
        if game is not None:
            atomic_write_json(self.cache_path(info), {"schema": SCHEMA_VERSION, "patch": info.patch,
                                                      "inputs": self._inputs(info),
                                                      "card_reader": self.card_reader,
                                                      "analysis_fps": self.analysis_fps, "game": game}, indent=None)

    def _publish(self, gen: int, i: int, events: list[Any], choices: ChoiceSource, held: list[str],
                 rarity_of: Callable[[str], int | None], status: str) -> None:
        with self._lock:
            markers = self._markers
        marker = markers[i] if i < len(markers) else None
        if marker is None:
            return
        pick = choices.pick_for(events[-1].t, events[-1].stage) if events else None
        reads = self._read_ts
        moc = [serialize.event_json(e, serialize.judge(e, choices.pick_for(e.t, e.stage)), rarity_of,
                                    reads.get(id(e)), self._phraser) for e in events]
        final = moc[-1]["choice"] if moc else None
        # doan truoc cham tren moc doc du 3 the (audit UI 2026-12-26 #3: moc 0 con o chua doc -> o duy nhat co diem thanh #1)
        guess_ev = serialize.first_read(events) if events else 0
        guess = serialize.guess_json(events[guess_ev], serialize.choice_from_json(final)) if events else None
        screen = {**self._screen_stub(i, marker),
                  "stage": marker.stage or (events[-1].stage if events else ""),
                  "status": status,
                  "picked": (pick.api_name or None) if pick else None,   # khoa held-out: api rong -> None
                  "pick_source": pick.source if pick else "none",
                  "choice": final,
                  "guess": guess,
                  "guess_ev": guess_ev,
                  "band": final["band"] if final else None,
                  "held_after": list(held),
                  "events": moc}
        with self._lock:
            if gen == self._gen and i < len(self._screens):
                self._screens[i] = screen

    # -- phu tro ---------------------------------------------------------------

    @staticmethod
    def _screen_stub(i: int, marker: ScreenMarker) -> dict:
        return {"index": i, "stage": marker.stage, "open_s": marker.open_s, "close_s": marker.close_s,
                "label": marker.label, "status": "pending", "picked": None, "pick_source": "none",
                "choice": None, "guess": None, "band": None, "held_after": [], "events": []}

    def _set_status(self, phase: str, done: int, total: int, message: str) -> None:
        with self._lock:
            self._status = {"phase": phase, "done": done, "total": total, "message": message}

    def _load_cache(self, info: VideoInfo, gen: int) -> bool:
        path = self.cache_path(info)
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if (data.get("schema") != SCHEMA_VERSION or data.get("patch") != info.patch
                or data.get("card_reader") != self.card_reader or data.get("analysis_fps") != self.analysis_fps):
            return False
        inputs = self._inputs(info)
        stale = data.get("inputs") != inputs
        # tin cache: bo qua dau van tay code/du lieu, nhung van bo neu doi trang thai khoa held-out
        if stale and not (self.trust_cache and str(data.get("inputs", "")).endswith("|heldout-locked")
                          == inputs.endswith("|heldout-locked")):
            return False
        screens = data["game"]["screens"]
        with self._lock:
            if gen != self._gen:
                return True
            self._markers = [ScreenMarker(s["open_s"], s["close_s"], s.get("stage", "")) for s in screens]
            self._screens = screens
            self._stale = stale
        self._set_status("ready", len(screens), len(screens),
                         ("Nạp từ cache cũ · " if stale else "Nạp từ cache · ") + data["game"]["summary"]["text"])
        return True

    def _inputs(self, info: VideoInfo) -> str:
        label = self.label_dir / f"{info.path.stem}.json"
        fingerprint = inputs_fingerprint(label if label.is_file() else None)
        # video held-out chua cham: cache ban co the con lua chon/khop-lech cu -> buoc phan tich lai
        return fingerprint + ("|heldout-locked" if heldout_lock.heldout_locked(info.path.stem) else "")

    def _resolve_patch(self, path: Path) -> str | None:
        if self.patch_mode != "auto":
            return self.patch_mode
        from ..eval.dataset_split import data_patch_for

        return data_patch_for(path.stem)

    def _session(self, info: VideoInfo) -> Any:
        key = (info.patch, self.card_reader)
        if key not in self._sessions:
            self._sessions[key] = self._session_factory(str(info.path), info.patch)
        return self._sessions[key]

    def _default_session(self, video: str, patch: str | None) -> Any:
        from ..knowledge.name_index import NameIndex
        from ..replay.session_factory import build_session
        from ..utils.settings import Settings

        settings = Settings.load().for_patch(patch)
        return build_session(self.regions, settings, NameIndex.load(settings.path("name_index")),
                             self.card_reader, source_id=Path(video).stem)

    def _default_scan(self, video: str, progress: Callable[[float, str], None],
                      cancelled: Callable[[], bool]) -> list[ScreenMarker]:
        return find_screens(video, self.regions, progress=progress, cancelled=cancelled)

    def _remember_icons(self, event: Any) -> None:
        """Icon cat tu the (giu trong RAM) cho loi chua co file `data/augment_icons/<api>.png`."""
        for api, image in (getattr(event, "card_icons", None) or {}).items():
            if not api or image is None or api in self._icons or any((d / f"{api}.png").is_file() for d in self._icon_dirs()):
                continue
            ok, png = cv2.imencode(".png", image)
            if ok:
                with self._lock:
                    self._icons[api] = png.tobytes()

    def _recent(self) -> list[Path]:
        try:
            return [Path(p) for p in json.loads((self.cache_dir / "recent.json").read_text(encoding="utf-8"))]
        except (OSError, ValueError, TypeError):
            return []

    def _remember_recent(self, path: Path) -> None:
        items = [str(path)] + [str(p) for p in self._recent() if str(p) != str(path)]
        try:
            atomic_write_json(self.cache_dir / "recent.json", items[:RECENT_MAX])
        except OSError:
            pass


def _rarity_of(session: Any) -> Callable[[str], int | None]:
    features = getattr(getattr(getattr(session, "advisor", None), "augment_advisor", None), "features", None)

    def rarity_of(api: str) -> int | None:
        feature = features.get(api) if features else None
        return getattr(feature, "tier", None)

    return rarity_of
