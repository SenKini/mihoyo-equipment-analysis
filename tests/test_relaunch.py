"""非 ASCII 解包目录的重启兜底：只测挑选目录和构造子进程，不真的重启。"""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import NoReturn

from app import relaunch


def test_is_ascii_by_encoding() -> None:
    assert relaunch.is_ascii("C:/Temp") is True
    assert relaunch.is_ascii("C:/中文/tmp") is False


def test_pick_ascii_temp_uses_writable_candidate(tmp_path: Path, monkeypatch: object) -> None:
    target = tmp_path / "ascii-tmp"
    monkeypatch.setattr(relaunch, "_candidates", lambda: [target])  # type: ignore[attr-defined]
    monkeypatch.setattr(relaunch, "is_ascii", lambda _path: True)  # type: ignore[attr-defined]
    assert relaunch.pick_ascii_temp() == target
    assert target.is_dir()


def test_pick_ascii_temp_skips_non_ascii_candidate(monkeypatch: object) -> None:
    monkeypatch.setattr(relaunch, "_candidates", lambda: [Path("C:/x/tmp")])  # type: ignore[attr-defined]
    monkeypatch.setattr(relaunch, "is_ascii", lambda _path: False)  # type: ignore[attr-defined]
    assert relaunch.pick_ascii_temp() is None


def test_relaunch_passes_clean_env(tmp_path: Path, monkeypatch: object) -> None:
    target = tmp_path / "ascii-tmp"
    target.mkdir()
    calls: list[dict[str, str]] = []

    def fake_popen(_argv: list[str], **kwargs: object) -> NoReturn:
        calls.append(kwargs["env"])  # type: ignore[arg-type]
        raise SystemExit(0)

    monkeypatch.setattr(relaunch, "_candidates", lambda: [target])  # type: ignore[attr-defined]
    monkeypatch.setattr(relaunch, "is_ascii", lambda _path: True)  # type: ignore[attr-defined]
    monkeypatch.setattr(relaunch.subprocess, "Popen", fake_popen)  # type: ignore[attr-defined]
    monkeypatch.setenv("_PYI_APPLICATION_HOME_DIR", "C:/x/_MEI1")  # type: ignore[attr-defined]

    with contextlib.suppress(SystemExit):
        relaunch.relaunch_with_ascii_temp()
    env = calls[0]
    assert env["TEMP"] == str(target)
    assert env["TMP"] == str(target)
    assert env[relaunch.MARKER] == "1"
    assert "_PYI_APPLICATION_HOME_DIR" not in env


def test_needs_relaunch_false_after_marker(monkeypatch: object) -> None:
    monkeypatch.setenv(relaunch.MARKER, "1")  # type: ignore[attr-defined]
    assert relaunch.needs_relaunch() is False
