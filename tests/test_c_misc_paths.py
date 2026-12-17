"""Audit C10/C15/C18: video_dir doc bien moi truong, run_evaluation bao thieu thu muc, fingerprint thay doi theo icon."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

from src.replay_web.service import inputs_fingerprint
from src.utils.paths import DEFAULT_VIDEO_DIR, video_dir

ROOT = Path(__file__).resolve().parents[1]


def test_video_dir_default_and_env_override(monkeypatch, tmp_path):
    monkeypatch.delenv("TFT_VIDEO_DIR", raising=False)
    assert video_dir() == Path(DEFAULT_VIDEO_DIR)
    monkeypatch.setenv("TFT_VIDEO_DIR", str(tmp_path))
    assert video_dir() == tmp_path


def test_run_evaluation_reports_missing_scenarios_dir(tmp_path, capsys):
    spec = importlib.util.spec_from_file_location("run_evaluation_t", ROOT / "scripts" / "run_evaluation.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    code = mod.main(["--scenarios", str(tmp_path / "khong_co")])
    err = capsys.readouterr().err
    assert code == 2 and "Khong thay thu muc tinh huong" in err


def test_fingerprint_changes_when_icon_changes(tmp_path):
    icon = tmp_path / "data" / "augment_icons" / "a.png"
    icon.parent.mkdir(parents=True)
    icon.write_bytes(b"1")
    before = inputs_fingerprint(None, root=tmp_path)
    icon.write_bytes(b"22")
    os.utime(icon, ns=(icon.stat().st_atime_ns, icon.stat().st_mtime_ns + 10**9))
    assert inputs_fingerprint(None, root=tmp_path) != before
