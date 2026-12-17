"""Server HTTP dung chung cho admin hub va 4 trang duyet (docs/admin-hub/overview.md).

Moi trang duyet la mot `Feature` gan vao mot tien to URL. Chay rieng thi tien to la "/",
chay trong hub thi la "/review/<ten>/". Trang HTML dung duong dan tuong doi (`api/state`,
`file/...`) nen chay duoc o ca hai cho.

Route co san cho moi feature (duoi tien to):
    GET  ""  | "index.html"   -> trang HTML cua feature
    GET  "api/state"          -> feature.state()
    GET  "file/<relpath>"     -> file trong repo, chi duoi trong `feature.file_suffixes`
    GET  "api/lock"           -> {"write_lock": ly do khoa hoac null} (trang hien huy hieu khoa)
    GET  "/_hub/<file>"       -> file dung chung trong HUB_ASSETS (tokens.css, lock.js, page.js, autocomplete.js)
    POST "api/save"           -> feature.save(payload), giu khoa ghi rieng cua feature; 423 neu
                                 `feature.write_lock` tu choi (dong bang / held-out da cham)
    con lai                   -> feature.get(sub, query) / feature.post(sub, payload)
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import webbrowser
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, unquote, urlsplit

from src.admin_hub.guard import load_freeze

ROOT = Path(__file__).resolve().parents[2]
LOCAL_HOSTS = ("127.0.0.1", "localhost")     # chan DNS rebinding (audit C7)
MAX_BODY = 4 * 1024 * 1024                   # tran body POST; file nhan lon nhat chi vai trăm KB (audit C7)
HUB_ASSET_DIR = ROOT / "scripts" / "admin_hub"
# File dung chung cho hub + trang duyet, phuc vu o /_hub/<ten> (ca khi trang chay rieng o "/")
HUB_ASSETS = ("tokens.css", "lock.js", "page.js", "autocomplete.js")

CONTENT_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
}


@dataclass
class Reply:
    code: int
    body: bytes
    ctype: str
    headers: dict[str, str] = field(default_factory=dict)


def json_reply(code: int, data) -> Reply:
    return Reply(code, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                 "application/json; charset=utf-8")


def text_reply(code: int, text: str) -> Reply:
    return Reply(code, text.encode("utf-8"), "text/plain; charset=utf-8")


NOT_FOUND = text_reply(404, "not found")


def repo_file(relpath: str, suffixes: tuple[str, ...], root: Path = ROOT) -> Reply:
    """Tra file trong repo; chan `..`, duong dan tuyet doi va duoi khong cho phep."""
    target = (root / unquote(relpath)).resolve()
    root = root.resolve()
    if root not in target.parents or target.suffix.lower() not in suffixes or not target.is_file():
        return NOT_FOUND
    return Reply(200, target.read_bytes(), CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream"))


def atomic_write_json(path: Path, data, indent: int | None = 1) -> None:
    """Ghi JSON qua file tam cung thu muc roi `replace`: khong bao gio de file do dang."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=indent)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def freeze_message(freeze: dict) -> str:
    return (f"Đang khoá dữ liệu ở patch {freeze.get('patch') or '?'} ({freeze.get('file')}): "
            f"{freeze.get('reason') or ''} Trang này ghi dữ liệu tri thức nên không lưu được. "
            f"Muốn mở khoá phải sửa tay {freeze.get('file')} rồi khởi động lại hub.")


class Feature:
    """Mot trang duyet. Lop con dat `name`, `title`, `page` va viet `state`/`save`."""

    name = ""
    title = ""
    page: Path
    file_suffixes: tuple[str, ...] = (".png",)
    knowledge = False      # True: luu ghi du lieu tri thuc (engine doc) -> bi khoa khi dong bang

    def __init__(self) -> None:
        self.lock = threading.Lock()

    def state(self) -> dict:
        raise NotImplementedError

    def save(self, payload) -> dict:
        """Tra dict cho trang (`ok`, `message`/`errors`). Server da giu `self.lock`."""
        raise NotImplementedError

    def write_lock(self, freeze: dict) -> str | None:
        """Ly do tu choi luu (None = duoc luu). Server kiem truoc moi `save`."""
        if self.knowledge and freeze.get("frozen"):
            return freeze_message(freeze)
        return None

    def get(self, sub: str, query: dict[str, list[str]]) -> Reply | None:
        return None

    def post(self, sub: str, payload) -> Reply | None:
        return None

    def summary(self) -> dict:
        """Mot dong cho the o tab Duyet & gan nhan cua hub (vd so dong chua duyet)."""
        return {}


Resolver = Callable[[str], "tuple[str, Feature] | None"]
Route = Callable[[str, dict[str, list[str]], object], Reply]


