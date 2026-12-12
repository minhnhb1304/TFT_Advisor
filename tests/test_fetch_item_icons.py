"""fetch_item_icons: an chi nhan tu loi (khong co cong thuc) cung phai co icon."""

from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import fetch_item_icons as F  # noqa: E402


def test_emblem_items_adds_augment_only_emblems_once(tmp_path):
    locale = tmp_path / "en_us.json"
    locale.write_text(json.dumps({"items": [
        {"apiName": "DA_18_EmblemFae", "icon": "fae.tex"},
        {"apiName": "DA_18_EmblemFloraFatalis", "icon": "flora.tex"},
        {"apiName": "DA_18_EmblemFloraFatalisAugment", "icon": "flora.tex"},   # cung icon: chi giu 1
        {"apiName": "DA_17_EmblemOld", "icon": "old.tex"},                     # set khac
        {"apiName": "DA_InfinityEdge", "icon": "ie.tex"},
    ]}), encoding="utf-8")
    got = F.emblem_items(locale, {"DA_18_EmblemFae", "DA_InfinityEdge"})
    assert got == {"DA_18_EmblemFae", "DA_18_EmblemFloraFatalis"}
