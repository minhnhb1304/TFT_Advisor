"""Loi server dung chung cua admin hub (src/admin_hub/server.py). Khong bat server that:
goi thang `Router.dispatch`."""

from __future__ import annotations

import json
from pathlib import Path

from src.admin_hub.server import Feature, Reply, Router, atomic_write_json, json_reply, repo_file


class Dummy(Feature):
    name = "dummy"

    def __init__(self, page: Path) -> None:
        super().__init__()
        self.page = page
        self.saved = None

    def state(self) -> dict:
        return {"n": 1}

    def save(self, payload) -> dict:
        assert self.lock.locked()
        self.saved = payload
        return {"ok": True}

    def get(self, sub, query):
        if sub == "api/echo":
            return json_reply(200, {"q": query})
        return None


def body(reply: Reply):
    return json.loads(reply.body)


def make(tmp_path: Path, prefix: str = "/review/dummy/") -> tuple[Router, Dummy]:
    page = tmp_path / "page.html"
    page.write_text("<p>hi</p>", encoding="utf-8")
    router, feat = Router(), Dummy(page)
    router.mount(prefix, feat)
    return router, feat


def test_feature_routes_under_prefix(tmp_path):
    router, feat = make(tmp_path)
    assert router.dispatch("GET", "/review/dummy/").body == b"<p>hi</p>"
    assert body(router.dispatch("GET", "/review/dummy/api/state")) == {"n": 1}
    assert body(router.dispatch("POST", "/review/dummy/api/save", b'{"a": 1}')) == {"ok": True}
    assert feat.saved == {"a": 1}
    assert body(router.dispatch("GET", "/review/dummy/api/echo?x=2")) == {"q": {"x": ["2"]}}
    assert router.dispatch("GET", "/review/other/api/state").code == 404


def test_missing_trailing_slash_redirects(tmp_path):
    router, _ = make(tmp_path)
    reply = router.dispatch("GET", "/review/dummy?f=1")
    assert reply.code == 301 and reply.headers["Location"] == "/review/dummy/?f=1"


def test_standalone_mount_at_root(tmp_path):
    router, _ = make(tmp_path, "/")
    assert body(router.dispatch("GET", "/api/state")) == {"n": 1}


def test_hub_routes_win_over_mounts(tmp_path):
    router, _ = make(tmp_path, "/")
    router.route("GET", "/api/overview", lambda path, query, payload: json_reply(200, {"hub": True}))
    assert body(router.dispatch("GET", "/api/overview")) == {"hub": True}


def test_resolver_builds_feature_from_url(tmp_path):
    router = Router()
    page = tmp_path / "p.html"
    page.write_text("x", encoding="utf-8")

    def resolve(path):
        if path.startswith("/review/playtest/ok/"):
            return "/review/playtest/ok/", Dummy(page)
        return None

    router.add_resolver(resolve)
    assert body(router.dispatch("GET", "/review/playtest/ok/api/state")) == {"n": 1}
    assert router.dispatch("GET", "/review/playtest/bad/api/state").code == 404


def test_bad_json_is_400(tmp_path):
    router, _ = make(tmp_path)
    assert router.dispatch("POST", "/review/dummy/api/save", b"{nope").code == 400


def test_repo_file_blocks_escape(tmp_path):
    root = tmp_path / "repo"
    (root / "img").mkdir(parents=True)
    (root / "img" / "a.png").write_bytes(b"png")
    (tmp_path / "secret.png").write_bytes(b"no")
    assert repo_file("img/a.png", (".png",), root).body == b"png"
    assert repo_file("../secret.png", (".png",), root).code == 404
    assert repo_file("img/..%2F..%2Fsecret.png", (".png",), root).code == 404
    assert repo_file(str(tmp_path / "secret.png"), (".png",), root).code == 404
    assert repo_file("img/a.png", (".json",), root).code == 404


def test_atomic_write_leaves_no_tmp(tmp_path):
    target = tmp_path / "d" / "out.json"
    atomic_write_json(target, {"a": "ă"})
    atomic_write_json(target, {"a": 2})
    assert json.loads(target.read_text(encoding="utf-8")) == {"a": 2}
    assert [p.name for p in target.parent.iterdir()] == ["out.json"]


def test_mount_same_prefix_replaces(tmp_path):
    router, old = make(tmp_path)
    new = Dummy(old.page)
    new.state = lambda: {"n": 2}
    router.mount("/review/dummy/", new)
    assert len(router.mounts) == 1
    assert body(router.dispatch("GET", "/review/dummy/api/state")) == {"n": 2}


# --- Chan CSRF / DNS rebinding o tang HTTP (audit C7) ---

def _http(tmp_path: Path):
    import http.client
    import threading
    from http.server import ThreadingHTTPServer

    from src.admin_hub.server import make_handler

    router, feat = make(tmp_path)
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(router))
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def call(method, path, body=b"", headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            resp = conn.getresponse()
            return resp.status, resp.read()
        finally:
            conn.close()

    return call, feat, server


def test_http_guards(tmp_path):
    from src.admin_hub.server import MAX_BODY

    call, feat, server = _http(tmp_path)
    try:
        js = {"Content-Type": "application/json"}
        assert call("POST", "/review/dummy/api/save", b'{"a": 1}', js)[0] == 200
        assert feat.saved == {"a": 1}
        assert call("POST", "/review/dummy/api/save", b'{"a": 2}', {"Content-Type": "application/json; charset=utf-8"})[0] == 200
        feat.saved = None
        assert call("POST", "/review/dummy/api/save", b'{"a": 3}', {"Content-Type": "text/plain"})[0] == 415
        assert call("POST", "/review/dummy/api/save", b'{"a": 3}')[0] == 415
        assert call("POST", "/review/dummy/api/save", b'{"a": 3}', {**js, "Host": "evil.example:8770"})[0] == 403
        assert call("GET", "/review/dummy/api/state", headers={"Host": "evil.example"})[0] == 403
        assert call("GET", "/review/dummy/api/state", headers={"Host": "localhost:8770"})[0] == 200
        assert call("POST", "/review/dummy/api/save", b"{}", {**js, "Content-Length": str(MAX_BODY + 1)})[0] == 413
        assert feat.saved is None
    finally:
        server.shutdown()
        server.server_close()
