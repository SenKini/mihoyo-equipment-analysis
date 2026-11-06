"""应用设置：键值表，默认值写在这里，缺行就用默认。"""

from __future__ import annotations

import sqlite3

DEFAULTS: dict[str, str] = {
    "default_target": "22",
    "daily_stamina": "180",
}


def all_settings(conn: sqlite3.Connection) -> dict[str, str]:
    values = dict(DEFAULTS)
    for row in conn.execute("SELECT key, value FROM settings"):
        values[str(row["key"])] = str(row["value"])
    return values


def set_many(conn: sqlite3.Connection, values: dict[str, str]) -> None:
    with conn:
        conn.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT (key) DO UPDATE SET value = excluded.value",
            list(values.items()),
        )
