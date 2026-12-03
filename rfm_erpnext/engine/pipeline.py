"""Run metrics, scoring and segmentation as one evaluation."""

from dataclasses import dataclass

from rfm_erpnext.engine.metrics import compute_metrics
from rfm_erpnext.engine.models import Metrics, RfmConfig, Scores, Transaction
from rfm_erpnext.engine.segments import SegmentMatrix


@dataclass(frozen=True)
class RfmResult:
	customer: str
	metrics: Metrics
	scores: Scores | None
	segment: str
	previous_segment: str | None
	movement: str
	is_cold_start: bool
	is_lapsed: bool = False


class RfmEngine:
	def __init__(self, config: RfmConfig, scoring, matrix: SegmentMatrix):
		self.config = config
		self.scoring = scoring
		self.matrix = matrix

	def run(self, transactions: list[Transaction], previous: dict[str, str] | None = None) -> list[RfmResult]:
		"""Evaluate every customer with a sale in the window, plus lapsed ones, sorted by customer."""
		previous = previous or {}
		metrics = dict(sorted(compute_metrics(transactions, self.config).items()))
		scores = self.scoring.score(metrics)
		results = [
			self._result(m, scores[customer], previous.get(customer)) for customer, m in metrics.items()
		]
		results += self._lapsed(previous, metrics)
		return sorted(results, key=lambda result: result.customer)

	def _lapsed(self, previous: dict[str, str], active: dict) -> list[RfmResult]:
		"""Customers seen last run with no sale in the window, reported once as lost."""
		lost = self.matrix.lost_segment
		if not lost:
			return []
		return [
			RfmResult(customer, Metrics(customer, None, 0, 0, 0), None, lost, segment, "slipped", False, True)
			for customer, segment in previous.items()
			if customer not in active and segment != lost
		]

	def _result(self, metrics: Metrics, scores: Scores, previous_segment: str | None) -> RfmResult:
		is_cold_start = metrics.frequency < self.config.min_orders or metrics.monetary < self.config.min_spend
		segment = self.matrix.cold_start_segment if is_cold_start else self.matrix.classify(scores)
		movement = self._movement(segment, previous_segment)
		return RfmResult(
			metrics.customer, metrics, scores, segment, previous_segment, movement, is_cold_start
		)

	def _movement(self, segment: str, previous_segment: str | None) -> str:
		if previous_segment is None:
			return "new_entry"
		change = self.matrix.health_rank(segment) - self.matrix.health_rank(previous_segment)
		return "unchanged" if change == 0 else "upgraded" if change > 0 else "slipped"
