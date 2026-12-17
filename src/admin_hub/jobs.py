"""Job cua admin hub: chay script trong danh sach trang, moi lan mot job (docs/admin-hub/phases.md P5,
docs/admin-hub/operations.md).

Trinh duyet chi gui ten job, va voi job ghi: ma ke hoach + cum tu xac nhan. Khong bao gio nhan
dong lenh hay tham so tu do. Job chay nen; trang hoi `status()` de biet tien do. Stdout/stderr
ghi vao .cache/admin_hub/<job>-<thoi gian>.txt.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from src.admin_hub.guard import PlanTokens, backup, git_dirty, load_freeze
from src.admin_hub.server import ROOT

RE_PATCH = re.compile(r"^patch hien tai: (\S+)", re.M)
RE_RUN_STEP = re.compile(r"^\s+run\s+\S+", re.M)
RE_APPLY = re.compile(r"^ap nhan tay: (\d+) dong doi", re.M)
HUB_RUNS_DIR = "data/eval/runs/hub"


def refresh_phrase(stdout: str) -> tuple[str | None, str]:
    """Cum tu xac nhan cho cap nhat: patch vua do. Khong co buoc `run` nao thi khong cap ma."""
    m = RE_PATCH.search(stdout)
    if not m:
        return None, "không đọc được patch từ kết quả dò"
    if not RE_RUN_STEP.search(stdout):
        return None, "kế hoạch không có bước nào cần chạy"
    return m.group(1), ""


def apply_phrase(stdout: str) -> tuple[str | None, str]:
    m = RE_APPLY.search(stdout)
    if not m:
        return None, "không đọc được số lõi sẽ đổi"
    if m.group(1) == "0":
        return None, "không có lõi nào cần áp"
    return f"ghi {m.group(1)}", ""


@dataclass(frozen=True)
class Job:
    name: str
    title: str
    script: str
    args: tuple[str, ...] = ()
    timeout_s: int = 60
    group: str = "eval"           # eval / review / update: tab nao hien job
    writes: bool = False          # ghi data/: qua du 4 lop khoa trong guard.py
    family: str = ""              # job chay thu va job ghi cung ho dung chung ma ke hoach
    plan: Callable[[str], tuple[str | None, str]] | None = None   # job chay thu: stdout -> cum tu
    estimate: str = ""


JOBS: dict[str, Job] = {j.name: j for j in (
    # Chay tu hub ghi ban ghi vao thu muc rieng: khong lan voi lan chay chinh thuc data/eval/runs/
    Job("plan_advice", "Gợi ý lõi theo hướng (dev)", "scripts/eval_plan_advice.py",
        ("--runs-dir", HUB_RUNS_DIR), estimate="~1 s"),
    Job("item_reading", "Đọc đồ (dev)", "scripts/eval_item_reading.py", estimate="~4 s"),
    Job("offline_eval", "Đánh giá offline (kịch bản)", "scripts/run_evaluation.py", timeout_s=120, estimate="~20 s"),
    Job("apply_review_dry", "Áp bản duyệt: chạy thử", "scripts/apply_manual_review.py", group="review",
        family="apply_review", plan=apply_phrase, estimate="~1 s"),
    Job("apply_review_write", "Áp bản duyệt: ghi", "scripts/apply_manual_review.py", ("--write",), group="review",
        writes=True, family="apply_review", estimate="~1 s"),
    Job("refresh_preview", "Dò patch + lập kế hoạch", "scripts/refresh_data.py", ("--preview",), group="update",
        family="refresh", plan=refresh_phrase, timeout_s=120, estimate="~10 s, cần mạng"),
    Job("refresh_run", "Cập nhật dữ liệu theo patch", "scripts/refresh_data.py", group="update",
        writes=True, family="refresh", timeout_s=1800, estimate="vài phút, cần mạng"),
)}

EVAL_JOBS = tuple(n for n, j in JOBS.items() if j.group == "eval")


def python_exe(root: Path = ROOT) -> str:
    venv = root / ".venv" / "Scripts" / "python.exe"
    return str(venv) if venv.is_file() else sys.executable


def command(job: Job, root: Path = ROOT) -> list[str]:
    return [python_exe(root), str(root / job.script), *job.args]


class JobRunner:
    """Moi lan mot job, chay nen. `run` kiem het dieu kien TRUOC khi bat dau, roi tra 202."""

    def __init__(self, root: Path = ROOT, log_dir: Path | None = None, runner=subprocess.run,
                 tokens: PlanTokens | None = None, background: bool = True, dirty=git_dirty,
                 on_done: Callable[[dict], None] | None = None) -> None:
        self.root = root
        self.log_dir = log_dir or root / ".cache" / "admin_hub"
        self.runner = runner
        self.tokens = tokens or PlanTokens()
        self.background = background
        self.dirty = dirty
        self.on_done = on_done
        self.lock = threading.Lock()
        self.running: dict | None = None
        self.last: dict[str, dict] = {}
        # Khoa doc luc khoi dong: mo khoa (sua file) chi co hieu luc sau khi khoi dong lai hub,
        # con khoa lai thi co hieu luc ngay.
        self.freeze_at_start = load_freeze(root)

    def freeze(self) -> dict:
        now = load_freeze(self.root)
        if self.freeze_at_start["frozen"] and not now["frozen"]:
            return {**self.freeze_at_start, "pending_unlock": True,
                    "reason": self.freeze_at_start["reason"] + " (File đã mở khoá: khởi động lại hub để có hiệu lực.)"}
        return now

    def status(self) -> dict:
        running = None
        if self.running:
            running = {**self.running, "elapsed_s": round(time.monotonic() - self.running["t0"], 1)}
            running.pop("t0")
        return {"running": running, "freeze": self.freeze(),
                "jobs": [{"name": j.name, "title": j.title, "group": j.group, "estimate": j.estimate,
                          "writes": j.writes, "family": j.family, "last": self.last.get(j.name)}
                         for j in JOBS.values()]}

    def check_write(self, job: Job, payload: dict) -> tuple[int, str] | None:
        """Lop 1-3 cua guard.py (lop 4 - sao luu - lam ngay truoc khi chay)."""
        freeze = self.freeze()
        if freeze["frozen"]:
            return 423, (f"dữ liệu đang khoá ở patch {freeze['patch'] or '?'}: {freeze['reason']} "
                         f"Muốn mở khoá phải sửa tay {freeze['file']} rồi khởi động lại hub.")
        dirty = self.dirty(self.root)
        if dirty is None:
            return 409, "không hỏi được git: không ghi khi chưa chắc hoàn tác được"
        if dirty:
            return 409, f"data/ đang có thay đổi chưa commit ({', '.join(dirty[:5])}): commit hoặc hoàn tác trước khi ghi"
        reason = self.tokens.consume(payload.get("token"), job.family, payload.get("confirm_text"))
        if reason:
            return 403, reason
        return None

    def run(self, payload: dict) -> tuple[int, dict]:
        """(ma HTTP, ket qua). 202 = da bat dau; ket qua sau do o status()['jobs'][..]['last']."""
        payload = payload if isinstance(payload, dict) else {}
        name = payload.get("job")
        job = JOBS.get(name) if isinstance(name, str) else None
        if job is None:
            return 400, {"ok": False, "error": f"không có job \"{name}\""}
        if not self.lock.acquire(blocking=False):
            return 409, {"ok": False, "error": f"đang chạy {self.running and self.running['job']}, chờ xong rồi thử lại"}
        try:
            if job.writes:
                refused = self.check_write(job, payload)
                if refused:
                    self.lock.release()
                    return refused[0], {"ok": False, "error": refused[1]}
            self.running = {"job": job.name, "title": job.title, "t0": time.monotonic(),
                            "started_at": datetime.now().isoformat(timespec="seconds")}
        except BaseException:
            self.lock.release()
            raise
        if self.background:
            threading.Thread(target=self._finish, args=(job,), daemon=True).start()
            return 202, {"ok": True, "started": job.name}
        return 200, {"ok": True, **self._finish(job)}

    def _finish(self, job: Job) -> dict:
        try:
            result = self._run(job)
        except Exception as exc:  # noqa: BLE001 - loi cua hub cung phai ve trang, khong treo "dang chay"
            result = {"job": job.name, "exit_code": None, "passed": False, "label": "Lỗi hub",
                      "stdout": "", "stderr": repr(exc), "elapsed_s": 0,
                      "finished_at": datetime.now().isoformat(timespec="seconds"), "log": None}
        finally:
            self.running = None
            self.lock.release()
        self.last[job.name] = result
        if self.on_done:
            self.on_done(result)
        return result

    def _run(self, job: Job) -> dict:
        backup_dir = None
        if job.writes:
            backup_dir = backup(self.root, self.log_dir)
        started = time.monotonic()
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        try:
            proc = self.runner(command(job, self.root), cwd=self.root, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=job.timeout_s,
                               env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            code, out, err = proc.returncode, proc.stdout or "", proc.stderr or ""
        except subprocess.TimeoutExpired as exc:
            code, out, err = None, _text(exc.stdout), _text(exc.stderr) + f"\nquá {job.timeout_s} s, đã dừng."
        elapsed = round(time.monotonic() - started, 1)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        log = self.log_dir / f"{job.name}-{stamp}.txt"
        log.write_text(out + ("\n--- stderr ---\n" + err if err else ""), encoding="utf-8")
        result = {"job": job.name, "exit_code": code, "passed": code == 0, "elapsed_s": elapsed,
                  "label": "Đạt" if code == 0 else "Quá thời gian" if code is None else f"Lỗi (mã {code})",
                  "finished_at": datetime.now().isoformat(timespec="seconds"),
                  "stdout": out[-20000:], "stderr": err[-5000:], "log": _rel(log, self.root),
                  "backup": _rel(backup_dir, self.root) if backup_dir else None}
        if job.plan:
            phrase, why = job.plan(out) if code == 0 else (None, "chạy thử không thành công")
            result["plan"] = self.tokens.issue(job.family, phrase) if phrase else {"token": None, "reason": why}
        return result


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix() if root in path.parents else str(path)


def _text(value) -> str:
    if value is None:
        return ""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value)
