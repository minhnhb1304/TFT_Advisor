"""Server replay web (docs/replay-web/server.md): route, Range 206 dung byte, 404/400. Service GIA."""

from __future__ import annotations

import http.client
import json
import threading
from pathlib import Path

import pytest

from src.replay_web.server import FileSpan, ReplayApp, make_server, parse_range

VID = "0123456789ab"


class FakeService:
    def __init__(self, video: Path) -> None:
        self.video = video
        self.opened: list[str] = []
        self.rereads: list[int] = []
        self.readers: list[str] = []
        self.rescans = 0
        self.is_open = False

    def status(self):
        return {"phase": "ready", "done": 2, "total": 2, "message": "", "video": VID if self.is_open else None}

    def game(self):
        return {"video": self.video.name, "screens": []} if self.is_open else None

    def videos(self):
        return [{"video": self.video.name, "path": str(self.video), "exists": True}]

    def regions_json(self):
        return {"size": [1920, 1080], "card_text": [{"x": 0.2, "y": 0.4, "w": 0.1, "h": 0.1}] * 3}

    def open(self, path, card_reader=None):
        if not path.endswith(".mp4"):
            raise ValueError("không phải file video")
        if card_reader not in (None, "ocr", "hybrid", "gemini"):
            raise ValueError("bộ đọc thẻ không hợp lệ")
        self.opened.append(path)
        self.is_open = True
        return {"id": VID}

    def set_reader(self, card_reader):
        if card_reader not in ("ocr", "hybrid", "gemini"):
            raise ValueError("bộ đọc thẻ không hợp lệ")
        self.readers.append(card_reader)

    def readers_json(self):
        return {"current": "ocr", "available": ["ocr", "hybrid", "gemini"], "gemini": False}

    def reread(self, index):
        self.rereads.append(index)
        return self.is_open and 0 <= index < 2

    def rescan(self):
        self.rescans += 1
        return self.is_open

    def video_path(self, video_id):
        return self.video if self.is_open and video_id == VID else None

    def icon(self, api):
        return b"\x89PNGfake" if api == "DA_Known" else None


@pytest.fixture
def setup(tmp_path):
    video = tmp_path / "v.mp4"
    video.write_bytes(bytes(range(256)) * 20)                # 5120 byte, moi byte biet truoc
    static, fonts = tmp_path / "static", tmp_path / "fonts"
    static.mkdir()
    fonts.mkdir()
    (static / "index.html").write_text("<h1>replay</h1>", encoding="utf-8")
    (static / "app.js").write_text("console.log(1)", encoding="utf-8")
    (fonts / "BeVietnamPro-Regular.ttf").write_bytes(b"font")
    (tmp_path / "secret.txt").write_text("no", encoding="utf-8")
    service = FakeService(video)
    return ReplayApp(service, static_dir=static, font_dir=fonts), service, video


def body(reply):
    return json.loads(reply.body)


def post(app, path, payload):
    return app.dispatch("POST", path, payload)


def test_static_routes_and_types(setup):
    app, _, _ = setup
    index = app.dispatch("GET", "/")
    assert index.code == 200 and index.body == b"<h1>replay</h1>" and index.ctype.startswith("text/html")
    js = app.dispatch("GET", "/app.js?v=2")
    assert js.code == 200 and js.ctype.startswith("text/javascript")
    font = app.dispatch("GET", "/fonts/BeVietnamPro-Regular.ttf")
    assert font.code == 200 and font.ctype == "font/ttf"
    for bad in ("/../secret.txt", "/%2e%2e/secret.txt", "/fonts/..%2fsecret.txt", "/missing.js", "/fonts/x.exe"):
        assert app.dispatch("GET", bad).code == 404, bad


