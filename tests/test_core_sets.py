"""配装构成：默认口径、合法组合与 p_set。"""

from __future__ import annotations

import pytest
from app.core.sets import (
    default_composition,
    legal_compositions,
    resolve_composition,
    set_probability,
    validate_composition,
)
from app.data.loader import load_game


def test_default_composition_follows_each_game() -> None:
    assert default_composition(load_game("genshin")) == (4, 1)
    assert default_composition(load_game("hsr")) == (4, 2)
    assert default_composition(load_game("zzz")) == (4, 2)


def test_each_game_has_two_legal_compositions() -> None:
    assert legal_compositions(load_game("genshin")) == ((4, 1), (2, 2, 1))
    assert set(legal_compositions(load_game("hsr"))) == {(4, 2), (2, 2, 2)}
    assert set(legal_compositions(load_game("zzz"))) == {(4, 2), (2, 2, 2)}


def test_resolve_accepts_list_and_legacy_dict() -> None:
    game = load_game("genshin")
    assert resolve_composition(game, [2, 2, 1]) == (2, 2, 1)
    legacy = {"flower": "A", "plume": "A", "sands": "B", "goblet": "free", "circlet": "B"}
    assert resolve_composition(game, legacy) == (2, 2, 1)


def test_resolve_falls_back_for_bad_values() -> None:
    game = load_game("genshin")
    assert resolve_composition(game, None) == (4, 1)
    assert resolve_composition(game, []) == (4, 1)
    assert resolve_composition(game, [3, 2]) == (4, 1)
    assert resolve_composition(game, "4+1") == (4, 1)


def test_validate_accepts_legal_and_empty() -> None:
    game = load_game("genshin")
    assert validate_composition(game, None) is None
    assert validate_composition(game, []) is None
    assert validate_composition(game, [4, 1]) is None
    assert validate_composition(game, [2, 2, 1]) is None


def test_validate_rejects_wrong_sum_and_wrong_split() -> None:
    game = load_game("genshin")
    assert validate_composition(game, [3, 2]) is not None
    assert validate_composition(game, [1, 2, 2]) is not None
    assert validate_composition(game, "4+1") is not None


def test_hsr_and_zzz_only_allow_their_splits() -> None:
    hsr = load_game("hsr")
    assert validate_composition(hsr, [4, 2]) is None
    assert validate_composition(hsr, [2, 2, 2]) is None
    assert validate_composition(hsr, [4, 1, 1]) is not None

    zzz = load_game("zzz")
    assert validate_composition(zzz, [4, 2]) is None
    assert validate_composition(zzz, [2, 2, 2]) is None
    assert validate_composition(zzz, [3, 3]) is not None


def test_set_probability_spreads_single_slot() -> None:
    assert set_probability([4, 1]) == pytest.approx(0.6)
    assert set_probability([2, 2, 1]) == pytest.approx(0.6)
    assert set_probability([4, 2]) == pytest.approx(0.5)
    assert set_probability([2, 2, 2]) == pytest.approx(0.5)
    assert set_probability([]) == pytest.approx(0.5)
