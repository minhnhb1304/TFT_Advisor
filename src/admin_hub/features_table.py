"""Bang dac trung chi doc cho tab "Bang dac trung" cua admin hub (UC-06, phases.md P4)."""

from __future__ import annotations

import re
from typing import Callable

COLUMNS = ("api_name", "name", "tier", "categories", "econ_type", "econ_value", "tempo", "carry_type",
           "offer_rounds", "live", "confidence")
SOURCE_NAMES = {"manual-audit": "duyệt tay", "llm": "LLM", "deterministic": "luật"}
RE_AUDIT = re.compile(r"^manual-audit:([^ ]*)(?: \(from (.+)\))?$")


def short_source(method: str) -> dict:
    """`manual-audit:tempo (from llm:...)` -> {"kind": "manual", "label": "duyệt tay · tempo", "origin": "LLM"}."""
    m = RE_AUDIT.match(method or "")
    if m:
        fields = [f for f in m.group(1).split(",") if f]
        if "categories" in fields and "category" in fields:     # luon di cap, chi hien mot
            fields.remove("category")
        origin = short_source(m.group(2))["label"] if m.group(2) else None
        return {"kind": "manual", "label": " · ".join(["duyệt tay", *fields[:3]]) + (" …" if len(fields) > 3 else ""),
                "origin": origin}
    if (method or "").startswith("llm:"):
        return {"kind": "llm", "label": "LLM", "origin": method[len("llm:"):]}
    return {"kind": "rule", "label": "luật", "origin": method or None}


def build_feature_rows(augments: dict, reviews: dict, locale_items: list[dict],
                       render_desc: Callable[[str, dict], str], vi_items: list[dict] | None = None) -> list[dict]:
    """Mot dong / loi: cot bang + nguon nhan rut gon + verdict + ten/mo ta tieng Viet va tieng Anh."""
    raw = {str(i.get("apiName")): i for i in locale_items if i.get("isAugment")}
    raw_vi = {str(i.get("apiName")): i for i in vi_items or [] if i.get("isAugment")}
    rows = []
    for api, feat in augments.items():
        src = raw.get(api, {})
        vi = raw_vi.get(api, {})
        review = reviews.get(api) or {}
        rows.append({
            **{k: feat.get(k) for k in COLUMNS},
            "source": short_source(str(feat.get("extraction_method", ""))),
            "method": feat.get("extraction_method"),
            "verdict": review.get("verdict"),
            "note": review.get("note"),
            "item_grants": feat.get("item_grants"),
            "trait_affinity": feat.get("trait_affinity"),
            "desc": render_desc(src.get("desc", ""), src.get("effects", {})) if src else "",
            "name_vi": str(vi.get("name") or ""),
            "desc_vi": render_desc(vi.get("desc", ""), vi.get("effects", {})) if vi else "",
        })
    rows.sort(key=lambda r: (str(r["name_vi"] or r["name"] or r["api_name"])).lower())
    return rows
