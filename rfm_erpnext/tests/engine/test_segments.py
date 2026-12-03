from itertools import product

import pytest

from rfm_erpnext.engine.models import Scores
from rfm_erpnext.engine.segments import SegmentMatrix, SegmentRule, default_matrix

DEFAULT_SEGMENTS = {
	"Champions",
	"Loyal Customers",
	"Potential Loyalists",
	"New Customers",
	"At Risk",
	"Cannot Lose Them",
	"Hibernating",
}


def classify(code: str, matrix=None) -> str:
	return (matrix or default_matrix()).classify(Scores(*map(int, code)))


def test_default_matrix_classifies_every_score_combination():
	segments = {classify(f"{r}{f}{m}") for r, f, m in product(range(1, 6), repeat=3)}
	assert segments == DEFAULT_SEGMENTS


@pytest.mark.parametrize(
	("code", "segment"),
	[
		("555", "Champions"),
		("445", "Champions"),
		("155", "Cannot Lose Them"),
		("144", "Cannot Lose Them"),
		("255", "At Risk"),
		("233", "At Risk"),
		("345", "Loyal Customers"),
		("533", "Loyal Customers"),
		("511", "New Customers"),
		("411", "New Customers"),
		("321", "Potential Loyalists"),
		("523", "Potential Loyalists"),
		("111", "Hibernating"),
		("215", "Hibernating"),
		("122", "Hibernating"),
	],
)
def test_default_matrix_known_profiles(code, segment):
	assert classify(code) == segment


def test_lowest_priority_number_wins_when_rules_overlap():
	rules = [
		SegmentRule("Broad", 2, (1, 5), (1, 5), (1, 5)),
		SegmentRule("Narrow", 1, (5, 5), (5, 5), (5, 5)),
	]
	matrix = SegmentMatrix(rules, health={"Broad": 1, "Narrow": 2})
	assert classify("555", matrix) == "Narrow"
	assert classify("111", matrix) == "Broad"


def test_rule_order_in_the_list_does_not_change_the_outcome():
	rules = [SegmentRule("A", 1, (1, 5), (1, 5), (1, 5)), SegmentRule("B", 2, (1, 5), (1, 5), (1, 5))]
	forward = SegmentMatrix(rules, health={"A": 1, "B": 2})
	backward = SegmentMatrix(rules[::-1], health={"A": 1, "B": 2})
	assert classify("333", forward) == classify("333", backward) == "A"


def test_unmatched_scores_use_the_fallback_when_configured():
	rules = [SegmentRule("Only", 1, (5, 5), (5, 5), (5, 5))]
	matrix = SegmentMatrix(rules, health={"Only": 2, "Other": 1}, fallback="Other")
	assert classify("123", matrix) == "Other"


def test_unmatched_scores_without_a_fallback_fail_loudly():
	matrix = SegmentMatrix([SegmentRule("Only", 1, (5, 5), (5, 5), (5, 5))], health={"Only": 1})
	with pytest.raises(ValueError, match="123"):
		classify("123", matrix)


def test_two_rules_cannot_share_a_priority():
	rules = [SegmentRule("A", 1, (1, 5), (1, 5), (1, 5)), SegmentRule("B", 1, (1, 5), (1, 5), (1, 5))]
	with pytest.raises(ValueError, match="priority"):
		SegmentMatrix(rules, health={"A": 1, "B": 2})


def test_one_segment_can_have_several_rules():
	rules = [
		SegmentRule("Mixed", 1, (5, 5), (1, 5), (1, 5)),
		SegmentRule("Mixed", 2, (1, 1), (1, 5), (1, 5)),
		SegmentRule("Middle", 3, (1, 5), (1, 5), (1, 5)),
	]
	matrix = SegmentMatrix(rules, health={"Mixed": 2, "Middle": 1})
	assert [classify(code, matrix) for code in ("533", "133", "333")] == ["Mixed", "Mixed", "Middle"]


@pytest.mark.parametrize("bad_range", [(3, 2), (0, 5)])
def test_invalid_score_ranges_are_rejected(bad_range):
	with pytest.raises(ValueError):
		SegmentRule("Bad", 1, bad_range, (1, 5), (1, 5))


def test_every_segment_needs_a_health_rank():
	with pytest.raises(ValueError, match="health"):
		SegmentMatrix([SegmentRule("A", 1, (1, 5), (1, 5), (1, 5))], health={})
