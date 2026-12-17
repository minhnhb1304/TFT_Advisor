"""Trang duyet so luong do loi tang (/review/item-grants/, scripts/review_item_grants.py).

Ghi vao tmp (make_feature nhan duong dan), khong dung file that. Ban nhap lay tu data/augment_item_grants.json (local_docs khong nam trong repo).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from src.admin_hub.server import Router

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import review_item_grants as rig  # noqa: E402



@pytest.fixture
def draft(tmp_path):
    """Ban nhap cung dang local_docs/...draft.json, dung tu file da duyet trong repo."""
    rows = json.loads(rig.GRANTS.read_text(encoding="utf-8"))["augments"]
    path = tmp_path / "draft.json"
    path.write_text(json.dumps({a: {k: r[k] for k in ("grants", "group", "note")} for a, r in rows.items()},
                               ensure_ascii=False), encoding="utf-8")
    return path


@pytest.fixture
def feature(tmp_path, draft):
    path = tmp_path / "grants.json"
    rig.seed(path, draft)
    return rig.make_feature(path)


def row_of(state, api):
    return next(r for r in state["rows"] if r["api"] == api)


def test_state_lists_87_rows_with_v_old_and_new_formula(feature):
    state = feature.state()
    assert len(state["rows"]) == 87
    assert all(0.0 <= r["v_old"] <= 1.0 and r["status"] == "todo" for r in state["rows"])
    tiers = [r["tier"] for r in state["rows"]]
    assert tiers == sorted(tiers)
    rules = state["rules"]
    got = {api: rig.v_new(row_of(state, api)["grants"], row_of(state, api)["tier"], row_of(state, api)["offer_rounds"][0],
                          rules)
           for api in ("DA_18_BigGrabBag", "DA_BuriedTreasuresIII", "DA_SeraphimsStaff")}
    assert got["DA_18_BigGrabBag"] == pytest.approx(0.90)       # 3 manh ngau nhien: 3*0.9 / cap 3
    assert got["DA_BuriedTreasuresIII"] == pytest.approx(1.0)
    assert got["DA_SeraphimsStaff"] == pytest.approx(2 / 3, abs=0.005)
    assert row_of(state, "DA_SeraphimsStaff")["v_old"] == pytest.approx(0.80)
    assert row_of(state, "DA_18_BigGrabBag")["name"]


def test_discount_remaining_combats_times_owned_ratio():
    # chon 2-1 (25 tran toi het giai doan 6): 3-1 = tre 5 -> 20/25 x 3/6; 4-1 = tre 10 -> 15/25 x 3/12
    assert rig.discount(None, "2-1") == 1.0 and rig.discount(0, "2-1") == 1.0
    assert rig.discount(2, "2-1") == pytest.approx(23 / 25)
    assert rig.discount(5, "2-1") == pytest.approx(0.8 * 0.5)
    assert rig.discount(10, "2-1") == pytest.approx(0.6 * 0.25)
    # chon 4-2 (14 tran con lai), tre 10 -> 4/14, cung giai doan 4+ nen khong chia them
    assert rig.discount(10, "4-2") == pytest.approx(4 / 14)
    assert rig.discount(25, "2-1") == 0.0                      # nhan sau khi het van


def test_flexible_below_trait_tree_by_delay():
    """Nguoi choi 2026-12-17: cung 2-1, Cay Toc/He (3 An ngay) >> Linh Hoat (1 An moi giai doan)."""
    an = lambda d: {"kind": "emblem", "qty": 1, "delay": d, "how": "random"}      # noqa: E731
    tree = rig.v_new([{**an(None), "qty": 3}], 3, "2-1")
    flexible = rig.v_new([an(None), an(5), an(10), an(15), an(20)], 3, "2-1")
    assert tree == pytest.approx(1.0) and flexible < 0.75


def test_save_roundtrip_writes_and_reloads(feature):
    grants = [{"kind": "done", "qty": 2, "delay": 5, "how": "fixed"}]
    out = feature.save({"augments": {"DA_SeraphimsStaff": {"grants": grants, "group": "dk", "note": "n",
                                                          "status": "edit", "comment": "  y  "}}})
    assert out["ok"], out
    data = json.loads(feature.path.read_text(encoding="utf-8"))
    assert data["augments"]["DA_SeraphimsStaff"]["grants"] == grants
    assert data["augments"]["DA_SeraphimsStaff"]["comment"] == "y"
    assert len(data["augments"]) == 87 and data["meta"]["rules"]["cap"]["3"] == 4.0
    row = row_of(feature.state(), "DA_SeraphimsStaff")
    assert (row["grants"], row["group"], row["status"]) == (grants, "dk", "edit")
    assert feature.summary() == {"done": 1, "total": 87, "unit": "lõi đã duyệt"}


def test_save_rejects_bad_payload_without_touching_file(feature):
    before = feature.path.read_bytes()
    good = {"kind": "comp", "qty": 1, "delay": None, "how": "fixed"}
    row = {"grants": [good], "group": "", "note": "", "status": "ok", "comment": ""}
    bad = [{"augments": {"DA_Nope": row}},
           {"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**good, "kind": "gem"}]}}},
           {"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**good, "how": "lucky"}]}}},
           {"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**good, "qty": 0}]}}},
           {"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**good, "qty": 1.5}]}}},
           {"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**good, "delay": -1}]}}},
           {"augments": {"DA_SeraphimsStaff": {**row, "group": "zz"}}},
           {"augments": {"DA_SeraphimsStaff": {**row, "status": "wrong"}}},
           {"nope": 1}, None]
    for payload in bad:
        out = feature.save(payload)
        assert not out["ok"] and out["errors"], payload
    # mot dong hong thi ca lo khong ghi, ke ca dong tot di kem
    mixed = {"augments": {"DA_SeraphimsStaff": row, "DA_Nope": row}}
    assert not feature.save(mixed)["ok"]
    assert feature.path.read_bytes() == before


def test_seed_refuses_to_overwrite_without_force(tmp_path, draft):
    path = tmp_path / "grants.json"
    rig.seed(path, draft)
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit):
        rig.seed(path, draft)
    assert path.read_text(encoding="utf-8") == "{}"
    rig.seed(path, draft, force=True)
    assert len(json.loads(path.read_text(encoding="utf-8"))["augments"]) == 87


def test_router_serves_page_state_and_save(feature):
    router = Router()
    router.freeze = lambda: {"frozen": False}        # du lieu that dang dong bang: test khong phu thuoc
    router.mount("/review/item-grants/", feature)
    assert router.dispatch("GET", "/review/item-grants/").code == 200
    state = json.loads(router.dispatch("GET", "/review/item-grants/api/state").body)
    assert len(state["rows"]) == 87
    row = {"grants": [], "group": "?", "note": "", "status": "ok", "comment": ""}
    reply = router.dispatch("POST", "/review/item-grants/api/save",
                            json.dumps({"augments": {"DA_Pilfer": row}}).encode())
    assert json.loads(reply.body)["ok"]


def test_level_is_saved_and_validated(feature):
    # Nhom "cap": engine doc `level` (item_fit) -> trang co o nhap, server kiem 2-10 roi ghi
    grants = [{"kind": "comp", "qty": 1, "delay": 3, "how": "chosen", "level": 5}]
    row = {"grants": grants, "group": "cap", "note": "", "status": "edit", "comment": ""}
    assert feature.save({"augments": {"DA_SeraphimsStaff": row}})["ok"]
    assert json.loads(feature.path.read_text(encoding="utf-8"))["augments"]["DA_SeraphimsStaff"]["grants"] == grants
    for bad in (1, 11, 5.5, "6", True):
        out = feature.save({"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**grants[0], "level": bad}]}}})
        assert not out["ok"] and "level" in out["errors"][0], bad
    # Xoa o cap (null) thi bo khoa level
    assert feature.save({"augments": {"DA_SeraphimsStaff": {**row, "grants": [{**grants[0], "level": None}]}}})["ok"]
    assert "level" not in json.loads(feature.path.read_text(encoding="utf-8"))["augments"]["DA_SeraphimsStaff"]["grants"][0]


def test_page_has_level_input():
    html = (Path(__file__).resolve().parent.parent / "scripts" / "review_item_grants.html").read_text(encoding="utf-8")
    assert 'data-f="level"' in html and 'f === "level"' in html
