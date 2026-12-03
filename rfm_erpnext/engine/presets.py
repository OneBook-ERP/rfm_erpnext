"""Starting configurations for the two supported business models."""

from datetime import date

from rfm_erpnext.engine.models import RfmConfig
from rfm_erpnext.engine.pipeline import RfmEngine
from rfm_erpnext.engine.scoring import Band, QuantileScoring, ThresholdScoring
from rfm_erpnext.engine.segments import default_matrix

B2B_RECENCY_BANDS = [Band(5, 0, 31), Band(4, 31, 91), Band(3, 91, 181), Band(2, 181, 366), Band(1, 366)]
B2B_FREQUENCY_BANDS = [Band(1, 0, 2), Band(2, 2, 4), Band(3, 4, 7), Band(4, 7, 12), Band(5, 12)]
B2B_MONETARY_BANDS = [
	Band(1, 0, 50_000),
	Band(2, 50_000, 200_000),
	Band(3, 200_000, 500_000),
	Band(4, 500_000, 1_000_000),
	Band(5, 1_000_000),
]


def d2c_engine(as_of: date, lookback_days: int = 365) -> RfmEngine:
	"""High-volume repeat buying: rank customers against each other."""
	return RfmEngine(RfmConfig(as_of=as_of, lookback_days=lookback_days), QuantileScoring(), default_matrix())


def b2b_engine(as_of: date, lookback_days: int = 730, monetary_bands: list[Band] | None = None) -> RfmEngine:
	"""Account-driven buying: fixed thresholds over a long window, so lapsed accounts can reach R=1.

	Monetary bands are in company currency; tune them.
	"""
	scoring = ThresholdScoring(
		recency=B2B_RECENCY_BANDS,
		frequency=B2B_FREQUENCY_BANDS,
		monetary=monetary_bands or B2B_MONETARY_BANDS,
	)
	config = RfmConfig(as_of=as_of, lookback_days=lookback_days, returns_mode="reduce_monetary")
	return RfmEngine(config, scoring, default_matrix())
