"""展柜接口客户端：唯一对外出口。

只负责取回原始 JSON、把网络与 HTTP 错误归一成稳定错误码；
不写库、不判断业务、不解析具体装备字段。
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

USER_AGENT = "equipment-ledger/0.1 (local desktop tool)"
TIMEOUT_SECONDS = 8.0

_ENDPOINTS = {
    "genshin": "https://enka.network/api/uid/{uid}/",
    "hsr": "https://api.mihomo.me/sr_info_parsed/{uid}?lang=chs",
    "zzz": "https://enka.network/api/zzz/uid/{uid}/",
}
_HTTP_CODES = {400: "bad_uid", 404: "not_found", 424: "maintenance", 429: "rate_limited"}
# 绝区零 UID 是 8 位，原神/星铁是 9 位。
_UID_LENGTHS = {"genshin": 9, "hsr": 9, "zzz": 8}


class GatewayError(RuntimeError):
    """展柜读取失败：code 是给人看的分支依据，detail 只给日志。"""

    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(detail or code)
        self.code = code
        self.detail = detail


def url_for(game: str, uid: str) -> str:
    """按游戏拼接口地址；不在这里校验 UID 归属。"""
    try:
        template = _ENDPOINTS[game]
    except KeyError as exc:
        raise GatewayError("bad_game", game) from exc
    return template.format(uid=uid)


def uid_length(game: str) -> int:
    try:
        return _UID_LENGTHS[game]
    except KeyError as exc:
        raise GatewayError("bad_game", game) from exc


def check_uid(game: str, uid: str) -> str:
    text = str(uid).strip()
    expected = uid_length(game)
    if len(text) != expected or not text.isdigit():
        raise GatewayError("bad_uid", f"UID 必须是 {expected} 位数字：{uid!r}")
    return text


def _get_json(url: str, timeout: float) -> dict[str, Any]:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        raise GatewayError(_HTTP_CODES.get(exc.code, "network"), f"HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise GatewayError("network", str(exc)) from exc
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GatewayError("bad_json", str(exc)) from exc
    if not isinstance(payload, dict):
        raise GatewayError("bad_json", "顶层不是对象")
    return payload


def fetch_showcase(game: str, uid: str, *, timeout: float = TIMEOUT_SECONDS) -> dict[str, Any]:
    """取一个 UID 的公开展柜；失败抛 GatewayError，从不重试。"""
    return _get_json(url_for(game, check_uid(game, uid)), timeout)
