"""Persist engine results and read the previous run's segments."""

import frappe
from frappe.utils import now_datetime

SNAPSHOT_FIELDS = (
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"idx",
	"run",
	"profile",
	"entity_type",
	"entity",
	"segment",
	"previous_segment",
	"movement",
	"is_cold_start",
	"is_lapsed",
	"rfm_code",
	"r_score",
	"f_score",
	"m_score",
	"recency_days",
	"frequency",
	"monetary",
	"return_value",
	"customer_group",
	"territory",
	"computed_on",
)


def previous_segments(profile: str, as_of) -> dict[str, str]:
	"""Segments from the latest completed run of an earlier date."""
	last_run = frappe.db.get_value(
		"RFM Run",
		{"profile": profile, "status": "Completed", "as_of_date": ["<", as_of]},
		"name",
		order_by="as_of_date desc, creation desc",
	)
	if not last_run:
		return {}
	rows = frappe.get_all("RFM Snapshot", {"run": last_run}, ["entity", "segment"])
	return {row.entity: row.segment for row in rows}


def write_snapshots(run: str, profile: str, results) -> None:
	groups = {c.name: c for c in frappe.get_all("Customer", fields=["name", "customer_group", "territory"])}
	stamp = now_datetime()
	rows = []
	for result in results:
		customer = groups.get(result.customer)
		rows.append(
			[
				frappe.generate_hash(length=10),
				"Administrator",
				stamp,
				stamp,
				"Administrator",
				0,
				0,
				run,
				profile,
				"Customer",
				result.customer,
				result.segment,
				result.previous_segment,
				result.movement,
				int(result.is_cold_start),
				int(result.is_lapsed),
				*_score_columns(result.scores),
				result.metrics.recency_days or 0,
				result.metrics.frequency,
				result.metrics.monetary,
				result.metrics.return_value,
				customer.customer_group if customer else None,
				customer.territory if customer else None,
				stamp,
			]
		)
	if rows:
		frappe.db.bulk_insert("RFM Snapshot", SNAPSHOT_FIELDS, rows)


def _score_columns(scores) -> tuple:
	"""rfm_code, R, F, M. Lapsed customers are unscored: no code and 0, since integer columns are not nullable."""
	if scores is None:
		return (None, 0, 0, 0)
	return (scores.code, scores.recency, scores.frequency, scores.monetary)
