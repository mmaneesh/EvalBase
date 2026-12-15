import pytest
from stats import (
    wilson_interval, wilson_lower_bound, z_for_confidence, sample_size_for_margin,
)


def test_wilson_9_of_10():
    lo, hi = wilson_interval(9, 10)
    assert lo == pytest.approx(0.5958, abs=2e-3)
    assert hi == pytest.approx(0.9821, abs=2e-3)


def test_wilson_perfect_score_is_not_certain():
    assert wilson_lower_bound(10, 10) == pytest.approx(0.722, abs=2e-3)


def test_wilson_empty_sample_is_uninformative():
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_wilson_rejects_impossible_counts():
    with pytest.raises(ValueError):
        wilson_interval(11, 10)


def test_z_for_confidence():
    assert z_for_confidence(0.95) == pytest.approx(1.96, abs=1e-3)


def test_sample_size_for_margin():
    assert sample_size_for_margin(0.5, 0.1) == 97
    with pytest.raises(ValueError):
        sample_size_for_margin(0.5, 0)
