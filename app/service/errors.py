"""服务层统一异常：api 层按类型映射 HTTP 状态码。"""

from __future__ import annotations


class InvalidInputError(ValueError):
    """输入不合法（422）。"""


class CharacterNotFoundError(LookupError):
    """角色不存在（404）。"""
