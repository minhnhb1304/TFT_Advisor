"""Tuong phan chu cua replay web (WCAG 2.x): moi token chu >= 4,5:1 tren nen o ca 2 theme."""

import re
from pathlib import Path

import pytest

CSS = Path(__file__).resolve().parents[1] / "scripts" / "replay_web" / "app.css"
TEXT = ("--t1", "--t2", "--t3", "--suggest", "--ok", "--close", "--off", "--warn")
GROUNDS = ("--bg", "--surface", "--surface-2")


def _blocks() -> dict[str, dict[str, str]]:
    css = CSS.read_text(encoding="utf-8")
    out = {}
    for name, sel in (("light", r":root"), ("dark", r':root\[data-theme="dark"\]')):
        body = re.search(sel + r"\{(.*?)\}", css, re.S).group(1)
        out[name] = dict(re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{6})", body))
    out["dark"] = {**out["light"], **out["dark"]}
    return out


def _lum(hex_color: str) -> float:
    rgb = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a: str, b: str) -> float:
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("ground", GROUNDS)
@pytest.mark.parametrize("token", TEXT)
def test_text_tokens_reach_4_5(theme, ground, token):
    tokens = _blocks()[theme]
    assert ratio(tokens[token], tokens[ground]) >= 4.5, f"{theme} {token} on {ground}"


# Khong phai chu (WCAG 1.4.11): thanh thoi gian, vong focus >= 3:1 tren nen
NON_TEXT = ("--rail", "--focus")


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("ground", GROUNDS)
@pytest.mark.parametrize("token", NON_TEXT)
def test_non_text_tokens_reach_3(theme, ground, token):
    tokens = _blocks()[theme]
    assert ratio(tokens[token], tokens[ground]) >= 3.0, f"{theme} {token} on {ground}"
