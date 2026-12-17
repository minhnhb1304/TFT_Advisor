"""Job va khoa ghi cua admin hub (src/admin_hub/jobs.py, guard.py; docs/admin-hub/operations.md).
Khong chay script that: runner gia; git gia; thu muc tam."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

from src.admin_hub.guard import PlanTokens, backup, git_dirty, load_freeze
from src.admin_hub.jobs import JOBS, JobRunner, apply_phrase, command, refresh_phrase

PREVIEW_OUT = """patch hien tai: 19.1  (phieu: {'metatft': '19.1'})
  ra ngay: 2026-12-03 [detected] (chua ghi, --preview)

ke hoach:
  skip    fetch_locale             output con moi
  run     crawl_metatft_tiers      augment_tiers_backup=stale
"""
APPLY_OUT = "ap nhan tay: 3 dong doi | unsure bo qua: 0 | chua duyet: 0\n"


class FakeRun:
    def __init__(self, code=0, out="ok\n", timeout=False):
        self.calls, self.code, self.out, self.timeout = [], code, out, timeout

    def __call__(self, cmd, **kw):
        self.calls.append(cmd)
        if self.timeout:
            raise subprocess.TimeoutExpired(cmd, kw["timeout"], output=b"partial")
        return subprocess.CompletedProcess(cmd, self.code, self.out, "")


def set_freeze(root: Path, frozen: bool) -> None:
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "config/data_freeze.yaml").write_text(
        f"frozen: {'true' if frozen else 'false'}\npatch: '18.6'\nreason: test\n", encoding="utf-8")


def runner(root: Path, fake: FakeRun | None = None, dirty=None, frozen: bool = False) -> JobRunner:
    set_freeze(root, frozen)
    return JobRunner(root, root / ".cache/admin_hub", fake or FakeRun(), background=False,
                     dirty=dirty or (lambda r: []))


def get_plan(run: JobRunner, fake: FakeRun, dry: str) -> dict:
    fake.out = PREVIEW_OUT if dry == "refresh_preview" else APPLY_OUT
    code, res = run.run({"job": dry})
    assert code == 200 and res["plan"]["token"]
    return res["plan"]


def backups(root: Path) -> list[Path]:
    return list((root / ".cache/admin_hub").glob("backup-*"))


def test_load_freeze_defaults_to_locked(tmp_path):
    assert load_freeze(tmp_path)["frozen"] is True                      # thieu file
    (tmp_path / "config").mkdir()
    (tmp_path / "config/data_freeze.yaml").write_text("frozen: [oops", encoding="utf-8")
    assert load_freeze(tmp_path)["frozen"] is True                      # file hong
    (tmp_path / "config/data_freeze.yaml").write_text("patch: '18.6'\n", encoding="utf-8")
    assert load_freeze(tmp_path)["frozen"] is True                      # khong ghi `frozen`
    set_freeze(tmp_path, False)
    assert load_freeze(tmp_path)["frozen"] is False


def test_repo_freeze_file_is_locked():
    """File that trong repo: 18.6 la ban cuoi, phai dang khoa."""
    f = load_freeze(Path(__file__).resolve().parent.parent)
    assert f["frozen"] is True and f["patch"] == "18.6"


def test_plan_phrases():
    assert refresh_phrase(PREVIEW_OUT) == ("19.1", "")
    assert refresh_phrase(PREVIEW_OUT.replace("  run ", "  skip "))[0] is None
    assert refresh_phrase("loi mang")[0] is None
    assert apply_phrase(APPLY_OUT) == ("ghi 3", "")
    assert apply_phrase("ap nhan tay: 0 dong doi | ...")[0] is None


def test_plan_tokens_single_use_family_and_expiry():
    now = [0.0]
    toks = PlanTokens(ttl_s=10, clock=lambda: now[0])
    t = toks.issue("refresh", "19.1")["token"]
    assert toks.consume(t, "apply_review", "19.1")                       # sai ho
    assert "gõ xác nhận" in toks.consume(t, "refresh", "19.0")
    assert toks.consume(t, "refresh", " 19.1 ") is None
    assert toks.consume(t, "refresh", "19.1")                            # chi dung mot lan
    t2 = toks.issue("refresh", "19.1")["token"]
    t3 = toks.issue("refresh", "19.2")["token"]                          # ke hoach moi thay ke hoach cu
    assert toks.consume(t2, "refresh", "19.1")
    now[0] = 11
    assert "quá hạn" in toks.consume(t3, "refresh", "19.2")


def test_jobs_reject_unknown(tmp_path):
    run = runner(tmp_path)
    assert run.run({"job": "rm -rf"})[0] == 400
    assert run.run({"job": ["plan_advice"]})[0] == 400


def test_frozen_blocks_every_write_even_with_valid_plan(tmp_path):
    fake = FakeRun()
    run = runner(tmp_path, fake, frozen=True)
    for dry, write in (("refresh_preview", "refresh_run"), ("apply_review_dry", "apply_review_write")):
        plan = get_plan(run, fake, dry)                                   # chay thu van duoc khi khoa
        code, res = run.run({"job": write, "token": plan["token"], "confirm_text": plan["phrase"]})
        assert code == 423 and "khoá" in res["error"]
    assert all(c[-1] != "--write" and c[-1].endswith(("--preview", "apply_manual_review.py")) for c in fake.calls)
    assert backups(tmp_path) == []


def test_unlock_needs_restart_but_relock_is_immediate(tmp_path):
    fake = FakeRun()
    run = runner(tmp_path, fake, frozen=True)
    set_freeze(tmp_path, False)                                           # sua file khi hub dang chay
    assert run.freeze()["frozen"] and run.freeze()["pending_unlock"]
    plan = get_plan(run, fake, "refresh_preview")
    assert run.run({"job": "refresh_run", "token": plan["token"], "confirm_text": "19.1"})[0] == 423
    run2 = runner(tmp_path, fake, frozen=False)                           # "khoi dong lai" khi file da mo
    set_freeze(tmp_path, True)                                            # khoa lai: co hieu luc ngay
    plan = get_plan(run2, fake, "refresh_preview")
    assert run2.run({"job": "refresh_run", "token": plan["token"], "confirm_text": "19.1"})[0] == 423


def test_write_needs_plan_and_exact_phrase(tmp_path):
    fake = FakeRun()
    run = runner(tmp_path, fake)
    assert run.run({"job": "refresh_run"})[0] == 403
    plan = get_plan(run, fake, "refresh_preview")
    code, res = run.run({"job": "refresh_run", "token": plan["token"], "confirm_text": "19"})
    assert code == 403 and "19.1" in res["error"]
    plan = get_plan(run, fake, "refresh_preview")
    code, res = run.run({"job": "refresh_run", "token": plan["token"], "confirm_text": "19.1"})
    assert code == 200 and res["passed"] and res["backup"].startswith(".cache/admin_hub/backup-")
    assert fake.calls[-1][-1].endswith("refresh_data.py")
    assert run.run({"job": "refresh_run", "token": plan["token"], "confirm_text": "19.1"})[0] == 403


def test_write_refused_when_data_dirty_or_git_unknown(tmp_path):
    for dirty, word in ((lambda r: ["data/core_items.json"], "chưa commit"), (lambda r: None, "git")):
        fake = FakeRun()
        run = runner(tmp_path, fake, dirty=dirty)
        plan = get_plan(run, fake, "apply_review_dry")
        code, res = run.run({"job": "apply_review_write", "token": plan["token"], "confirm_text": plan["phrase"]})
        assert code == 409 and word in res["error"]
    assert backups(tmp_path) == []


def test_failed_dry_run_gives_no_plan(tmp_path):
    run = runner(tmp_path, FakeRun(code=1, out=PREVIEW_OUT))
    _, res = run.run({"job": "refresh_preview"})
    assert res["plan"] == {"token": None, "reason": "chạy thử không thành công"}


def test_backup_copies_and_keeps_latest(tmp_path):
    (tmp_path / "data/cdragon_cache").mkdir(parents=True)
    (tmp_path / "data/a.json").write_text("{}", encoding="utf-8")
    (tmp_path / "data/cdragon_cache/en_us.json").write_text("{}", encoding="utf-8")
    dest = tmp_path / "bk"
    for i in range(3):
        (dest / f"backup-2026010{i}-000000").mkdir(parents=True)
    out = backup(tmp_path, dest, keep=2)
    assert (out / "data/a.json").is_file() and (out / "data/cdragon_cache/en_us.json").is_file()
    assert len(list(dest.glob("backup-*"))) == 2 and out.exists()


def test_git_dirty_ignores_untracked():
    proc = subprocess.CompletedProcess([], 0, " M data/a.json\n?? data/new.json\n", "")
    assert git_dirty(Path("."), runner=lambda *a, **k: proc) == ["data/a.json"]
    assert git_dirty(Path("."), runner=lambda *a, **k: subprocess.CompletedProcess([], 128, "", "")) is None


def test_job_command_lines():
    root = Path("R")
    # Chay tu hub ghi ban ghi vao data/eval/runs/hub, khong lan voi lan chay chinh thuc (audit #11)
    assert command(JOBS["plan_advice"], root)[1:] == [str(root / "scripts/eval_plan_advice.py"),
                                                      "--runs-dir", "data/eval/runs/hub"]
    assert command(JOBS["refresh_preview"], root)[1:] == [str(root / "scripts/refresh_data.py"), "--preview"]
    assert command(JOBS["refresh_run"], root)[1:] == [str(root / "scripts/refresh_data.py")]
    assert {n for n, j in JOBS.items() if j.writes} == {"apply_review_write", "refresh_run"}


def test_job_logs_and_busy(tmp_path):
    run = runner(tmp_path, FakeRun(code=1, out="fail"))
    code, res = run.run({"job": "item_reading"})
    assert code == 200 and res["passed"] is False and res["label"] == "Lỗi (mã 1)"
    assert (tmp_path / res["log"]).read_text(encoding="utf-8") == "fail"
    run.lock.acquire()
    run.running = {"job": "plan_advice"}
    assert run.run({"job": "item_reading"})[0] == 409


def test_background_job_reports_through_status(tmp_path):
    done = []
    bg = JobRunner(tmp_path, tmp_path / "logs", FakeRun(), on_done=done.append)
    assert bg.run({"job": "plan_advice"})[0] == 202
    for _ in range(200):
        if done:
            break
        time.sleep(0.01)
    status = bg.status()
    assert done and status["running"] is None
    assert next(j for j in status["jobs"] if j["name"] == "plan_advice")["last"]["passed"]


def test_job_timeout(tmp_path):
    run = runner(tmp_path, FakeRun(timeout=True))
    code, res = run.run({"job": "offline_eval"})
    assert code == 200 and res["exit_code"] is None and "quá 120 s" in res["stderr"]
    assert res["stdout"] == "partial"


def test_hub_review_saves_follow_job_freeze(tmp_path):
    """Hub dung chung khoa voi job ghi: trang tri thuc bi tu choi (423), nhan do / playtest khong bi
    khoa dong bang. Khong ghi gi vao data/ that: luu bi tu choi truoc khi goi save()."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import admin_hub  # noqa: PLC0415

    router = admin_hub.build_router(runner(tmp_path, frozen=True))
    for page in ("features", "core-items", "plan-labels", "reason-kinds", "item-grants"):
        reply = router.dispatch("POST", f"/review/{page}/api/save", b"{}")
        assert reply.code == 423, page
        assert router.dispatch("GET", f"/review/{page}/api/lock").body != b'{"write_lock": null}', page
    assert router.dispatch("GET", "/review/item-labels/api/lock").body == b'{"write_lock": null}'
