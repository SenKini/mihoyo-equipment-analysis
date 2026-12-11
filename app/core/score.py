"""词条数与评分：整数口径，不引入权重。

词条数 = 计入清单里的副词条各自占的档数之和；满分按当前配置现算，
不写死 9（见 app/core/distribution.py 的 piece_max_rolls）。
"""

from __future__ import annotations


def score_from_rolls(rolls: int, max_rolls: int) -> int:
    """百分制：以这一件在当前配置下的上限为 100。"""
    if max_rolls <= 0:
        return 0
    return round(rolls / max_rolls * 100)
