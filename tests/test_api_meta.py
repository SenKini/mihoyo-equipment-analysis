"""元信息端点：版本与游戏列表必须齐全。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_meta_returns_versions(client: TestClient) -> None:
    payload = client.get("/api/v1/meta").json()
    assert payload["app_version"]
    assert payload["data_version"] == "2026.11"
    assert payload["games"].split(",") == ["genshin", "hsr", "zzz"]
