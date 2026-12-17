"""Tab Tong quan va bang dac trung cua admin hub (src/admin_hub/). Khong bat server.
Job va khoa ghi: tests/test_admin_hub_jobs.py."""

from __future__ import annotations

import json
from pathlib import Path

from src.admin_hub.features_table import build_feature_rows, short_source
from src.admin_hub.overview import build_overview, file_meta


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def make_repo(root: Path) -> None:
    write(root / "data/with_meta.json", {"meta": {"generated_at": "2026-11-21T12:00:00+00:00", "patch": "18.6",
                                                  "provider": "metatft.com"}, "rows": []})
    write(root / "data/with_underscore.json", {"_meta": {"fetched_at": "2026-11-17", "source": "tftacademy"}})
    write(root / "data/no_meta.json", {"recipes": []})
    write(root / "data/patch_state.json", {"current_patch": "18.6"})
    (root / "data/broken.json").write_text("{nope", encoding="utf-8")
    write(root / "data/eval/split.json", {"videos": [
        {"video_id": "a", "role": "development", "game_patch": "18.2"},
        {"video_id": "b", "role": "heldout", "game_patch": "18.6"},
        {"video_id": "c", "role": "heldout", "game_patch": "18.6"}]})
    write(root / "data/eval/playtest/a.json", {"screens": [{"status": "verified"}, {"status": "draft"}]})
    write(root / "data/eval/playtest/b.json", {"screens": [{"status": "verified"}], "final_placement": 4})
    write(root / "data/augment_features.json", {"meta": {"extractor_version": "v2"}, "augments": {
        "A1": {"extraction_method": "manual-audit:tempo (from llm:x)", "live": True},
        "A2": {"extraction_method": "llm:gemini", "live": False},
        "A3": {"extraction_method": "deterministic-v2", "live": True}}})
    write(root / "data/eval/augment_feature_review.json", {"reviews": {
        "A1": {"verdict": "ok"}, "A2": {"verdict": "unsure"}}})


def test_file_meta_reads_meta_and_underscore_meta(tmp_path):
    make_repo(tmp_path)
    m = file_meta(tmp_path / "data/with_meta.json", tmp_path)
    assert (m["date"], m["patch"], m["source"]) == ("2026-11-21T12:00:00+00:00", "18.6", "metatft.com")
    u = file_meta(tmp_path / "data/with_underscore.json", tmp_path)
    assert (u["date"], u["source"]) == ("2026-11-17", "tftacademy")
    n = file_meta(tmp_path / "data/no_meta.json", tmp_path)
    assert (n["date"], n["patch"], n["error"]) == (None, None, None)
    assert file_meta(tmp_path / "data/broken.json", tmp_path)["error"]


def test_build_overview_counts_and_warnings(tmp_path):
    make_repo(tmp_path)
    o = build_overview(tmp_path, {"applied": 2, "identity": 0, "invalid": 0})
    assert o["patch"] == "18.6"
    assert o["videos"] == {"total": 3, "development": 1, "heldout": 2, "by_patch": {"18.2": 1, "18.6": 2}}
    assert o["features"]["by_source"] == {"manual": 1, "llm": 1, "rule": 1}
    assert o["features"]["not_live"] == 1
    assert o["verdicts"] == {"ok": 1, "unsure": 1}
    assert [p["stem"] for p in o["playtests"]] == ["a", "b"]
    texts = " | ".join(w["text"] for w in o["warnings"])
    assert "data/broken.json không đọc được" in texts
    assert "2 lõi có bản duyệt chưa áp" in texts
    assert "1 lõi chưa được duyệt" in texts            # A3
    assert "1 lõi đánh dấu" in texts                     # A2 unsure
    assert "a" in texts and "còn màn chưa duyệt" in texts
    assert {w["level"] for w in o["warnings"]} == {"bad", "warn"}
    stale_rows = [{"dataset": "meta_comps", "status": "stale", "detail": "patch 18.5 < 18.6"},
                  {"dataset": "name_index", "status": "fresh", "detail": "set TFTSet18"}]
    upd = [w for w in build_overview(tmp_path, None, stale_rows)["warnings"] if w["tab"] == "update"]
    assert len(upd) == 1 and "meta_comps (patch 18.5 < 18.6)" in upd[0]["text"]


def test_build_overview_without_report_or_files(tmp_path):
    o = build_overview(tmp_path)
    assert o["videos"]["total"] == 0 and o["features"]["total"] == 0 and o["warnings"] == []


def test_short_source():
    assert short_source("manual-audit:tempo (from llm:gemini-3.5)") == \
        {"kind": "manual", "label": "duyệt tay · tempo", "origin": "LLM"}
    assert short_source("manual-audit:a,b,c,d (from deterministic-v2)")["label"] == "duyệt tay · a · b · c …"
    assert short_source("manual-audit:categories,category,tempo")["label"] == "duyệt tay · categories · tempo"
    assert short_source("llm:gemini")["kind"] == "llm"
    assert short_source("deterministic-v2") == {"kind": "rule", "label": "luật", "origin": "deterministic-v2"}


def test_build_feature_rows_joins_review_and_desc():
    augments = {"B": {"api_name": "B", "name": "beta", "extraction_method": "llm:x"},
                "A": {"api_name": "A", "name": "Alpha", "extraction_method": "deterministic-v2"}}
    items = [{"apiName": "A", "isAugment": True, "desc": "Gain @X@ gold", "effects": {"X": 3}}]
    rows = build_feature_rows(augments, {"B": {"verdict": "wrong", "note": "n"}}, items,
                              lambda d, e: d.replace("@X@", str(e["X"])))
    assert [r["api_name"] for r in rows] == ["A", "B"]
    assert rows[0]["desc"] == "Gain 3 gold" and rows[1]["desc"] == ""
    assert (rows[1]["verdict"], rows[1]["note"], rows[1]["source"]["kind"]) == ("wrong", "n", "llm")


def test_build_feature_rows_adds_vietnamese_name():
    augments = {"A": {"api_name": "A", "name": "Zeta Dice", "extraction_method": "llm:x"},
                "B": {"api_name": "B", "name": "Alpha", "extraction_method": "llm:x"}}
    vi = [{"apiName": "A", "isAugment": True, "name": "Xúc Xắc", "desc": "Nhận @X@ vàng", "effects": {"X": 2}}]
    rows = build_feature_rows(augments, {}, [], lambda d, e: d.replace("@X@", str(e["X"])), vi)
    by = {r["api_name"]: r for r in rows}
    assert (by["A"]["name_vi"], by["A"]["desc_vi"]) == ("Xúc Xắc", "Nhận 2 vàng")
    assert by["B"]["name_vi"] == "" and by["B"]["desc_vi"] == ""
    assert [r["api_name"] for r in rows] == ["B", "A"]      # xep theo ten Viet (thieu thi ten Anh)
