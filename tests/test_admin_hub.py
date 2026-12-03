"""Tab Tong quan, bang dac trung va job cua admin hub (src/admin_hub/). Khong bat server,
khong chay script that: job dung runner gia."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from src.admin_hub.features_table import build_feature_rows, short_source
from src.admin_hub.jobs import JOBS, JobRunner, command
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


class FakeRun:
    def __init__(self, code=0, out="ok\n", timeout=False):
        self.calls, self.code, self.out, self.timeout = [], code, out, timeout

    def __call__(self, cmd, **kw):
        self.calls.append((cmd, kw))
        if self.timeout:
            raise subprocess.TimeoutExpired(cmd, kw["timeout"], output=b"partial")
        return subprocess.CompletedProcess(cmd, self.code, self.out, "")


def test_jobs_reject_unknown_and_unconfirmed_write(tmp_path):
    fake = FakeRun()
    runner = JobRunner(tmp_path, tmp_path / "logs", fake)
    assert runner.run({"job": "rm -rf"})[0] == 400
    assert runner.run({"job": ["plan_advice"]})[0] == 400
    assert runner.run({"job": "apply_review_write"})[0] == 400
    assert runner.run({"job": "apply_review_write", "confirm": "yes"})[0] == 400
    assert fake.calls == []
    code, res = runner.run({"job": "apply_review_write", "confirm": True})
    assert code == 200 and res["passed"]
    assert fake.calls[0][0][-2:] == [str(tmp_path / "scripts/apply_manual_review.py"), "--write"]


def test_job_command_lines():
    root = Path("R")
    assert command(JOBS["plan_advice"], root)[1:] == [str(root / "scripts/eval_plan_advice.py")]
    assert command(JOBS["offline_eval"], root)[1:] == [str(root / "scripts/run_evaluation.py")]
    assert command(JOBS["apply_review_dry"], root)[1:] == [str(root / "scripts/apply_manual_review.py")]
    assert all(not j.writes for n, j in JOBS.items() if n != "apply_review_write")


def test_job_logs_and_busy(tmp_path):
    runner = JobRunner(tmp_path, tmp_path / "logs", FakeRun(code=1, out="fail"))
    code, res = runner.run({"job": "item_reading"})
    assert code == 200 and res["passed"] is False and res["exit_code"] == 1
    assert (tmp_path / res["log"]).read_text(encoding="utf-8") == "fail"
    assert runner.status()["jobs"][1]["last"]["exit_code"] == 1
    runner.lock.acquire()
    runner.running = "plan_advice"
    assert runner.run({"job": "item_reading"})[0] == 409


def test_job_timeout(tmp_path):
    runner = JobRunner(tmp_path, tmp_path / "logs", FakeRun(timeout=True))
    code, res = runner.run({"job": "offline_eval"})
    assert code == 200 and res["exit_code"] is None and "quá 120 s" in res["stderr"]
    assert res["stdout"] == "partial"
