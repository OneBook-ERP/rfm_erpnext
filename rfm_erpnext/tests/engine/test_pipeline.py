import random
from datetime import date, timedelta

import pytest

from rfm_erpnext.engine.models import RfmConfig, Transaction
from rfm_erpnext.engine.pipeline import RfmEngine
from rfm_erpnext.engine.scoring import Band, QuantileScoring, ThresholdScoring
from rfm_erpnext.engine.segments import default_matrix

AS_OF = date(2026, 6, 30)


def buy(customer, days, amount, is_return=False, document=None):
	document = document or f"{customer}-{days}-{amount}-{is_return}"
	return Transaction(customer, document, AS_OF - timedelta(days=days), amount, is_return)


def cohort():
	"""20 customers from loyal high spenders down to long-lapsed single buyers."""
	rows = []
	for i in range(20):
		for order in range(20 - i):
			rows.append(buy(f"C{i:02d}", 5 + i * 15 + order * 3, 1000 - i * 40, document=f"C{i:02d}-{order}"))
	return rows


def engine(**config):
	return RfmEngine(RfmConfig(as_of=AS_OF, **config), QuantileScoring(), default_matrix())


def by_customer(results):
	return {result.customer: result for result in results}


def test_best_customer_is_a_champion_and_worst_is_hibernating():
	results = by_customer(engine().run(cohort()))
	assert results["C00"].segment == "Champions"
	assert results["C19"].segment == "Hibernating"


def test_result_exposes_raw_metrics_scores_and_segment():
	result = by_customer(engine().run(cohort()))["C00"]
	assert result.metrics.frequency == 20
	assert result.scores.code == "555"
	assert result.previous_segment is None


def test_results_are_sorted_by_customer():
	customers = [result.customer for result in engine().run(cohort())]
	assert customers == sorted(customers)


def test_result_does_not_depend_on_input_order():
	rows = cohort()
	shuffled = rows[:]
	random.Random(7).shuffle(shuffled)
	assert engine().run(rows) == engine().run(shuffled)


def test_customers_with_no_sale_in_the_window_are_not_evaluated():
	rows = [*cohort(), buy("OLD", 800, 5000)]
	assert "OLD" not in by_customer(engine(lookback_days=365).run(rows))


def test_cold_start_customer_goes_to_the_cold_start_segment():
	rows = [*cohort(), buy("NEWBIE", 1, 99999)]
	cold = by_customer(engine(min_orders=2).run(rows))["NEWBIE"]
	assert (cold.segment, cold.is_cold_start) == ("New Customers", True)


def test_minimum_spend_also_triggers_cold_start():
	rows = [*cohort(), buy("SMALL", 1, 5), buy("SMALL", 2, 5, document="SMALL-2")]
	assert by_customer(engine(min_spend=50).run(rows))["SMALL"].is_cold_start


def test_mature_customers_are_not_cold_start():
	assert not by_customer(engine(min_orders=2).run(cohort()))["C00"].is_cold_start


def test_large_returns_lower_the_monetary_score():
	rows = cohort()
	baseline = by_customer(engine().run(rows))["C00"].scores.monetary
	refunded = [*rows, buy("C00", 4, 15000, is_return=True, document="CN-1")]
	assert by_customer(engine().run(refunded))["C00"].scores.monetary < baseline


def test_movement_labels_follow_the_previous_run():
	previous = {"C00": "Loyal Customers", "C01": "Champions", "C02": "Hibernating", "C10": "Champions"}
	results = by_customer(engine().run(cohort(), previous=previous))
	assert results["C00"].movement == "upgraded"
	assert results["C02"].movement == "upgraded"
	assert results["C10"].movement == "slipped"
	assert results["C19"].movement == "new_entry"
	assert results["C01"].movement == "unchanged"


def test_without_history_everyone_is_a_new_entry():
	assert {result.movement for result in engine().run(cohort())} == {"new_entry"}


def test_unknown_previous_segment_fails_loudly():
	with pytest.raises(ValueError, match="Retired Segment"):
		engine().run(cohort(), previous={"C00": "Retired Segment"})


def test_threshold_scoring_runs_end_to_end():
	scoring = ThresholdScoring(
		recency=[Band(5, 0, 31), Band(3, 31, 181), Band(1, 181, None)],
		frequency=[Band(1, 0, 2), Band(3, 2, 5), Band(5, 5, None)],
		monetary=[Band(1, 0, 500), Band(3, 500, 5000), Band(5, 5000, None)],
	)
	rows = [buy("BIG", d, 2000) for d in (2, 10, 20, 25, 28)] + [buy("GONE", 300, 100)]
	results = by_customer(RfmEngine(RfmConfig(as_of=AS_OF), scoring, default_matrix()).run(rows))
	assert results["BIG"].segment == "Champions"
	assert results["GONE"].segment == "Hibernating"


def test_empty_input_gives_no_results():
	assert engine().run([]) == []
