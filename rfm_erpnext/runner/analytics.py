"""Read-side queries behind the RFM workspace. All reads are over one completed run."""

import frappe

SNAPSHOT = "RFM Snapshot"
COUNT = {"COUNT": "name", "as": "customers"}
SUM_MONETARY = {"SUM": "monetary", "as": "monetary"}
SLICES = ("segment", "movement", "customer_group", "territory")
ROW_FIELDS = [
	"entity",
	"segment",
	"previous_segment",
	"movement",
	"rfm_code",
	"recency_days",
	"frequency",
	"monetary",
	"return_value",
	"customer_group",
	"territory",
	"is_cold_start",
	"is_lapsed",
]


def latest_run(profile: str) -> dict:
	run = frappe.db.get_value(
		"RFM Run",
		{"profile": profile, "status": "Completed"},
		["name", "as_of_date"],
		order_by="as_of_date desc, creation desc",
		as_dict=True,
	)
	if not run:
		raise frappe.DoesNotExistError(f"No completed RFM run for {profile}")
	return run


def resolve_run(profile: str, run: str | None) -> str:
	return run or latest_run(profile)["name"]


def get_profiles() -> list[dict]:
	result = []
	for profile in frappe.get_all("RFM Profile", {"enabled": 1}, ["name", "company"], order_by="name"):
		try:
			run = latest_run(profile.name)
		except frappe.DoesNotExistError:
			run = {"name": None, "as_of_date": None}
		result.append(
			{
				"name": profile.name,
				"company": profile.company,
				"latest_run": run["name"],
				"as_of_date": str(run["as_of_date"]) if run["as_of_date"] else None,
			}
		)
	return result


def get_overview(profile: str, run: str | None = None) -> dict:
	run = resolve_run(profile, run)
	rows = frappe.get_all(
		SNAPSHOT,
		{"run": run},
		["segment", COUNT, SUM_MONETARY],
		group_by="segment",
		order_by="monetary desc",
	)
	customers = sum(row.customers for row in rows)
	monetary = sum(row.monetary or 0 for row in rows)
	segments = [
		{
			"segment": row.segment,
			"customers": row.customers,
			"monetary": float(row.monetary or 0),
			"customer_share": _share(row.customers, customers),
			"revenue_share": _share(row.monetary or 0, monetary),
		}
		for row in rows
	]
	return {"run": run, "customers": customers, "monetary": float(monetary), "segments": segments}


def get_matrix(profile: str, run: str | None = None) -> dict:
	"""R by F cells with customers, revenue and the most common segment in each cell."""
	run = resolve_run(profile, run)
	rows = frappe.get_all(
		SNAPSHOT,
		{"run": run, "r_score": [">", 0]},
		["r_score", "f_score", "segment", COUNT, SUM_MONETARY],
		group_by="r_score, f_score, segment",
	)
	cells = {}
	for row in rows:
		cell = cells.setdefault(
			(row.r_score, row.f_score),
			{
				"recency": row.r_score,
				"frequency": row.f_score,
				"customers": 0,
				"monetary": 0.0,
				"_top": (0, ""),
			},
		)
		cell["customers"] += row.customers
		cell["monetary"] += float(row.monetary or 0)
		cell["_top"] = max(cell["_top"], (row.customers, row.segment))
	for cell in cells.values():
		cell["segment"] = cell.pop("_top")[1]
	return {"run": run, "cells": list(cells.values())}


def get_migration(profile: str, run: str | None = None) -> dict:
	run = resolve_run(profile, run)
	movements = frappe.get_all(SNAPSHOT, {"run": run}, ["movement", COUNT], group_by="movement")
	transitions = frappe.get_all(
		SNAPSHOT,
		{"run": run, "previous_segment": ["is", "set"]},
		["previous_segment as from_segment", "segment as to_segment", COUNT],
		group_by="previous_segment, segment",
		order_by="customers desc",
	)
	return {
		"run": run,
		"movements": [{"movement": m.movement, "customers": m.customers} for m in movements],
		"transitions": [dict(t) for t in transitions],
	}


def get_customers(profile: str, run: str | None = None, limit: int = 50, offset: int = 0, **slices) -> dict:
	run = resolve_run(profile, run)
	filters = {"run": run, **{key: value for key, value in slices.items() if key in SLICES and value}}
	rows = frappe.get_all(
		SNAPSHOT,
		filters,
		ROW_FIELDS,
		order_by="monetary desc, entity asc",
		start=int(offset),
		page_length=int(limit),
	)
	return {"run": run, "total": frappe.db.count(SNAPSHOT, filters), "rows": [dict(row) for row in rows]}


def _share(part, whole) -> float:
	return round(float(part) * 100 / float(whole), 2) if whole else 0.0
