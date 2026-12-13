"""Ten tieng Viet (client VN) cho cau ly do: loi, toc/he, tuong, trang bi.

Cau hien len overlay khong duoc mang ma CDragon (`TearOfTheGoddess`,
`DA_FloraFatalis18`). Module nay chi TRA TEN, khong dong den diem.

Nguon: data/name_index.json (loi, toc/he, tuong - "display") va
data/item_names_vi.json (trang bi, scripts/build_item_names_vi.py). Thieu file
-> tra `fallback` (ten goc), khong bao loi: ten la phan trinh bay.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[2] / "data"

# Loai mon chung ma loi tang (GRANT_KIND) -> cum tu theo client VN.
GRANT_PHRASES = {
    "AnyComponent": "trang bị thành phần",
    "Anvil": "Búa Rèn trang bị thành phần",
    "ComponentAnvil": "Búa Rèn trang bị thành phần",
    "CompletedItem": "trang bị hoàn chỉnh",
    "CompletedAnvil": "Búa Rèn trang bị hoàn chỉnh",
    "ArtifactAnvil": "Búa Rèn Tạo Tác",
    "Artifact": "trang bị Tạo Tác",
    "RadiantItem": "trang bị Ánh Sáng",
    "Emblem": "Ấn",
}


def _load(name: str) -> dict[str, Any]:
    try:
        return json.loads((DATA / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=1)
def _display() -> dict[str, dict[str, dict[str, str]]]:
    return _load("name_index.json").get("display") or {}


@lru_cache(maxsize=1)
def _items() -> dict[str, str]:
    return _load("item_names_vi.json").get("items") or {}


def _norm(key: str) -> str:
    """Giong board_fit.trait_key: bo DA_, so, ky tu la -> chu thuong."""
    key = re.sub(r"^DA[_-]?", "", str(key), flags=re.I)
    key = re.sub(r"\d+", "", key)
    return re.sub(r"[^a-z]", "", key.lower())


@lru_cache(maxsize=1)
def _norm_table() -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for ns in ("traits", "champions"):
        table: dict[str, str] = {}
        for api, names in (_display().get(ns) or {}).items():
            vi = (names or {}).get("vi")
            if vi:
                table.setdefault(_norm(api), vi)
        out[ns] = table
    return out


def augment(api: str, fallback: str = "") -> str:
    vi = ((_display().get("augments") or {}).get(api) or {}).get("vi")
    return vi or fallback or api


def trait(key: str, fallback: str = "") -> str:
    """`DA_FloraFatalis18` / `DA_18_FloraFatalis` / `FloraFatalis` -> ten toc/he."""
    return _norm_table()["traits"].get(_norm(key)) or fallback or str(key)


def champion(key: str, fallback: str = "") -> str:
    """`DA_18_Aphelios` / `Aphelios` -> ten tuong."""
    return _norm_table()["champions"].get(_norm(key)) or fallback or str(key)


def item(key: str, fallback: str = "") -> str:
    """`DA_Component_BFSword` / `TFT_Item_BFSword` / `BFSword` / `SpearOfShojin` -> ten trang bi."""
    key = str(key)
    if key in GRANT_PHRASES:
        return GRANT_PHRASES[key]
    table = _items()
    short = re.sub(r"^(DA_Component_|DA_|TFT\d*_Item_)", "", key)
    for cand in (key, f"DA_Component_{short}", f"DA_{short}"):
        if cand in table:
            return table[cand]
    return fallback or short


def all_names() -> frozenset[str]:
    """Moi ten hien thi tieng Viet (loi, tuong, toc/he, trang bi): cong kiem cua src/phrasing dung de bat ten bia."""
    out = {n["vi"] for table in _display().values() for n in table.values() if (n or {}).get("vi")}
    out.update(v for v in _items().values() if v)
    return frozenset(out)
