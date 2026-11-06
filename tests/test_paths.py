from pathlib import Path

import pytest
from app import paths


def test_dev_mode_points_at_repo_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(paths, "is_frozen", lambda: False)
    root = paths.app_dir()
    assert root == Path(paths.__file__).resolve().parent.parent


def test_frozen_mode_puts_writable_data_next_to_exe(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(paths, "is_frozen", lambda: True)
    monkeypatch.setattr(paths.sys, "executable", str(tmp_path / "词条台账.exe"))
    monkeypatch.setattr(paths.sys, "_MEIPASS", str(tmp_path / "_MEI1234"), raising=False)

    assert paths.app_dir() == tmp_path
    assert paths.resource_dir() == tmp_path / "_MEI1234"
    assert paths.user_data_dir() == tmp_path / "data"
    assert paths.log_dir() == tmp_path / "logs"


def test_ensure_writable_dirs_creates_both(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(paths, "app_dir", lambda: tmp_path)
    user, log = paths.ensure_writable_dirs()
    assert user.is_dir() and log.is_dir()
