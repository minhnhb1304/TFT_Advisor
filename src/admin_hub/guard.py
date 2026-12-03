"""Khoa cho cac job GHI du lieu cua admin hub (docs/admin-hub/operations.md).

Bon lop, deu kiem o server (giao dien chi phan anh lai):
    1. Dong bang: config/data_freeze.yaml `frozen: true` -> moi job ghi bi tu choi. Hub KHONG co
       API nao sua file nay; muon mo khoa phai sua tay roi khoi dong lai hub.
    2. Ke hoach truoc: job ghi can ma ke hoach (`token`) do lan chay thu thanh cong cung ho cap,
       het han sau PLAN_TTL_S, dung mot lan.
    3. Go xac nhan: `confirm_text` phai trung cum tu ma lan chay thu dua ra (vd patch dich "19.1").
    4. Truoc khi ghi: data/ + config/data_sources.yaml sach tren git (hoan tac duoc bang git), va
       sao luu ca phan git khong giu (data/cdragon_cache) vao .cache/admin_hub/backup-<thoi gian>/.
"""

from __future__ import annotations

import secrets
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import yaml

FREEZE_FILE = Path("config/data_freeze.yaml")
GIT_WATCHED = ("data", "config/data_sources.yaml")
BACKUP_GLOBS = ("data/*.json", "data/cdragon_cache/*.json", "config/data_sources.yaml")
PLAN_TTL_S = 600
KEEP_BACKUPS = 5


def load_freeze(root: Path) -> dict:
    """Thieu file hoac hong thi coi nhu DANG KHOA: khong ro thi khong cho ghi."""
    path = root / FREEZE_FILE
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        return {"frozen": True, "patch": None, "reason": f"không đọc được {FREEZE_FILE.as_posix()}: {exc}",
                "file": FREEZE_FILE.as_posix()}
    return {"frozen": raw.get("frozen") is not False, "patch": str(raw["patch"]) if raw.get("patch") else None,
            "since": str(raw.get("since") or ""), "reason": str(raw.get("reason") or ""),
            "file": FREEZE_FILE.as_posix()}


def git_dirty(root: Path, paths: tuple[str, ...] = GIT_WATCHED, runner=subprocess.run) -> list[str] | None:
    """File da theo doi bi sua (bo qua file moi `??`). None = khong hoi duoc git -> coi nhu ban."""
    try:
        proc = runner(["git", "status", "--porcelain", "--", *paths], cwd=root, capture_output=True,
                      text=True, encoding="utf-8", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return [line[3:] for line in proc.stdout.splitlines() if line and not line.startswith("??")]


def backup(root: Path, dest_dir: Path, keep: int = KEEP_BACKUPS) -> Path:
    """Chep cac file job ghi co the dung toi; giu `keep` ban moi nhat."""
    dest = dest_dir / f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    for pattern in BACKUP_GLOBS:
        for src in root.glob(pattern):
            target = dest / src.relative_to(root)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    old = sorted(p for p in dest_dir.glob("backup-*") if p.is_dir())
    for p in old[:-keep]:
        shutil.rmtree(p, ignore_errors=True)
    return dest


@dataclass
class PlanToken:
    id: str
    family: str
    phrase: str
    expires: float


class PlanTokens:
    """Ma ke hoach: lan chay thu thanh cong cap, job ghi cung ho dung mot lan."""

    def __init__(self, ttl_s: float = PLAN_TTL_S, clock=time.monotonic) -> None:
        self.ttl_s, self.clock = ttl_s, clock
        self.lock = threading.Lock()
        self.tokens: dict[str, PlanToken] = {}

    def issue(self, family: str, phrase: str) -> dict:
        with self.lock:
            # Ke hoach moi thay ke hoach cu cung ho: chi ke hoach vua xem moi ghi duoc
            self.tokens = {k: t for k, t in self.tokens.items() if t.family != family}
            tok = PlanToken(secrets.token_hex(8), family, phrase, self.clock() + self.ttl_s)
            self.tokens[tok.id] = tok
        return {"token": tok.id, "phrase": phrase, "ttl_s": self.ttl_s}

    def consume(self, token: str | None, family: str, confirm_text: str | None) -> str | None:
        """None = hop le (va da dung). Nguoc lai tra ly do tu choi."""
        with self.lock:
            tok = self.tokens.get(token or "")
            if tok is None or tok.family != family:
                return "chưa có kế hoạch hợp lệ: chạy thử trước"
            if self.clock() > tok.expires:
                del self.tokens[tok.id]
                return "kế hoạch đã quá hạn: chạy thử lại"
            if (confirm_text or "").strip() != tok.phrase:
                return f"gõ xác nhận chưa đúng (cần đúng \"{tok.phrase}\")"
            del self.tokens[tok.id]
        return None
