"""Map R, F, M scores to named segments with deterministic priority."""

from dataclasses import dataclass

from rfm_erpnext.engine.models import Scores

ScoreRange = tuple[int, int]


@dataclass(frozen=True)
class SegmentRule:
	"""Matches when each score falls inside its inclusive range. Lowest priority number wins."""

	segment: str
	priority: int
	recency: ScoreRange
	frequency: ScoreRange
	monetary: ScoreRange

	def __post_init__(self):
		for low, high in (self.recency, self.frequency, self.monetary):
			if low < 1 or high < low:
				raise ValueError(f"{self.segment}: invalid score range {low}-{high}")

	def matches(self, scores: Scores) -> bool:
		return (
			self.recency[0] <= scores.recency <= self.recency[1]
			and self.frequency[0] <= scores.frequency <= self.frequency[1]
			and self.monetary[0] <= scores.monetary <= self.monetary[1]
		)


class SegmentMatrix:
	"""Ordered rules plus a health rank per segment, used to label movement."""

	def __init__(
		self,
		rules: list[SegmentRule],
		health: dict[str, int],
		fallback: str | None = None,
		cold_start_segment: str = "New Customers",
		lost_segment: str | None = None,
	):
		priorities = [rule.priority for rule in rules]
		if len(set(priorities)) != len(priorities):
			raise ValueError("Segment rules cannot share a priority")
		missing = {rule.segment for rule in rules} | ({fallback} if fallback else set())
		if missing - health.keys():
			raise ValueError(f"Segments without a health rank: {sorted(missing - health.keys())}")
		self.rules = sorted(rules, key=lambda rule: rule.priority)
		self.lost_segment = lost_segment
		self.health = (
			{**health, lost_segment: min(health.values(), default=1) - 1} if lost_segment else health
		)
		self.fallback = fallback
		self.cold_start_segment = cold_start_segment

	def classify(self, scores: Scores) -> str:
		for rule in self.rules:
			if rule.matches(scores):
				return rule.segment
		if self.fallback:
			return self.fallback
		raise ValueError(f"No segment rule matches scores {scores.code}")

	def health_rank(self, segment: str) -> int:
		if segment not in self.health:
			raise ValueError(f"Unknown segment '{segment}'")
		return self.health[segment]


def default_matrix() -> SegmentMatrix:
	full = (1, 5)
	rules = [
		SegmentRule("Champions", 1, (4, 5), (4, 5), (4, 5)),
		SegmentRule("Cannot Lose Them", 2, (1, 1), (4, 5), (4, 5)),
		SegmentRule("At Risk", 3, (1, 2), (3, 5), (3, 5)),
		SegmentRule("Loyal Customers", 4, (3, 5), (3, 5), full),
		SegmentRule("New Customers", 5, (4, 5), (1, 1), full),
		SegmentRule("Potential Loyalists", 6, (3, 5), full, full),
		SegmentRule("Hibernating", 7, (1, 2), full, full),
	]
	health = {
		"Champions": 7,
		"Loyal Customers": 6,
		"Potential Loyalists": 5,
		"New Customers": 4,
		"At Risk": 3,
		"Cannot Lose Them": 2,
		"Hibernating": 1,
	}
	return SegmentMatrix(rules, health, lost_segment="Lost")
