"""Job cua admin hub: chay script trong danh sach trang, moi lan mot job (docs/admin-hub/phases.md P5).

Trinh duyet chi gui ten job (+ `confirm` cho job ghi); khong bao gio nhan dong lenh hay tham
so tu do. Stdout/stderr ghi vao .cache/admin_hub/<job>-<thoi gian>.txt.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from src.admin_hub.server import ROOT


@dataclass(frozen=True)
class Job:
    name: str
    title: str
    script: str
    args: tuple[str, ...] = ()
    timeout_s: int = 60
    writes: bool = False          # ghi data/: bat buoc `confirm: true`
    estimate: str = ""


JOBS: dict[str, Job] = {j.name: j for j in (
    Job("plan_advice", "Gợi ý lõi theo hướng (dev)", "scripts/eval_plan_advice.py", estimate="~1 s"),
    Job("item_reading", "Đọc đồ (dev)", "scripts/eval_item_reading.py", estimate="~4 s"),
    Job("offline_eval", "Đánh giá offline (kịch bản)", "scripts/run_evaluation.py", timeout_s=120, estimate="~20 s"),
    Job("apply_review_dry", "Áp bản duyệt: chạy thử", "scripts/apply_manual_review.py", estimate="~1 s"),
    Job("apply_review_write", "Áp bản duyệt: ghi", "scripts/apply_manual_review.py", ("--write",),
        writes=True, estimate="~1 s"),
)}

EVAL_JOBS = ("plan_advice", "item_reading", "offline_eval")


def python_exe(root: Path = ROOT) -> str:
    venv = root / ".venv" / "Scripts" / "python.exe"
    return str(venv) if venv.is_file() else sys.executable


def command(job: Job, root: Path = ROOT) -> list[str]:
    return [python_exe(root), str(root / job.script), *job.args]


class JobRunner:
    """Chay job dong bo trong luong cua request; `busy` cho trang biet dang co job khac."""

    def __init__(self, root: Path = ROOT, log_dir: Path | None = None, runner=subprocess.run) -> None:
        self.root = root
        self.log_dir = log_dir or root / ".cache" / "admin_hub"
        self.runner = runner
        self.lock = threading.Lock()
        self.running: str | None = None
        self.last: dict[str, dict] = {}

    def status(self) -> dict:
        return {"running": self.running,
                "jobs": [{"name": j.name, "title": j.title, "estimate": j.estimate, "writes": j.writes,
                          "last": self.last.get(j.name)} for j in JOBS.values()]}

    def run(self, payload: dict) -> tuple[int, dict]:
        """(ma HTTP, ket qua). Tu choi job la, job ghi thieu confirm, va khi dang co job khac."""
        name = (payload or {}).get("job")
        job = JOBS.get(name) if isinstance(name, str) else None
        if job is None:
            return 400, {"ok": False, "error": f"không có job \"{name}\""}
        if job.writes and payload.get("confirm") is not True:
            return 400, {"ok": False, "error": "job này ghi dữ liệu, cần xác nhận"}
        if not self.lock.acquire(blocking=False):
            return 409, {"ok": False, "error": f"đang chạy {self.running}, chờ xong rồi thử lại"}
        try:
            self.running = job.name
            result = self._run(job)
        finally:
            self.running = None
            self.lock.release()
        self.last[job.name] = result
        return 200, {"ok": True, **result}

    def _run(self, job: Job) -> dict:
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
        return {"job": job.name, "exit_code": code, "passed": code == 0, "elapsed_s": elapsed,
                "finished_at": datetime.now().isoformat(timespec="seconds"),
                "stdout": out[-20000:], "stderr": err[-5000:],
                "log": log.relative_to(self.root).as_posix() if self.root in log.parents else str(log)}


def _text(value) -> str:
    if value is None:
        return ""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value)
