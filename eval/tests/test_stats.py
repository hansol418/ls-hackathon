"""신뢰구간과 kappa 시험."""

import pytest

from eval.stats import bootstrap_ci, cohen_kappa, make_metric, wilson_ci


def test_wilson_known_value_24_of_30():
    low, high = wilson_ci(24, 30)
    assert low == pytest.approx(0.627, abs=0.001)
    assert high == pytest.approx(0.905, abs=0.001)


def test_wilson_edges_stay_inside_unit_interval():
    assert wilson_ci(0, 0) is None
    low, high = wilson_ci(0, 10)
    assert low == 0.0 and 0 < high < 0.35
    low, high = wilson_ci(10, 10)
    assert high == 1.0 and 0.65 < low < 1


def test_wilson_rejects_impossible_counts():
    with pytest.raises(ValueError):
        wilson_ci(5, 3)


def test_bootstrap_needs_two_cases_and_is_seeded():
    assert bootstrap_ci({"C1": [(1, 1), (0, 1)]}) is None
    groups = {"C1": [(1, 1)] * 8 + [(0, 1)] * 2, "C2": [(1, 1)] * 5 + [(0, 1)] * 5, "C3": [(1, 1)] * 3}
    first = bootstrap_ci(groups, n_resamples=500, seed=7)
    again = bootstrap_ci(groups, n_resamples=500, seed=7)
    assert first == again
    low, high = first
    assert 0.5 <= low <= 0.75 <= high <= 1.0


def test_bootstrap_identical_cases_gives_point_interval():
    groups = {"C1": [(1, 1), (0, 1)], "C2": [(1, 1), (0, 1)]}
    assert bootstrap_ci(groups, n_resamples=200) == pytest.approx((0.5, 0.5))


def test_kappa_perfect_and_chance():
    labels = ("a", "b")
    perfect = {"a": {"a": 5, "b": 0}, "b": {"a": 0, "b": 5}}
    assert cohen_kappa(perfect, labels) == pytest.approx(1.0)
    chance = {"a": {"a": 25, "b": 25}, "b": {"a": 25, "b": 25}}
    assert cohen_kappa(chance, labels) == pytest.approx(0.0)


def test_make_metric_mean_kind_has_no_wilson():
    metric = make_metric("x", "엑스", {"C1": [(0.5, 1), (1.0, 1)]}, kind="mean")
    assert metric["value"] == pytest.approx(0.75)
    assert metric["wilson_ci"] is None
