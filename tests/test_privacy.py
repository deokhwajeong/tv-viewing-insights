import json

import pytest

from tv_viewing_insights.privacy import pseudonymize, suppress


def test_pseudonym_is_stable_per_key():
    assert pseudonymize("dev-1", b"k1") == pseudonymize("dev-1", b"k1")


def test_pseudonym_changes_with_key():
    assert pseudonymize("dev-1", b"k1") != pseudonymize("dev-1", b"k2")


def test_pseudonym_hides_the_id():
    assert "dev-1" not in pseudonymize("dev-1", b"k1")


def test_empty_key_is_refused():
    with pytest.raises(ValueError):
        pseudonymize("dev-1", b"")


def test_small_cell_is_suppressed():
    assert suppress(7.5, devices=4, k=10) is None
    assert suppress(7.5, devices=10, k=10) == 7.5


def test_k_must_be_positive():
    with pytest.raises(ValueError):
        suppress(1, devices=1, k=0)


def test_export_contains_no_device_ids(result):
    text = json.dumps(result)
    assert "dev-" not in text
    assert "ids" not in result["heavy"]


def test_scatter_points_carry_no_identifier(result):
    assert all(set(p) == {"sessions", "minutes", "class"} for p in result["scatter"])