def test_api_routes_before_and_after_open(setup):
    app, service, video = setup
    assert app.dispatch("GET", "/api/game").code == 404
    assert body(app.dispatch("GET", "/api/status"))["phase"] == "ready"
    assert body(app.dispatch("GET", "/api/videos"))["videos"][0]["video"] == "v.mp4"
    assert len(body(app.dispatch("GET", "/api/regions"))["card_text"]) == 3
    assert post(app, "/api/rescan", {}).code == 400
    reply = post(app, "/api/open", {"path": f'"{video}"'})                  # dan tu Explorer co ngoac kep
    assert reply.code == 200 and body(reply)["video"]["id"] == VID and service.opened == [str(video)]
    assert body(app.dispatch("GET", "/api/game"))["video"] == "v.mp4"
    assert post(app, "/api/reread", {"screen": 1}).code == 200 and service.rereads == [1]
    assert post(app, "/api/rescan", {}).code == 200


def test_open_and_reread_reject_bad_input(setup):
    app, service, _ = setup
    assert post(app, "/api/open", {"path": "C:/Windows/notepad.exe"}).code == 400
    assert post(app, "/api/open", {}).code == 400
    assert post(app, "/api/open", {"path": 3}).code == 400
    assert not service.opened
    for screen in ("1", None, True, 1.5):
        assert post(app, "/api/reread", {"screen": screen}).code == 400
    assert post(app, "/api/reread", {"screen": 0}).code == 400              # chua mo video
    assert post(app, "/api/nope", {}).code == 404


def test_icon_route(setup):
    app, _, _ = setup
    ok = app.dispatch("GET", "/icon/DA_Known")
    assert ok.code == 200 and ok.ctype == "image/png" and ok.body.startswith(b"\x89PNG")
    assert app.dispatch("GET", "/icon/DA_Known.png").code == 200
    assert app.dispatch("GET", "/icon/DA_Unknown").code == 404
    assert app.dispatch("GET", "/icon/..%2f..%2fsecret").code == 404


def test_video_only_for_opened_id(setup):
    app, service, video = setup
    assert app.dispatch("GET", f"/video/{VID}").code == 404                 # chua mo
    service.is_open = True
    assert app.dispatch("GET", "/video/ffffffffffff").code == 404
    assert app.dispatch("GET", f"/video/{video}").code == 404               # khong nhan duong dan tren URL
    span = app.dispatch("GET", f"/video/{VID}")
    assert isinstance(span, FileSpan) and not span.partial and span.length == 5120
    assert span.ctype == "video/mp4"


@pytest.mark.parametrize("header, expect", [
    (None, None), ("bytes=0-99", (0, 99)), ("bytes=100-", (100, 5119)), ("bytes=-10", (5110, 5119)),
    ("bytes=5000-99999", (5000, 5119)), ("bytes=6000-", "bad"), ("bytes=10-5", None), ("items=0-1", None),
    ("bytes=0-1,5-6", None), ("bytes=-0", "bad"),
])
def test_parse_range(header, expect):
    assert parse_range(header, 5120) == expect


@pytest.fixture
def live(setup):
    app, service, video = setup
    service.is_open = True
    server = make_server(service, 0, static_dir=app.static_dir, font_dir=app.font_dir)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1], video
    server.shutdown()
    server.server_close()