class Router:
    """Bang route theo tien to. `routes` cua hub duoc thu truoc, roi den cac feature."""

    def __init__(self) -> None:
        self.mounts: list[tuple[str, Feature]] = []
        self.resolvers: list[Resolver] = []
        self.routes: dict[tuple[str, str], Route] = {}
        # Hub thay bang JobRunner.freeze (mo khoa chi co hieu luc sau khi khoi dong lai)
        self.freeze: Callable[[], dict] = lambda: load_freeze(ROOT)

    def mount(self, prefix: str, feature: Feature) -> None:
        if not prefix.endswith("/"):
            prefix += "/"
        # Gan lai cung tien to thi thay feature cu (hub nap lai trang sau khi ap ban duyet)
        self.mounts = [m for m in self.mounts if m[0] != prefix]
        self.mounts.append((prefix, feature))
        self.mounts.sort(key=lambda m: -len(m[0]))

    def add_resolver(self, resolver: Resolver) -> None:
        """Feature dung theo URL (vd /review/playtest/<stem>/): tra (tien to, feature) hoac None."""
        self.resolvers.append(resolver)

    def route(self, method: str, path: str, fn: Route) -> None:
        self.routes[(method, path)] = fn

    def find(self, path: str) -> tuple[str, Feature] | None:
        for prefix, feature in self.mounts:
            if path.startswith(prefix) or path + "/" == prefix:
                return prefix, feature
        for resolver in self.resolvers:
            hit = resolver(path)
            if hit:
                return hit
        return None

    def dispatch(self, method: str, raw_path: str, body: bytes = b"") -> Reply:
        parts = urlsplit(raw_path)
        path, query = parts.path, parse_qs(parts.query)
        payload = None
        if method == "POST":
            try:
                payload = json.loads(body or b"{}")
            except json.JSONDecodeError as exc:
                return json_reply(400, {"ok": False, "errors": [f"JSON hỏng: {exc}"]})
        if (method, path) in self.routes:
            return self.routes[(method, path)](path, query, payload)
        if method == "GET" and path.startswith("/_hub/") and path[len("/_hub/"):] in HUB_ASSETS:
            asset = HUB_ASSET_DIR / path[len("/_hub/"):]
            return Reply(200, asset.read_bytes(), CONTENT_TYPES[asset.suffix])
        if method == "GET" and path == "/favicon.ico":       # trang duyet khong co icon: khoi 404 o console
            return Reply(204, b"", "image/x-icon")
        hit = self.find(path)
        if not hit:
            return NOT_FOUND
        prefix, feature = hit
        if path + "/" == prefix:     # thieu "/" cuoi thi duong dan tuong doi se lech
            return Reply(301, b"", "text/plain", {"Location": prefix + (f"?{parts.query}" if parts.query else "")})
        sub = path[len(prefix):]
        if method == "GET":
            if sub in ("", "index.html"):
                return Reply(200, feature.page.read_bytes(), CONTENT_TYPES[".html"])
            if sub == "api/state":
                return json_reply(200, feature.state())
            if sub == "api/lock":
                return json_reply(200, {"write_lock": feature.write_lock(self.freeze())})
            if sub.startswith("file/"):
                return repo_file(sub[len("file/"):], feature.file_suffixes)
            return feature.get(sub, query) or NOT_FOUND
        if sub == "api/save":
            reason = feature.write_lock(self.freeze())
            if reason:
                return json_reply(423, {"ok": False, "locked": True, "error": reason, "errors": [reason]})
            with feature.lock:
                return json_reply(200, feature.save(payload))
        return feature.post(sub, payload) or json_reply(404, {"ok": False, "errors": ["không có endpoint này"]})


def make_handler(router: Router):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args) -> None:      # noqa: D102 - im lang, khong spam console
            pass

        def _reply(self, reply: Reply) -> None:
            self.send_response(reply.code)
            self.send_header("Content-Type", reply.ctype)
            self.send_header("Content-Length", str(len(reply.body)))
            self.send_header("Cache-Control", "no-store")
            for key, value in reply.headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(reply.body)

        def _local(self) -> bool:
            # Chi nhan Host la may nay: chan DNS rebinding doc phan hoi (audit C7).
            host = (self.headers.get("Host") or "127.0.0.1").rsplit(":", 1)[0].strip("[]").lower()
            if host in LOCAL_HOSTS:
                return True
            self._reply(json_reply(403, {"ok": False, "errors": ["Host không phải máy này"]}))
            return False

        def do_GET(self) -> None:                   # noqa: N802
            if self._local():
                self._reply(router.dispatch("GET", self.path))

        def do_POST(self) -> None:                  # noqa: N802
            if not self._local():
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 <= length <= MAX_BODY:
                self.close_connection = True       # khong doc body qua lon (audit C7)
                self._reply(json_reply(413, {"ok": False, "errors": ["body quá lớn hoặc Content-Length sai"]}))
                return
            body = self.rfile.read(length)
            # Bat buoc application/json: text/plain tu trang web la khong can preflight nen la CSRF (audit C7).
            if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
                self._reply(json_reply(415, {"ok": False, "errors": ["POST phải là application/json"]}))
                return
            self._reply(router.dispatch("POST", self.path, body))

    return Handler


def serve(router: Router, port: int, banner: str, open_path: str = "/", no_browser: bool = False) -> int:
    """Chay server chi tren 127.0.0.1 toi khi Ctrl+C."""
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(router))
    url = f"http://127.0.0.1:{port}{open_path}"
    print(banner.format(url=url))
    if not no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nđã dừng.")
    finally:
        server.server_close()
    return 0


def serve_feature(feature: Feature, port: int, banner: str, no_browser: bool = False) -> int:
    """Chay rieng mot trang duyet o goc "/" (cach chay cu cua scripts/review_*.py)."""
    router = Router()
    router.mount("/", feature)
    return serve(router, port, banner, no_browser=no_browser)
