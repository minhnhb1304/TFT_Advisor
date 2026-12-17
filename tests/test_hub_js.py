"""Chay test trinh duyet cua admin hub (tests/js, puppeteer). Bo qua khi may khong co node / chua npm install."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

JS_DIR = Path(__file__).resolve().parent / "js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(
    NODE is None or not (JS_DIR / "node_modules" / "puppeteer").is_dir(),
    reason="cần node + `npm install` trong tests/js",
)


def test_hub_browser_suite():
    proc = subprocess.run([NODE, "--test", "--test-concurrency=1", "hub.test.js"], cwd=JS_DIR,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    tail = "\n".join((proc.stdout + proc.stderr).splitlines()[-80:])
    assert proc.returncode == 0, tail
