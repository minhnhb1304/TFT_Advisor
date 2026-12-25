"""Server HTTP cua replay web (docs/replay-web/server.md) - http.server, chi 127.0.0.1.

Cung kieu admin hub (`Reply`, `json_reply`) nhung tach rieng: hub la ban dieu khien ghi
du lieu, replay la cong cu xem. Server khong ghi gi ngoai `.cache/replay_web/` (qua service).

/video/<id> chi phat file DA MO qua /api/open (service giu bang id -> duong dan), co HTTP
Range de trinh duyet tua: 206 + Content-Range, doc theo khoi 1 MB, khong nap ca file.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import webbrowser
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from ..admin_hub.server import CONTENT_TYPES, NOT_FOUND, Reply, json_reply

ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "scripts" / "replay_web"
FONT_DIR = ROOT / "assets" / "fonts"
DEFAULT_PORT = 8772
CHUNK = 1 << 20
STATIC_SUFFIXES = (".html", ".css", ".js", ".json", ".png", ".svg", ".ico")
FONT_SUFFIXES = (".ttf", ".woff", ".woff2", ".otf")
TYPES = {**CONTENT_TYPES, ".svg": "image/svg+xml", ".ico": "image/x-icon", ".ttf": "font/ttf",
         ".otf": "font/otf", ".woff": "font/woff", ".woff2": "font/woff2",
         ".mp4": "video/mp4", ".webm": "video/webm", ".mkv": "video/x-matroska",
         ".mov": "video/quicktime", ".avi": "video/x-msvideo"}
API_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.\-]{0,119}$")
# Chong DNS rebinding: chi nhan Host la may nay. POST phai la JSON (trang khac khong gui duoc ma khong preflight).
LOCAL_HOSTS = ("127.0.0.1", "localhost")
MAX_BODY = 64 * 1024
VIDEO_ID = re.compile(r"^[0-9a-f]{12}$")


@dataclass(frozen=True)
class FileSpan:
    """Tra mot doan file (video): server stream theo khoi, khong doc het vao RAM."""

    path: Path
    start: int
    end: int                     # byte cuoi, tinh ca no
    size: int
    ctype: str
    partial: bool

    @property
    def length(self) -> int:
        return self.end - self.start + 1

    def headers(self) -> dict[str, str]:
        out = {"Accept-Ranges": "bytes", "Content-Length": str(self.length)}
        if self.partial:
            out["Content-Range"] = f"bytes {self.start}-{self.end}/{self.size}"
        return out


def parse_range(header: str | None, size: int) -> tuple[int, int] | None | str:
    """`Range: bytes=a-b` -> (dau, cuoi). None = khong co / khong ho tro / sai cu phap (tra ca file,
    RFC 9110 14.2: don vi la, nhieu doan, a > b deu bo qua); "bad" = 416 (khong thoa: a >= size, bytes=-0)."""
    if not header:
        return None
    m = re.fullmatch(r"\s*bytes=(\d*)-(\d*)\s*", header)
    if not m or (not m.group(1) and not m.group(2)):
        return None
    first, last = m.group(1), m.group(2)
    if first and last and int(last) < int(first):
        return None
    if not first:                                    # bytes=-N: N byte cuoi
        n = int(last)
        if n == 0 or size == 0:
            return "bad"
        return max(0, size - n), size - 1
    start = int(first)
    if start >= size:
        return "bad"
    end = min(int(last), size - 1) if last else size - 1
    return start, end


def safe_file(base: Path, name: str, suffixes: tuple[str, ...]) -> Path | None:
    """File ngay trong `base` (khong thu muc con, khong `..`), duoi cho phep."""
    name = unquote(name)
    if not name or "/" in name or "\\" in name or name.startswith("."):
        return None
    target = (base / name).resolve()
    if target.parent != base.resolve() or target.suffix.lower() not in suffixes or not target.is_file():
        return None
    return target


def _err(code: int, message: str) -> Reply:
    return json_reply(code, {"ok": False, "error": message})


class ReplayApp:
    """Bang route. `dispatch` tra `Reply` (nho) hoac `FileSpan` (video) - test goi thang khong can socket."""

    def __init__(self, service: Any, static_dir: Path = STATIC_DIR, font_dir: Path = FONT_DIR) -> None:
        self.service = service
        self.static_dir = static_dir
        self.font_dir = font_dir

    def dispatch(self, method: str, raw_path: str, body: Any = None, range_header: str | None = None):
        path = urlsplit(raw_path).path
        if method in ("GET", "HEAD"):
            return self._get(path, range_header)
        if method == "POST":
            return self._post(path, body if isinstance(body, dict) else {})
        return _err(405, "method not allowed")

    def _get(self, path: str, range_header: str | None):
        if path in ("/", "/index.html"):
            page = self.static_dir / "index.html"
            return Reply(200, page.read_bytes(), TYPES[".html"]) if page.is_file() else NOT_FOUND
        if path == "/api/status":
            return json_reply(200, self.service.status())
        if path == "/api/game":
            game = self.service.game()
            return json_reply(200, game) if game is not None else _err(404, "chưa mở video")
        if path == "/api/videos":
            return json_reply(200, {"videos": self.service.videos()})
        if path == "/api/readers":
            return json_reply(200, self.service.readers_json())
        if path == "/api/regions":
            return json_reply(200, self.service.regions_json())
        if path.startswith("/video/"):
            return self._video(path[len("/video/"):], range_header)
        if path.startswith("/icon/"):
            api = unquote(path[len("/icon/"):])
            if api.endswith(".png"):
                api = api[:-4]
            data = self.service.icon(api) if API_NAME.match(api) else None
            return Reply(200, data, TYPES[".png"], {"Cache-Control": "max-age=3600"}) if data else NOT_FOUND
        if path.startswith("/fonts/"):
            target = safe_file(self.font_dir, path[len("/fonts/"):], FONT_SUFFIXES)
        elif path == "/favicon.ico":
            return Reply(204, b"", "image/x-icon")
        else:
            target = safe_file(self.static_dir, path.lstrip("/"), STATIC_SUFFIXES)
        if target is None:
            return NOT_FOUND
        return Reply(200, target.read_bytes(), TYPES.get(target.suffix.lower(), "application/octet-stream"))

    def _video(self, video_id: str, range_header: str | None):
        path = self.service.video_path(video_id) if VIDEO_ID.match(video_id) else None
        if path is None or not Path(path).is_file():
            return NOT_FOUND
        path = Path(path)
        size = path.stat().st_size
        ctype = TYPES.get(path.suffix.lower(), "application/octet-stream")
        if size == 0:                                # FileSpan 0 byte se khai Content-Length 1
            return Reply(200, b"", ctype, {"Accept-Ranges": "bytes"})
        span = parse_range(range_header, size)
        if span == "bad":
            return Reply(416, b"", "text/plain", {"Content-Range": f"bytes */{size}", "Accept-Ranges": "bytes"})
        if span is None:
            return FileSpan(path, 0, max(0, size - 1), size, ctype, partial=False)
        return FileSpan(path, span[0], span[1], size, ctype, partial=True)

    def _post(self, path: str, payload: dict):
        if path == "/api/open":
            raw = payload.get("path")
            if not isinstance(raw, str) or not raw.strip():
                return _err(400, "thiếu `path`")
            reader = payload.get("card_reader")
            if reader is not None and not isinstance(reader, str):
                return _err(400, "`card_reader` phải là chuỗi")
            try:
                video = self.service.open(raw.strip().strip('"'), reader)
            except ValueError as exc:
                return _err(400, str(exc))
            return json_reply(200, {"ok": True, "video": video})
        if path == "/api/reader":
            reader = payload.get("card_reader")
            if not isinstance(reader, str):
                return _err(400, "thiếu `card_reader`")
            try:
                self.service.set_reader(reader)
            except ValueError as exc:
                return _err(400, str(exc))
            return json_reply(200, {"ok": True, "readers": self.service.readers_json()})
        if path == "/api/reread":
            screen = payload.get("screen")
            if isinstance(screen, bool) or not isinstance(screen, int):
                return _err(400, "`screen` phải là số nguyên (0-based)")
            if not self.service.reread(screen):
                return _err(400, f"không đọc lại được màn {screen} (không có màn, hoặc đang quét / phân tích)")
            return json_reply(200, {"ok": True})
        if path == "/api/rescan":
            if not self.service.rescan():
                return _err(400, "chưa mở video")
            return json_reply(200, {"ok": True})
        return _err(404, "không có endpoint này")


def make_handler(app: ReplayApp):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_args) -> None:          # noqa: D102 - im lang
            pass

        def _send(self, reply, head: bool = False) -> None:
            if isinstance(reply, FileSpan):
                self.send_response(206 if reply.partial else 200)
                self.send_header("Content-Type", reply.ctype)
                for key, value in reply.headers().items():
                    self.send_header(key, value)
                self.end_headers()
                if not head:
                    self._stream(reply)
                return
            self.send_response(reply.code)
            self.send_header("Content-Type", reply.ctype)
            self.send_header("Content-Length", str(len(reply.body)))
            if "Cache-Control" not in reply.headers:
                self.send_header("Cache-Control", "no-store")
            for key, value in reply.headers.items():
                self.send_header(key, value)
            self.end_headers()
            if not head:
                self.wfile.write(reply.body)

        def _stream(self, span: FileSpan) -> None:
            left = span.length
            try:
                with span.path.open("rb") as fh:
                    fh.seek(span.start)
                    while left > 0:
                        chunk = fh.read(min(CHUNK, left))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        left -= len(chunk)
            except (ConnectionError, OSError):          # trinh duyet huy yeu cau khi tua: binh thuong
                self.close_connection = True

        def _local(self) -> bool:
            host = (self.headers.get("Host") or "127.0.0.1").rsplit(":", 1)[0].strip("[]").lower()
            if host in LOCAL_HOSTS:
                return True
            self._send(_err(403, "Host không phải máy này"))
            return False

        def do_GET(self) -> None:                       # noqa: N802
            if self._local():
                self._send(app.dispatch("GET", self.path, range_header=self.headers.get("Range")))

        def do_HEAD(self) -> None:                      # noqa: N802
            if self._local():
                self._send(app.dispatch("HEAD", self.path, range_header=self.headers.get("Range")), head=True)

        def do_POST(self) -> None:                      # noqa: N802
            if not self._local():
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY:
                self.close_connection = True
                self._send(_err(400, "Content-Length sai"))
                return
            raw = self.rfile.read(length)
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                self._send(_err(415, "POST phải là application/json"))
                return
            try:
                payload = json.loads(raw or b"{}")
            except ValueError as exc:
                self._send(_err(400, f"JSON hỏng: {exc}"))
                return
            self._send(app.dispatch("POST", self.path, payload))

    return Handler


class _Server(ThreadingHTTPServer):
    """Trinh duyet bo ket noi giua chung (tua video huy yeu cau Range, tai lai trang) -> bo qua, khong in traceback."""

    def handle_error(self, request: Any, client_address: Any) -> None:
        if isinstance(sys.exc_info()[1], (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


def make_server(service: Any, port: int = DEFAULT_PORT, **kw: Any) -> ThreadingHTTPServer:
    server = _Server(("127.0.0.1", port), make_handler(ReplayApp(service, **kw)))
    server.daemon_threads = True
    return server


def serve(service: Any, port: int = DEFAULT_PORT, no_browser: bool = False) -> int:
    """Chay toi khi Ctrl+C."""
    server = make_server(service, port)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Replay web: {url}  (Ctrl+C để dừng)")
    if not no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nđã dừng.")
    finally:
        server.server_close()
        service.stop()
    return 0
