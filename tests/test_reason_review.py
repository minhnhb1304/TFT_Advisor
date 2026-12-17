"""Duyet chu ly do theo kind (audit-reason-text, dot 0.3).

- Trang /review/reason-kinds/ (scripts/review_reason_kinds.py): state / save qua Router, ghi vao tmp.
- data/reason_kind_matrix.json phai KHOP chu hien tai (hash cua tung mau) - doi chu ma quen sinh lai ma tran thi do.
- XFAIL cho toi khi nguoi dung duyet xong (bo `xfail` luc do):
    (a) moi kind khong khoa co mau trong ma tran phai co it nhat mot mau "Đúng" dung voi cau HIEN TAI
        (cau doi -> hash khac -> mau ve "chua duyet");
    (b) cung mot the khong vua co y `pos` vua co y `neg` ve cung mot tieu chi (bo tieu chi `plan`: y theo huong
        duoc phep trai voi y chung, vd "Lõi kinh tế mạnh" + "Không hợp Fast 8").
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from src.admin_hub.server import Router
from src.phrasing.catalogue import spec

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import reason_kind_matrix as rkm  # noqa: E402
import review_reason_kinds as rrk  # noqa: E402

MATRIX = json.loads(rkm.OUT.read_text(encoding="utf-8"))
REVIEW = rrk.load_json(rrk.REVIEW, rrk.empty_review())


def sample(kind="econ_early_gold", api="A", text="Lõi kinh tế mạnh, vàng về ngay"):
    sid = rkm.sample_id(kind, api, "2-1", "none", "chuan", "none")
    return {"id": sid, "kind": kind, "api": api, "stage": "2-1", "plan": "none", "profile": "chuan", "held": "none",
            "text": text, "name": api, "hash": rkm.text_hash(text)}


@pytest.fixture
def feature(tmp_path):
    s1, s2 = sample(), sample("tempo_round_time", "B", "lõi trả đều mỗi vòng")
    matrix = {"meta": {"kinds_without_sample": ["econ_late"]},
              "kinds": {"econ_early_gold": {"criteria": ["econ"], "polarity": "pos", "locked": False, "augments": [],
                                            "texts": 1, "samples": [s1]},
                        "tempo_round_time": {"criteria": ["tempo"], "polarity": "pos", "locked": False,
                                             "augments": [], "texts": 1, "samples": [s2]},
                        "combo_pair": {"locked": True, "samples": []}}}
    phrasing = {"augments": {"B": {"payoff": "per_round", "when": "mỗi vòng"}, "C": {"grant": "x"}}}
    return rrk.ReasonKindsFeature(matrix, phrasing, tmp_path / "review.json", {"B": {"vi": "Nhận vàng mỗi vòng"}})


def test_state_lists_unlocked_kinds_xn_first_and_payoff_rows(feature):
    state = feature.state()
    assert [k["kind"] for k in state["kinds"]] == ["tempo_round_time", "econ_early_gold"]   # [XN] (#4) truoc
    assert state["kinds"][0]["xn"] and all(s["status"] == "" for k in state["kinds"] for s in k["samples"])
    assert [r["api"] for r in state["payoff"]] == ["B"] and state["payoff"][0]["desc_vi"] == "Nhận vàng mỗi vòng"
    assert state["missing"] == ["econ_late"]


def test_save_roundtrip_and_text_change_makes_sample_stale(feature):
    sid = sample()["id"]
    out = feature.save({"reviews": {sid: {"status": "ok"}}, "payoff": {"B": {"status": "wrong", "note": "sai kiểu"}}})
    assert out["ok"], out
    data = json.loads(feature.review_path.read_text(encoding="utf-8"))
    assert data["reviews"][sid]["hash"] == sample()["hash"] and data["payoff"]["B"]["note"] == "sai kiểu"
    assert feature.summary() == {"done": 1, "total": 2, "unit": "mẫu câu đã duyệt"}
    # Cau doi (ma tran sinh lai) -> mau da duyet thanh "stale", khong con tinh la da duyet.
    changed = sample(text="Lõi kinh tế mạnh, vàng về ngay giúp sớm chạm 50")
    feature.samples[sid] = changed
    assert feature.status_of(changed, data["reviews"][sid]) == "stale"
    assert feature.summary()["done"] == 0


def test_save_rejects_bad_input_without_writing(feature):
    sid = sample()["id"]
    bad = [{"reviews": {"nope|x|2-1|none|chuan|none": {"status": "ok"}}},
           {"reviews": {sid: {"status": "maybe"}}},
           {"reviews": {sid: {"status": "edit", "suggestion": " "}}},
           # Khong nhan sua cau / payoff: khong buoc nao dua chung vao engine (audit, review-edits-must-apply)
           {"reviews": {sid: {"status": "edit", "suggestion": "câu mới"}}},
           {"reviews": {sid: {"status": "wrong", "suggestion": "câu mới"}}},
           {"payoff": {"B": {"status": "wrong", "payoff": "later"}}},
           {"payoff": {"B": {"status": "ok", "when": "khi khác"}}},
           {"payoff": {"C": {"status": "ok"}}},
           {"payoff": {"B": {"status": "ok", "payoff": "soon"}}}]
    for payload in bad:
        assert not feature.save(payload)["ok"], payload
    assert not feature.review_path.exists()


def test_router_serves_page_state_and_save(feature):
    router = Router()
    router.freeze = lambda: {"frozen": False}
    router.mount("/review/reason-kinds/", feature)
    assert router.dispatch("GET", "/review/reason-kinds/").code == 200
    state = json.loads(router.dispatch("GET", "/review/reason-kinds/api/state").body)
    assert len(state["kinds"]) == 2
    sid = sample()["id"]
    reply = router.dispatch("POST", "/review/reason-kinds/api/save",
                            json.dumps({"reviews": {sid: {"status": "wrong", "note": "sai cơ chế"}}}).encode())
    assert json.loads(reply.body)["ok"]
    reply = router.dispatch("POST", "/review/reason-kinds/api/save",
                            json.dumps({"reviews": {sid: {"status": "edit", "suggestion": "câu mới"}}}).encode())
    assert "mẫu code" in json.loads(reply.body)["errors"][0]


# -- ma tran khop chu hien tai -----------------------------------------------------------------


@pytest.fixture(scope="module")
def advisor():
    return rkm.make_advisor()


def test_matrix_samples_match_current_wording(advisor):
    """Moi mau tu loi live phai sinh lai DUNG cau do; doi chu thi chay lai scripts/reason_kind_matrix.py."""
    golden = (ROOT / "tests" / "fixtures" / "reason_golden.json").read_text(encoding="utf-8")
    stale = []
    for kind, info in MATRIX["kinds"].items():
        for s in info["samples"]:
            assert s["hash"] == rkm.text_hash(s["text"]) and s["id"] == rkm.sample_id(
                s["kind"], s["api"], s["stage"], s["plan"], s["profile"], s["held"])
            if s["api"]:
                texts = {str(p) for p in rkm.score_case(advisor, s["api"], s["stage"], s["plan"], s["profile"],
                                                        s["held"]) if p.kind == kind}
                if s["text"] not in texts:
                    stale.append(s["id"])
            elif s["text"] not in golden and (s["text"][:1].upper() + s["text"][1:]) not in golden:
                stale.append(s["id"])
    assert not stale, f"ma trận cũ, chạy lại scripts/reason_kind_matrix.py: {stale[:5]}"


def test_matrix_lists_every_sendable_kind_seen_and_its_augments():
    kinds = MATRIX["kinds"]
    for kind in rkm.sendable_kinds():
        if kind in MATRIX["meta"]["kinds_without_sample"]:
            continue
        info = kinds[kind]
        assert 1 <= len(info["samples"]) <= rkm.MAX_SAMPLES, kind
        # Kind cap the (co loi): danh sach loi roi vao nhanh phai co, mau lay tu chinh danh sach do.
        apis = {a["api"] for a in info["augments"]}
        assert all(s["api"] in apis for s in info["samples"] if s["api"]), kind


# -- cho nguoi dung duyet ------------------------------------------------------------------------


@pytest.mark.xfail(reason="chờ người dùng duyệt trên /review/reason-kinds/ (audit-reason-text, đợt 0.4)", strict=False)
def test_every_kind_has_an_approved_sample_with_current_wording():
    reviews = REVIEW.get("reviews", {})
    missing = []
    for kind, info in MATRIX["kinds"].items():
        if spec(kind).locked or not info["samples"]:
            continue
        ok = [s for s in info["samples"] if (reviews.get(s["id"]) or {}).get("status") == "ok"
              and reviews[s["id"]].get("hash") == s["hash"]]
        if not ok:
            missing.append(kind)
    assert not missing, f"{len(missing)} kind chưa có mẫu 'Đúng' với câu hiện tại: {missing[:10]}"


@pytest.mark.xfail(reason="han che da biet, da ghi nhan: mot the co the noi ý pos va neg cung tieu chi (dot 0.3); cho nguoi dung duyet", strict=True)
def test_no_card_says_pos_and_neg_on_the_same_criterion():
    import reason_golden  # noqa: PLC0415
    from src.decision import ideas  # noqa: PLC0415
    from src.replay.viewmodel import apply_plan, build_view  # noqa: PLC0415
    from reason_kinds_inventory import entries_of  # noqa: PLC0415

    fixture = json.loads(reason_golden.FIXTURE.read_text(encoding="utf-8"))
    cache: dict = {}
    clashes = []
    for row in fixture["screens"]:
        spec_ = {k: v for k, v in row.items() if k != "out"}
        event = reason_golden.event_of(reason_golden.make_advisor(spec_["video"], cache), spec_)
        _, verdict, slots = build_view(event)
        for key in reason_golden.PLAN_KEYS:
            got_slots, _ = apply_plan(list(slots), verdict, event, key)
            entries = entries_of(event, key)
            for s in got_slots:
                parts = [p for text in s.reasons for p in ideas.lookup(entries.get(s.api_name), text).parts]
                pos = {c for p in parts if spec(p.kind).polarity == "pos" for c in spec(p.kind).criteria} - {"plan"}
                neg = {c for p in parts if spec(p.kind).polarity == "neg"
                       and "plan" not in spec(p.kind).criteria for c in spec(p.kind).criteria}
                if pos & neg:
                    clashes.append(f"{spec_['video']} {spec_['stage']} {key} ô {s.slot + 1}: {sorted(pos & neg)}")
    assert not clashes, f"{len(clashes)} thẻ: {clashes[:5]}"
