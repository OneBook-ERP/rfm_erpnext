from datetime import date, timedelta

from rfm_erpnext.engine.models import RfmConfig, Transaction
from rfm_erpnext.engine.pipeline import RfmEngine
from rfm_erpnext.engine.scoring import QuantileScoring
from rfm_erpnext.engine.segments import SegmentMatrix, SegmentRule, default_matrix

AS_OF = date(2026, 6, 30)


def buy(customer, days, amount=100):
	return Transaction(customer, f"{customer}-{days}", AS_OF - timedelta(days=days), amount)


def engine(matrix=None):
	return RfmEngine(RfmConfig(as_of=AS_OF), QuantileScoring(), matrix or default_matrix())


def cohort():
	return [buy(f"C{i}", 5 + i * 10, 100 + i * 10) for i in range(10)]


def by_customer(results):
	return {result.customer: result for result in results}


def test_default_matrix_names_a_lost_segment_with_the_lowest_health():
	matrix = default_matrix()
	assert matrix.lost_segment == "Lost"
	assert matrix.health_rank("Lost") < min(rank for name, rank in matrix.health.items() if name != "Lost")


def test_customer_without_a_sale_in_the_window_is_reported_as_lost():
	results = by_customer(engine().run(cohort(), previous={"GONE": "Loyal Customers"}))
	gone = results["GONE"]
	assert (gone.segment, gone.is_lapsed, gone.movement) == ("Lost", True, "slipped")
	assert gone.previous_segment == "Loyal Customers"


def test_lapsed_customer_has_no_scores_and_no_activity():
	gone = by_customer(engine().run(cohort(), previous={"GONE": "Champions"}))["GONE"]
	assert gone.scores is None
	assert (gone.metrics.recency_days, gone.metrics.frequency, gone.metrics.monetary) == (None, 0, 0)


def test_customer_already_lost_is_not_carried_forward_again():
	results = by_customer(engine().run(cohort(), previous={"GONE": "Lost"}))
	assert "GONE" not in results


def test_active_customers_are_not_marked_lapsed():
	results = engine().run(cohort(), previous={"C0": "Champions"})
	assert not any(result.is_lapsed for result in results)


def test_lapsed_customers_do_not_change_anyone_elses_scores():
	without = engine().run(cohort())
	with_lapsed = [r for r in engine().run(cohort(), previous={"GONE": "Loyal Customers"}) if not r.is_lapsed]
	assert [(r.customer, r.scores) for r in without] == [(r.customer, r.scores) for r in with_lapsed]


def test_results_stay_sorted_with_lapsed_customers_mixed_in():
	customers = [
		r.customer for r in engine().run(cohort(), previous={"A-GONE": "At Risk", "Z-GONE": "At Risk"})
	]
	assert customers == sorted(customers)


def test_a_matrix_without_a_lost_segment_does_not_carry_anyone_forward():
	rules = [SegmentRule("Everyone", 1, (1, 5), (1, 5), (1, 5))]
	matrix = SegmentMatrix(rules, health={"Everyone": 1}, cold_start_segment="Everyone")
	results = engine(matrix).run(cohort(), previous={"GONE": "Everyone"})
	assert "GONE" not in by_customer(results)


def test_returning_after_being_lost_is_a_new_entry():
	results = by_customer(engine().run(cohort()))
	assert results["C0"].movement == "new_entry"