def request(port, method, path, headers=None, payload=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    data = json.dumps(payload).encode() if payload is not None else None
    conn.request(method, path, body=data, headers=headers or {})
    resp = conn.getresponse()
    out = resp.status, dict(resp.getheaders()), resp.read()
    conn.close()
    return out


def test_range_over_a_real_socket_returns_exact_bytes(live):
    port, video = live
    raw = video.read_bytes()
    status, headers, data = request(port, "GET", f"/video/{VID}", {"Range": "bytes=1000-2047"})
    assert status == 206 and data == raw[1000:2048]
    assert headers["Content-Range"] == "bytes 1000-2047/5120" and headers["Accept-Ranges"] == "bytes"
    assert headers["Content-Length"] == "1048" and headers["Content-Type"] == "video/mp4"
    status, headers, data = request(port, "GET", f"/video/{VID}", {"Range": "bytes=-100"})
    assert status == 206 and data == raw[-100:]
    status, headers, data = request(port, "GET", f"/video/{VID}")
    assert status == 200 and data == raw and headers["Accept-Ranges"] == "bytes"
    status, headers, _ = request(port, "GET", f"/video/{VID}", {"Range": "bytes=9999-"})
    assert status == 416 and headers["Content-Range"] == "bytes */5120"
    status, headers, data = request(port, "HEAD", f"/video/{VID}")
    assert status == 200 and headers["Content-Length"] == "5120" and data == b""


def test_post_and_bad_json_over_socket(live):
    port, video = live
    status, _, data = request(port, "POST", "/api/open", {"Content-Type": "application/json"},
                              {"path": str(video)})
    assert status == 200 and json.loads(data)["ok"]
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("POST", "/api/open", body=b"{nope", headers={"Content-Length": "5", "Content-Type": "application/json"})
    resp = conn.getresponse()
    assert resp.status == 400
    conn.close()
    status, _, _ = request(port, "GET", "/nothing-here")
    assert status == 404


def test_server_binds_localhost_only(setup):
    app, service, _ = setup
    server = make_server(service, 0, static_dir=app.static_dir, font_dir=app.font_dir)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


def test_real_frontend_files_are_served(setup):
    """Giao dien that (scripts/replay_web) duoc phuc vu dung loai, module import duoc, font Be Vietnam Pro co that."""
    from src.replay_web.server import FONT_DIR, STATIC_DIR

    app = ReplayApp(setup[1], static_dir=STATIC_DIR, font_dir=FONT_DIR)
    page = app.dispatch("GET", "/")
    assert page.code == 200 and b'type="module" src="app.js"' in page.body
    for name, ctype in (("app.css", "text/css"), ("app.js", "text/javascript")):
        reply = app.dispatch("GET", f"/{name}")
        assert reply.code == 200 and reply.ctype.startswith(ctype), name
    css = app.dispatch("GET", "/app.css").body.decode("utf-8")
    for module in STATIC_DIR.glob("*.js"):
        assert app.dispatch("GET", f"/{module.name}").code == 200, module.name
    for weight in ("Regular", "Medium", "SemiBold"):
        assert f"fonts/BeVietnamPro-{weight}.ttf" in css
        assert app.dispatch("GET", f"/fonts/BeVietnamPro-{weight}.ttf").code == 200
    assert "googleapis" not in css and "googleapis" not in page.body.decode("utf-8")


def test_post_needs_json_and_local_host(live):
    """Chong CSRF / DNS rebinding: POST text/plain (form trang khac) -> 415; Host la -> 403."""
    port, video = live
    status, _, _ = request(port, "POST", "/api/open", {"Content-Type": "text/plain"}, {"path": str(video)})
    assert status == 415
    status, _, _ = request(port, "GET", "/api/status", {"Host": "evil.example:8772"})
    assert status == 403
    status, _, _ = request(port, "POST", "/api/rescan", {"Host": "evil.example", "Content-Type": "application/json"}, {})
    assert status == 403
    status, _, _ = request(port, "GET", "/api/status", {"Host": f"localhost:{port}"})
    assert status == 200
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.putrequest("POST", "/api/rescan")
    conn.putheader("Content-Type", "application/json")
    conn.putheader("Content-Length", "-1")                  # rfile.read(-1) se treo luong
    conn.endheaders()
    assert conn.getresponse().status == 400
    conn.close()


def test_card_reader_is_validated(setup):
    app, service, video = setup
    assert post(app, "/api/open", {"path": str(video), "card_reader": "magic"}).code == 400
    assert post(app, "/api/open", {"path": str(video), "card_reader": 3}).code == 400
    assert post(app, "/api/open", {"path": str(video), "card_reader": "hybrid"}).code == 200
    assert post(app, "/api/reader", {"card_reader": "nope"}).code == 400
    assert post(app, "/api/reader", {}).code == 400
    assert post(app, "/api/reader", {"card_reader": "gemini"}).code == 200 and service.readers == ["gemini"]
    assert body(app.dispatch("GET", "/api/readers"))["current"] == "ocr"
