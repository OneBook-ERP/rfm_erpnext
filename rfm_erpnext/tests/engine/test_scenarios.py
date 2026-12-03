from collections import Counter, defaultdict
from datetime import date, timedelta

import pytest

from rfm_erpnext.engine.presets import b2b_engine, d2c_engine
from rfm_erpnext.tests.scenarios import PERSONAS, build_population

AS_OF = date(2026, 6, 30)
SEEDS = range(1, 6)

PRIMARY_SEGMENT = {
	"champion": "Champions",
	"loyal": "Loyal Customers",
	"potential_loyalist": "Potential Loyalists",
	"new": "New Customers",
	"at_risk": "At Risk",
	"cannot_lose": "Cannot Lose Them",
	"hibernating": "Hibernating",
}
# Customers near a boundary may land in the neighbouring segment.
NEIGHBOURS = {
	"loyal": {"Champions"},
	"at_risk": {"Cannot Lose Them", "Loyal Customers"},
	"cannot_lose": {"At Risk"},
}


def segments_by_persona(engine, population):
	table = defaultdict(Counter)
	for result in engine.run(population.transactions):
		table[population.persona_of[result.customer]][result.segment] += 1
	return table


def assert_personas_land_where_expected(table, minimum_share):
	for persona, expected in PRIMARY_SEGMENT.items():
		counts = table[persona]
		total = sum(counts.values())
		assert counts[expected] / total >= minimum_share, (persona, dict(counts))
		allowed = {expected, *NEIGHBOURS.get(persona, set())}
		assert set(counts) <= allowed, (persona, dict(counts))


def test_every_persona_is_defined_with_an_expected_segment():
	assert set(PERSONAS) == set(PRIMARY_SEGMENT)


@pytest.mark.parametrize("seed", SEEDS)
def test_d2c_preset_separates_personas(seed):
	population = build_population(AS_OF, seed=seed)
	assert_personas_land_where_expected(segments_by_persona(d2c_engine(AS_OF), population), 0.6)


@pytest.mark.parametrize("seed", SEEDS)
def test_b2b_preset_separates_personas(seed):
	population = build_population(AS_OF, seed=seed, scale=100, time_scale=2)
	assert_personas_land_where_expected(segments_by_persona(b2b_engine(AS_OF), population), 0.7)


def test_b2b_can_reach_cannot_lose_them_only_with_a_long_enough_window():
	population = build_population(AS_OF, scale=100, time_scale=2)
	long_window = segments_by_persona(b2b_engine(AS_OF, lookback_days=730), population)
	assert long_window["cannot_lose"]["Cannot Lose Them"] == 40
	short_window = segments_by_persona(b2b_engine(AS_OF, lookback_days=365), population)
	assert short_window["cannot_lose"]["Cannot Lose Them"] == 0


def test_quantile_segments_do_not_depend_on_currency_scale():
	small = d2c_engine(AS_OF).run(build_population(AS_OF, scale=1).transactions)
	large = d2c_engine(AS_OF).run(build_population(AS_OF, scale=1000).transactions)
	assert [r.segment for r in small] == [r.segment for r in large]


def test_same_seed_gives_the_same_population():
	assert build_population(AS_OF, seed=3) == build_population(AS_OF, seed=3)
	assert build_population(AS_OF, seed=3) != build_population(AS_OF, seed=4)


def test_moving_the_as_of_date_past_the_window_empties_the_result():
	population = build_population(AS_OF)
	assert d2c_engine(AS_OF + timedelta(days=500)).run(population.transactions) == []


def test_moving_the_as_of_date_forward_slips_customers():
	population = build_population(AS_OF)
	first = {r.customer: r for r in d2c_engine(AS_OF).run(population.transactions)}
	later = d2c_engine(AS_OF + timedelta(days=120)).run(
		population.transactions, previous={c: r.segment for c, r in first.items()}
	)
	assert {r.movement for r in later} >= {"slipped"}


@pytest.mark.parametrize("per_persona", [1, 2, 5])
def test_tiny_populations_still_classify_everyone(per_persona):
	population = build_population(AS_OF, per_persona=per_persona)
	results = d2c_engine(AS_OF).run(population.transactions)
	assert len(results) == per_persona * len(PERSONAS)
	assert all(result.segment for result in results)


def test_every_default_segment_appears_in_a_mixed_population():
	population = build_population(AS_OF)
	segments = {r.segment for r in d2c_engine(AS_OF).run(population.transactions)}
	assert segments == set(PRIMARY_SEGMENT.values())


def test_customers_who_leave_the_window_are_reported_as_lost_so_nobody_disappears():
	population = build_population(AS_OF)
	first = d2c_engine(AS_OF).run(population.transactions)
	later = d2c_engine(AS_OF + timedelta(days=120)).run(
		population.transactions, previous={r.customer: r.segment for r in first}
	)
	lost = [r for r in later if r.segment == "Lost"]
	assert lost
	assert all(r.is_lapsed and r.movement == "slipped" for r in lost)
	assert len(later) == len(first)
