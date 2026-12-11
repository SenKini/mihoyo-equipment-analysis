"""建表与迁移：只靠 PRAGMA user_version 一步步往前走。"""

from __future__ import annotations

import sqlite3

SCHEMA_VERSION = 6

_V1_CHARACTERS = """
CREATE TABLE IF NOT EXISTS characters (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    name       TEXT    NOT NULL,
    game       TEXT    NOT NULL,
    created_at TEXT    NOT NULL
)
"""

_V2_TABLES = (
    """
    CREATE TABLE IF NOT EXISTS gear (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        character_id  INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
        slot_id       TEXT    NOT NULL,
        set_code      TEXT    NOT NULL,
        main_stat_id  TEXT    NOT NULL,
        substats      TEXT    NOT NULL,
        created_at    TEXT    NOT NULL,
        updated_at    TEXT    NOT NULL,
        UNIQUE (character_id, slot_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS configs (
        character_id INTEGER PRIMARY KEY REFERENCES characters(id) ON DELETE CASCADE,
        target_rolls INTEGER NOT NULL,
        mains        TEXT    NOT NULL,
        counted      TEXT    NOT NULL,
        updated_at   TEXT    NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
)

_V3_CONFIGS_WITHOUT_TARGET = (
    """
    CREATE TABLE IF NOT EXISTS configs_v3 (
        character_id INTEGER PRIMARY KEY REFERENCES characters(id) ON DELETE CASCADE,
        mains        TEXT    NOT NULL,
        counted      TEXT    NOT NULL,
        updated_at   TEXT    NOT NULL
    )
    """,
    """
    INSERT INTO configs_v3 (character_id, mains, counted, updated_at)
    SELECT character_id, mains, counted, updated_at FROM configs
    """,
    "DROP TABLE configs",
    "ALTER TABLE configs_v3 RENAME TO configs",
)

# 配装：{部位 id: 代号}，空对象表示按游戏的默认配装（见 app/core/sets.py）。
_V4_CONFIGS_WITH_SETS = ("ALTER TABLE configs ADD COLUMN sets TEXT NOT NULL DEFAULT '{}'",)

# 展柜来源：导入的角色记住「游戏:UID:角色 ID」，改名后再导仍能对上，不新建重复角色。
_V5_CHARACTERS_WITH_SHOWCASE = (
    "ALTER TABLE characters ADD COLUMN showcase_id TEXT",
    "CREATE UNIQUE INDEX IF NOT EXISTS characters_showcase_id "
    "ON characters (showcase_id) WHERE showcase_id IS NOT NULL",
)

# 同一游戏的多个 UID：名字只是标签，UID 才是身份；角色归到账号下便于分开看。
_V6_ACCOUNTS = (
    """
    CREATE TABLE IF NOT EXISTS accounts (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        game       TEXT    NOT NULL,
        name       TEXT    NOT NULL,
        uid        TEXT    NOT NULL,
        created_at TEXT    NOT NULL,
        UNIQUE (game, uid)
    )
    """,
    "ALTER TABLE characters ADD COLUMN account_id INTEGER REFERENCES accounts(id) "
    "ON DELETE SET NULL",
    "CREATE INDEX IF NOT EXISTS characters_account ON characters (account_id)",
)

MIGRATIONS: dict[int, tuple[str, ...]] = {
    1: (_V1_CHARACTERS,),
    2: _V2_TABLES,
    3: _V3_CONFIGS_WITHOUT_TARGET,
    4: _V4_CONFIGS_WITH_SETS,
    5: _V5_CHARACTERS_WITH_SHOWCASE,
    6: _V6_ACCOUNTS,
}


def migrate(conn: sqlite3.Connection) -> None:
    """把库升到 SCHEMA_VERSION；每步一个事务，失败不留半截。"""
    current = int(conn.execute("PRAGMA user_version").fetchone()[0])
    for version in range(current + 1, SCHEMA_VERSION + 1):
        statements = MIGRATIONS.get(version)
        if statements is None:
            continue
        with conn:
            for statement in statements:
                conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {version}")
