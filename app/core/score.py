"""词条数与评分：整数口径，不引入权重。

词条数 = 计入清单里的副词条各自占的档数之和；满档 9 条（4 条初始 + 5 次强化）。
"""

from __future__ import annotations

MAX_ROLLS = 9


def score_from_rolls(rolls: int) -> int:
    """百分制：以满档 9 条为 100。"""
    return round(rolls / MAX_ROLLS * 100)
