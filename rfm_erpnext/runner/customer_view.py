"""RFM on the Customer: stamped fields, a summary for the form, and the follow-up action."""

import frappe
from frappe.utils import add_days, getdate

from rfm_erpnext.runner.actions import URGENT_SEGMENTS, due_days, recommended_action

TODO_MARKER = "RFM"
SUMMARY_FIELDS = [
	"profile",
	"run",
	"segment",
	"previous_segment",
	"movement",
	"is_lapsed",
	"is_cold_start",
	"rfm_code",
	"r_score",
	"f_score",
	"m_score",
	"recency_days",
	"frequency",
	"monetary",
	"return_value",
	"computed_on",
]


def sync_customer_fields(results) -> None:
	"""Copy the segment and code of a run onto each Customer, for list columns and filters."""
	frappe.db.bulk_update(
		"Customer",
		{
			result.customer: {
				"rfm_segment": result.segment,
				"rfm_code": result.scores.code if result.scores else "",
			}
			for result in results
		},
		update_modified=False,
	)


def get_customer_summary(customer: str) -> dict | None:
	"""The latest snapshot of a customer with its recommended action, or None without RFM data."""
	rows = frappe.get_all(
		"RFM Snapshot",
		{"entity_type": "Customer", "entity": customer},
		SUMMARY_FIELDS,
		order_by="computed_on desc, creation desc",
		limit=1,
	)
	if not rows:
		return None
	summary = rows[0]
	summary["action"] = recommended_action(summary["segment"])
	summary["open_todo"] = _open_todo(customer)
	return summary


def create_follow_up(customer: str) -> dict:
	"""Create a ToDo for the customer's segment action, or return the one already open."""
	summary = get_customer_summary(customer)
	if not summary:
		frappe.throw(f"No RFM data for customer {customer}")
	if todo := summary["open_todo"]:
		return {"todo": todo, "existing": True}
	segment = summary["segment"]
	todo = frappe.get_doc(
		{
			"doctype": "ToDo",
			"allocated_to": frappe.db.get_value("Customer", customer, "account_manager")
			or frappe.session.user,
			"reference_type": "Customer",
			"reference_name": customer,
			"description": f"{TODO_MARKER} {segment}: {summary['action']}",
			"date": add_days(getdate(), due_days(segment)),
			"priority": "High" if segment in URGENT_SEGMENTS else "Medium",
		}
	).insert(ignore_permissions=True)
	return {"todo": todo.name, "existing": False}


def create_follow_ups(customers: list[str]) -> dict:
	"""Create follow-ups for many customers. Customers without RFM data are skipped."""
	counts = {"created": 0, "existing": 0, "skipped": 0}
	for customer in customers:
		if not get_customer_summary(customer):
			counts["skipped"] += 1
			continue
		counts["existing" if create_follow_up(customer)["existing"] else "created"] += 1
	return counts


def _open_todo(customer: str) -> str | None:
	return frappe.db.get_value(
		"ToDo",
		{
			"reference_type": "Customer",
			"reference_name": customer,
			"status": "Open",
			"description": ("like", f"{TODO_MARKER} %"),
		},
		"name",
	)
