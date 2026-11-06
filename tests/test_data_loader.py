import json
from pathlib import Path

import pytest
from app.data import loader
from app.data.loader import DataError, load_game


def _write(data_dir: Path, name: str, payload: object) -> None:
    path = data_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_load_meta_has_games() -> None:
    meta = loader.load_meta()
    assert meta["games"] == ["genshin", "hsr", "zzz"]


def test_unknown_game_is_rejected() -> None:
    with pytest.raises(DataError, match="未知游戏"):
        load_game("wuthering")


def test_every_slot_main_pool_sums_to_hundred() -> None:
    for game_id in loader.GAME_IDS:
        game = load_game(game_id)
        for slot in game.slots:
            total = sum(m.p for m in slot.main_stats)
            assert abs(total - 100.0) <= 0.06, f"{game_id}/{slot.id} = {total}"


def test_every_substat_has_matching_tiers_and_weights() -> None:
    for game_id in loader.GAME_IDS:
        for substat in load_game(game_id).substats:
            assert len(substat.tiers) == len(substat.tier_weights)
            assert abs(sum(substat.tier_weights) - 1.0) < 1e-6


def test_bad_schema_version_names_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader, "data_dir", lambda: tmp_path)
    loader._read.cache_clear()
    loader.load_game.cache_clear()
    _write(tmp_path, "games/genshin.json", {"schema_version": 99, "game": "genshin"})
    with pytest.raises(DataError, match=r"genshin[.]json"):
        loader.load_game("genshin")
    loader._read.cache_clear()
    loader.load_game.cache_clear()


def test_missing_field_explains_which(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(loader, "data_dir", lambda: tmp_path)
    loader._read.cache_clear()
    loader.load_game.cache_clear()
    payload = json.loads(Path("app/data/games/genshin.json").read_text(encoding="utf-8"))
    del payload["drop"]["slot_p"]
    _write(tmp_path, "games/genshin.json", payload)
    with pytest.raises(DataError, match="slot_p"):
        loader.load_game("genshin")
    loader._read.cache_clear()
    loader.load_game.cache_clear()
