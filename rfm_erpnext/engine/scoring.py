"""Turn metrics into R, F and M scores, relative (quantile) or by explicit thresholds."""

import itertools
from dataclasses import dataclass
from math import floor

from rfm_erpnext.engine.models import Metrics, Scores

METRIC_FIELDS = {"recency": "recency_days", "frequency": "frequency", "monetary": "monetary"}


class QuantileScoring:
	"""Rank customers against each other. Ties share a score; recency is inverted."""

	def __init__(self, levels: int = 5):
		if levels < 2:
			raise ValueError("levels must be at least 2")
		self.levels = levels

	def score(self, metrics: dict[str, Metrics]) -> dict[str, Scores]:
		columns = {
			name: self._score_column([getattr(m, field) for m in metrics.values()], invert=name == "recency")
			for name, field in METRIC_FIELDS.items()
		}
		return {
			customer: Scores(columns["recency"][i], columns["frequency"][i], columns["monetary"][i])
			for i, customer in enumerate(metrics)
		}

	def _score_column(self, values: list[float], *, invert: bool) -> list[int]:
		values = [-value for value in values] if invert else values
		return [self._level(self._percentile(value, values)) for value in values]

	def _level(self, percentile: float) -> int:
		return min(self.levels, floor(percentile * self.levels) + 1)

	@staticmethod
	def _percentile(value: float, values: list[float]) -> float:
		below = sum(other < value for other in values)
		equal = sum(other == value for other in values)
		return (below + equal / 2) / len(values)


@dataclass(frozen=True)
class Band:
	"""Scores values in [minimum, maximum). A maximum of None is open-ended."""

	score: int
	minimum: float
	maximum: float | None = None

	def __post_init__(self):
		if self.maximum is not None and self.maximum <= self.minimum:
			raise ValueError(f"band {self.minimum}-{self.maximum} must have a positive width")

	def contains(self, value: float) -> bool:
		return value >= self.minimum and (self.maximum is None or value < self.maximum)


class ThresholdScoring:
	"""Score each metric from explicit bands, for lumpy or small customer bases."""

	def __init__(self, recency: list[Band], frequency: list[Band], monetary: list[Band]):
		self.bands = {
			name: self._validated(name, sorted(bands, key=lambda band: band.minimum))
			for name, bands in {"recency": recency, "frequency": frequency, "monetary": monetary}.items()
		}

	def score(self, metrics: dict[str, Metrics]) -> dict[str, Scores]:
		return {
			customer: Scores(
				**{name: self._band_score(name, getattr(m, field)) for name, field in METRIC_FIELDS.items()}
			)
			for customer, m in metrics.items()
		}

	def _band_score(self, name: str, value: float) -> int:
		for band in self.bands[name]:
			if band.contains(value):
				return band.score
		raise ValueError(f"No {name} band covers the value {value}")

	@staticmethod
	def _validated(name: str, bands: list[Band]) -> list[Band]:
		if not bands:
			raise ValueError(f"{name} needs at least one band")
		for lower, upper in itertools.pairwise(bands):
			if lower.maximum is None or lower.maximum > upper.minimum:
				raise ValueError(f"{name} bands overlap at {upper.minimum}")
			if name == "recency" and upper.score > lower.score:
				raise ValueError("recency bands must give higher scores to fewer days")
		return bands
