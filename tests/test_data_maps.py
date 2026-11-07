import pytest
from app.data.loader import DataError, load_game, load_maps


def test_maps_cover_every_slot_once() -> None:
    for game_id in ("genshin", "hsr", "zzz"):
        game = load_game(game_id)
        maps = load_maps(game_id)
        covered = set(maps.slots.values()) | set(maps.slots_by_id_suffix.values())
        assert covered == set(game.slots_by_id)


def test_genshin_maps_spot_checks() -> None:
    maps = load_maps("genshin")
    assert maps.slots["EQUIP_RING"] == "goblet"
    assert maps.main_stats["FIGHT_PROP_FIRE_ADD_HURT"] == "dmg_pyro"
    assert maps.main_stats["FIGHT_PROP_ELEMENT_MASTERY"] == "em"
    assert maps.substats["FIGHT_PROP_CRITICAL_HURT"] == "crit_dmg"


def test_hsr_maps_spot_checks() -> None:
    maps = load_maps("hsr")
    assert maps.slots["3"] == "body"
    assert maps.slots["6"] == "rope"
    assert maps.main_stats["CriticalDamageBase"] == "crit_dmg"
    assert maps.main_stats["FireAddedRatio"] == "dmg_fire"
    assert maps.substats["SpeedDelta"] == "spd"


def test_zzz_maps_spot_checks() -> None:
    maps = load_maps("zzz")
    assert maps.slots_by_id_suffix["4"] == "slot4"
    assert maps.main_stats["20103"] == "crit_rate"
    assert maps.main_stats["30502"] == "energy_regen"
    assert maps.substats["31203"] == "anomaly"


def test_unknown_game_has_no_maps() -> None:
    with pytest.raises(DataError, match="未知游戏"):
        load_maps("wuthering")
