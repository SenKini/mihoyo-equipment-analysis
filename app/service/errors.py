"""服务层统一异常：api 层按类型映射 HTTP 状态码。"""

from __future__ import annotations


class InvalidInputError(ValueError):
    """输入不合法（422）。"""


class CharacterNotFoundError(LookupError):
    """角色不存在（404）。"""


class AccountNotFoundError(LookupError):
    """账号不存在（404）。"""


class ShowcaseError(RuntimeError):
    """展柜读取失败（502）；code 是接口/网络分支。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
