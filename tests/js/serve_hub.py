"""Chay admin hub cho test trinh duyet (tests/js) tren BAN SAO file nhan: khong bao gio ghi data/ cua repo.

    .venv/Scripts/python tests/js/serve_hub.py [--port 0]

In ra `READY <port> <thu muc tam>` khi san sang; chay toi khi bi dung, xong thi xoa thu muc tam.
- Nhan playtest + nhan do tren tuong: chep vao thu muc tam, trang doc/ghi ban sao.
- Moi lan ghi khac (atomic_write_json o cac trang duyet) bi chuyen vao <tam>/redirect/.
- Bang core: khong sinh lai bang that. Job ghi cua hub: tu choi.
- Khoa dong bang: luon "dang khoa" (co dinh, de test huy hieu khoa); playtest/do tren tuong van luu duoc.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import admin_hub  # noqa: E402
import review_augment_features  # noqa: E402
import review_core_items  # noqa: E402
import review_item_grants  # noqa: E402
import review_item_labels  # noqa: E402
import review_plan_labels  # noqa: E402
import review_playtest_labels  # noqa: E402
import review_reason_kinds  # noqa: E402
from src.admin_hub import server  # noqa: E402

FROZEN = {"frozen": True, "patch": "test", "since": "", "reason": "Khoá để test.", "file": "config/data_freeze.yaml"}
MODULES = (review_augment_features, review_core_items, review_item_grants, review_item_labels,
           review_plan_labels, review_playtest_labels, review_reason_kinds)


def sandbox(tmp: Path) -> None:
    """Tro moi duong ghi sang thu muc tam."""
    real_write = server.atomic_write_json

    def write(path, data, indent=1):
        target = Path(path).resolve()
        if tmp.resolve() not in target.parents:
            target = tmp / "redirect" / target.name
        real_write(target, data, indent)

    for mod in MODULES:
        mod.atomic_write_json = write
    server.atomic_write_json = write

    playtest = tmp / "playtest"
    playtest.mkdir()
    for f in review_playtest_labels.PLAYTEST_DIR.glob("*.json"):
        shutil.copy2(f, playtest / f.name)
    review_playtest_labels.PLAYTEST_DIR = playtest
    review_playtest_labels._FEATURES.clear()

    items = tmp / "unit_items.json"
    shutil.copy2(review_item_labels.LABELS, items)
    review_item_labels.LABELS = items

    review_core_items.save = lambda champions: f"test: {len(champions)} tướng (không sinh lại bảng)"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=0)
    args = ap.parse_args(argv)
    tmp = Path(tempfile.mkdtemp(prefix="hubjs-"))
    try:
        sandbox(tmp)
        router = admin_hub.build_router()
        router.freeze = lambda: dict(FROZEN)
        router.route("POST", "/api/jobs/run",
                     lambda *_: server.json_reply(403, {"ok": False, "error": "job bị tắt khi test"}))
        httpd = ThreadingHTTPServer(("127.0.0.1", args.port), server.make_handler(router))
        # Dong stdin (test xong) = dung server: kill tren Windows khong chay finally, thu muc tam se con lai
        threading.Thread(target=lambda: (sys.stdin.read(), httpd.shutdown()), daemon=True).start()
        print(f"READY {httpd.server_address[1]} {tmp}", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            httpd.server_close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
