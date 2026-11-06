"""测试夹具：每个用例一个独立的临时数据库。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.api import create_app
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """带临时 db 的 TestClient；不碰仓库里的 data/ledger.db。"""
    app = create_app(db_path=tmp_path / "test.db")
    with TestClient(app) as test_client:
        yield test_client
