"""硬禁止的机检：这些规则以前只写在 AGENTS.md 里，靠人记、靠评审。

它们保护的是产品承诺（不落库、不写系统目录、数据包不带角色名单）：
违反时不会有别的测试变红，只会安静地坏掉，所以单独立断言。
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from app.db.connect import init_db

ROOT = Path(__file__).resolve().parents[1]

# 概率与成本每次现算，不落库（AGENTS.md 反默认约定）。
COST_FIELDS = {
    "p_set",
    "p_slot",
    "p_main",
    "p_sub",
    "p_hit",
    "expected_runs",
    "target_rolls",
}

# 一切可写文件在 exe 同目录（data/、logs/）；不写 AppData、不写注册表。
# PROGRAMDATA 不在名单里：app/relaunch.py 只拿它当纯英文解包临时目录的候选，不存用户数据。
SYSTEM_WRITERS = ("AppData", "APPDATA", "LOCALAPPDATA", "winreg", "HKEY")

# 静态数据包只许这几个顶层键；出现 characters / avatars 就是塞了角色名单。
GAME_DATA_KEYS = {"schema_version", "game", "label", "source", "drop", "rules", "substats", "slots"}


def _python_sources(*rels: str) -> list[Path]:
    found: list[Path] = []
    for rel in rels:
        target = ROOT / rel
        found.extend([target] if target.is_file() else sorted(target.rglob("*.py")))
    return found


def test_cost_is_never_persisted(tmp_path: Path) -> None:
    """迁移到底之后，库表里不许有概率与成本列。"""
    with sqlite3.connect(init_db(tmp_path / "ledger.db")) as conn:
        tables = [
            row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        ]
        columns = {
            table: {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
            for table in tables
        }
    leaked = {
        table: sorted(cols & COST_FIELDS) for table, cols in columns.items() if cols & COST_FIELDS
    }
    assert not leaked, f"库表里出现了算好的值：{leaked}"


def test_nothing_writes_to_system_dirs() -> None:
    """打包态只读资源在 _MEIPASS，可写目录一律走 app/paths.py。"""
    text = "\n".join(p.read_text(encoding="utf-8-sig") for p in _python_sources("app", "main.py"))
    leaked = [name for name in SYSTEM_WRITERS if name in text]
    assert not leaked, f"出现了系统目录/注册表写入：{leaked}"


def test_game_data_has_no_character_roster() -> None:
    """数据包里不许出现角色名单或角色元数据，角色名由用户自由输入。"""
    for path in sorted((ROOT / "app" / "data" / "games").glob("*.json")):
        extra = set(json.loads(path.read_text(encoding="utf-8"))) - GAME_DATA_KEYS
        assert not extra, f"{path.name} 多了顶层键：{sorted(extra)}"
