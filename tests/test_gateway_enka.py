import json
import urllib.error
from email.message import Message
from pathlib import Path
from typing import Any

import pytest
from app.gateway import enka


def _fixture(name: str) -> dict[str, Any]:
    return json.loads((Path("tests/fixtures/enka") / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("game", "fixture", "path", "uid"),
    [
        ("genshin", "genshin.json", ("avatarInfoList",), "123456789"),
        ("hsr", "hsr.json", ("characters",), "101000001"),
        ("zzz", "zzz.json", ("PlayerInfo", "ShowcaseDetail", "AvatarList"), "10015231"),
    ],
)
def test_fetch_returns_raw_showcase(
    monkeypatch: pytest.MonkeyPatch,
    game: str,
    fixture: str,
    path: tuple[str, ...],
    uid: str,
) -> None:
    payload = _fixture(fixture)
    seen: dict[str, str] = {}

    def fake(url: str, timeout: float) -> dict[str, Any]:
        seen["url"] = url
        return payload

    monkeypatch.setattr(enka, "_get_json", fake)
    got = enka.fetch_showcase(game, uid)
    node: Any = got
    for key in path:
        node = node[key]
    assert isinstance(node, list)
    assert uid in seen["url"]


def test_bad_uid_is_rejected_before_network() -> None:
    with pytest.raises(enka.GatewayError) as info:
        enka.fetch_showcase("genshin", "123")
    assert info.value.code == "bad_uid"


def test_zzz_uid_is_eight_digits() -> None:
    with pytest.raises(enka.GatewayError) as info:
        enka.fetch_showcase("zzz", "123456789")
    assert info.value.code == "bad_uid"
    assert enka.check_uid("zzz", "10015231") == "10015231"


class _Response:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def __enter__(self) -> "_Response":
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def read(self) -> bytes:
        return self._body


def _raise(exc: BaseException) -> object:
    def fake(*args: object, **kwargs: object) -> object:
        raise exc

    return fake


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        (400, "bad_uid"),
        (404, "not_found"),
        (424, "maintenance"),
        (429, "rate_limited"),
        (500, "network"),
    ],
)
def test_http_errors_become_codes(
    monkeypatch: pytest.MonkeyPatch, code: int, expected: str
) -> None:
    exc = urllib.error.HTTPError("https://x", code, "err", Message(), None)
    monkeypatch.setattr(enka.urllib.request, "urlopen", _raise(exc))
    with pytest.raises(enka.GatewayError) as info:
        enka._get_json("https://x", 1.0)
    assert info.value.code == expected


def test_network_error_becomes_network(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(enka.urllib.request, "urlopen", _raise(urllib.error.URLError("boom")))
    with pytest.raises(enka.GatewayError) as info:
        enka._get_json("https://x", 1.0)
    assert info.value.code == "network"


def test_bad_json_becomes_bad_json(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(enka.urllib.request, "urlopen", lambda *a, **k: _Response(b"not json"))
    with pytest.raises(enka.GatewayError) as info:
        enka._get_json("https://x", 1.0)
    assert info.value.code == "bad_json"


def test_top_level_array_is_not_a_showcase(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(enka.urllib.request, "urlopen", lambda *a, **k: _Response(b"[]"))
    with pytest.raises(enka.GatewayError) as info:
        enka._get_json("https://x", 1.0)
    assert info.value.code == "bad_json"
