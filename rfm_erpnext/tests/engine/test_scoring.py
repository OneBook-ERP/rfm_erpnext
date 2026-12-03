from collections import Counter

import pytest

from rfm_erpnext.engine.models import Metrics
from rfm_erpnext.engine.scoring import Band, QuantileScoring, ThresholdScoring


def metric(customer, recency_days=10, frequency=1, monetary=100):
	return Metrics(customer, recency_days, frequency, monetary, 0)


def spread(count, field):
	"""`count` customers with strictly increasing values in one field."""
	return {f"C{i}": metric(f"C{i}", **{field: i + 1}) for i in range(count)}


def test_quantile_spreads_distinct_values_evenly():
	scores = QuantileScoring().score(spread(100, "frequency"))
	assert Counter(s.frequency for s in scores.values()) == {1: 20, 2: 20, 3: 20, 4: 20, 5: 20}


def test_quantile_best_and_worst_values_get_extreme_scores():
	scores = QuantileScoring().score(spread(50, "monetary"))
	assert (scores["C0"].monetary, scores["C49"].monetary) == (1, 5)


def test_quantile_recency_is_inverted_so_recent_buyers_score_high():
	scores = QuantileScoring().score(spread(50, "recency_days"))
	assert (scores["C0"].recency, scores["C49"].recency) == (5, 1)


def test_quantile_scores_never_decrease_as_value_improves():
	scores = QuantileScoring().score(spread(37, "frequency"))
	ordered = [scores[f"C{i}"].frequency for i in range(37)]
	assert ordered == sorted(ordered)


def test_quantile_equal_values_share_a_score():
	customers = {f"C{i}": metric(f"C{i}", frequency=3) for i in range(10)}
	customers["TOP"] = metric("TOP", frequency=9)
	scores = QuantileScoring().score(customers)
	assert len({scores[f"C{i}"].frequency for i in range(10)}) == 1
	assert scores["TOP"].frequency > scores["C0"].frequency


def test_quantile_all_identical_customers_get_the_middle_score():
	scores = QuantileScoring().score({f"C{i}": metric(f"C{i}") for i in range(8)})
	assert {(s.recency, s.frequency, s.monetary) for s in scores.values()} == {(3, 3, 3)}


def test_quantile_single_customer_gets_the_middle_score():
	assert QuantileScoring().score({"A": metric("A")})["A"].frequency == 3


def test_quantile_levels_are_configurable():
	scores = QuantileScoring(levels=3).score(spread(30, "frequency"))
	assert {s.frequency for s in scores.values()} == {1, 2, 3}


def test_quantile_empty_input_gives_empty_result():
	assert QuantileScoring().score({}) == {}


def test_quantile_needs_at_least_two_levels():
	with pytest.raises(ValueError):
		QuantileScoring(levels=1)


def bands():
	return {
		"recency": [Band(5, 0, 31), Band(4, 31, 91), Band(3, 91, 181), Band(2, 181, 366), Band(1, 366, None)],
		"frequency": [Band(1, 0, 2), Band(2, 2, 4), Band(3, 4, 7), Band(4, 7, 12), Band(5, 12, None)],
		"monetary": [Band(1, 0, 1000), Band(3, 1000, 10000), Band(5, 10000, None)],
	}


def threshold_score(**values):
	scoring = ThresholdScoring(**bands())
	return scoring.score({"A": metric("A", **values)})["A"]


def test_threshold_picks_the_band_containing_the_value():
	score = threshold_score(recency_days=45, frequency=5, monetary=2500)
	assert (score.recency, score.frequency, score.monetary) == (4, 3, 3)


def test_threshold_minimum_is_inclusive_and_maximum_exclusive():
	assert threshold_score(frequency=2).frequency == 2
	assert threshold_score(frequency=1).frequency == 1
	assert threshold_score(recency_days=31).recency == 4
	assert threshold_score(recency_days=30).recency == 5


def test_threshold_open_ended_top_band_has_no_upper_limit():
	assert threshold_score(frequency=10_000).frequency == 5


def test_threshold_value_outside_every_band_fails_loudly():
	with pytest.raises(ValueError, match="frequency"):
		ThresholdScoring(
			recency=bands()["recency"],
			frequency=[Band(1, 5, 10)],
			monetary=bands()["monetary"],
		).score({"A": metric("A", frequency=1)})


def test_threshold_overlapping_bands_are_rejected():
	broken = bands()
	broken["monetary"] = [Band(1, 0, 1000), Band(2, 500, None)]
	with pytest.raises(ValueError, match="overlap"):
		ThresholdScoring(**broken)


def test_threshold_recency_bands_must_reward_fewer_days():
	broken = bands()
	broken["recency"] = [Band(1, 0, 31), Band(5, 31, None)]
	with pytest.raises(ValueError, match="recency"):
		ThresholdScoring(**broken)


def test_threshold_requires_bands_for_every_metric():
	with pytest.raises(ValueError):
		ThresholdScoring(recency=bands()["recency"], frequency=[], monetary=bands()["monetary"])


def test_threshold_band_must_have_a_positive_width():
	with pytest.raises(ValueError):
		Band(1, 10, 10)
