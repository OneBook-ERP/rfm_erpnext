"""Build an engine from an RFM Profile document."""

from datetime import date

from rfm_erpnext.engine.models import RfmConfig
from rfm_erpnext.engine.pipeline import RfmEngine
from rfm_erpnext.engine.scoring import Band, QuantileScoring, ThresholdScoring
from rfm_erpnext.engine.segments import SegmentMatrix, SegmentRule


def engine_from_profile(profile, as_of: date) -> RfmEngine:
	config = RfmConfig(
		as_of=as_of,
		lookback_days=profile.lookback_days,
		frequency_mode=profile.frequency_mode,
		returns_mode=profile.returns_mode,
		min_orders=profile.min_orders,
		min_spend=profile.min_spend or 0,
	)
	return RfmEngine(config, _scoring(profile), _matrix(profile))


def _scoring(profile):
	if profile.scoring_method == "Quantile":
		return QuantileScoring(profile.score_levels)
	bands = {metric: [] for metric in ("recency", "frequency", "monetary")}
	for row in profile.thresholds:
		bands[row.metric.lower()].append(Band(row.score, row.min_value, row.max_value or None))
	return ThresholdScoring(**bands)


def _matrix(profile) -> SegmentMatrix:
	rules, health = [], {}
	for row in profile.segment_rules:
		if health.setdefault(row.segment, row.health_rank) != row.health_rank:
			raise ValueError(f"Segment '{row.segment}' has conflicting health ranks")
		rules.append(
			SegmentRule(
				row.segment,
				row.priority,
				(row.r_min, row.r_max),
				(row.f_min, row.f_max),
				(row.m_min, row.m_max),
			)
		)
	return SegmentMatrix(
		rules,
		health,
		fallback=profile.fallback_segment or None,
		cold_start_segment=profile.cold_start_segment,
		lost_segment=profile.lost_segment or None,
	)
