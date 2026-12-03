"""Create RFM Profiles from the D2C and B2B presets."""

import frappe

from rfm_erpnext.engine.presets import B2B_FREQUENCY_BANDS, B2B_MONETARY_BANDS, B2B_RECENCY_BANDS
from rfm_erpnext.engine.segments import default_matrix

PRESETS = {
	"D2C": {"lookback_days": 365, "scoring_method": "Quantile"},
	"B2B": {"lookback_days": 730, "scoring_method": "Threshold"},
}


def create_profile(profile_name: str, company: str, preset: str, save: bool = True):
	if preset not in PRESETS:
		raise ValueError(f"Unknown preset '{preset}'. Choose from {sorted(PRESETS)}.")
	profile = frappe.new_doc("RFM Profile")
	profile.update({"profile_name": profile_name, "company": company, **PRESETS[preset]})
	_add_segment_rules(profile)
	if preset == "B2B":
		_add_thresholds(profile)
	if save:
		profile.insert()
	return profile


def _add_segment_rules(profile):
	matrix = default_matrix()
	for rule in matrix.rules:
		profile.append(
			"segment_rules",
			{
				"segment": rule.segment,
				"priority": rule.priority,
				"health_rank": matrix.health[rule.segment],
				"r_min": rule.recency[0],
				"r_max": rule.recency[1],
				"f_min": rule.frequency[0],
				"f_max": rule.frequency[1],
				"m_min": rule.monetary[0],
				"m_max": rule.monetary[1],
			},
		)


def _add_thresholds(profile):
	bands = {"Recency": B2B_RECENCY_BANDS, "Frequency": B2B_FREQUENCY_BANDS, "Monetary": B2B_MONETARY_BANDS}
	for metric, metric_bands in bands.items():
		for band in metric_bands:
			profile.append(
				"thresholds",
				{"metric": metric, "score": band.score, "min_value": band.minimum, "max_value": band.maximum},
			)
