"""Execute one RFM evaluation for a profile and record it as an RFM Run."""

import traceback

import frappe
from frappe.utils import getdate, now_datetime

from rfm_erpnext.runner.customer_view import sync_customer_fields
from rfm_erpnext.runner.profile import engine_from_profile
from rfm_erpnext.runner.snapshots import previous_segments, write_snapshots
from rfm_erpnext.runner.source import load_transactions

SAVEPOINT = "rfm_run"


def execute_profile(profile_name: str, as_of=None) -> str:
	"""Run the profile as of a date (default today). Returns the RFM Run name."""
	profile = frappe.get_doc("RFM Profile", profile_name)
	if not profile.enabled:
		frappe.throw(f"RFM Profile {profile_name} is disabled")
	as_of = getdate(as_of)
	run = frappe.get_doc(
		{
			"doctype": "RFM Run",
			"profile": profile_name,
			"as_of_date": as_of,
			"status": "Running",
			"started_at": now_datetime(),
		}
	).insert(ignore_permissions=True)
	_persist()
	frappe.db.savepoint(SAVEPOINT)
	try:
		results = engine_from_profile(profile, as_of).run(
			load_transactions(profile, as_of), previous_segments(profile_name, as_of)
		)
		write_snapshots(run.name, profile_name, results)
		sync_customer_fields(results)
	except Exception:
		frappe.db.rollback(save_point=SAVEPOINT)
		_mark(run, "Failed", error=traceback.format_exc())
		raise
	_mark(run, "Completed", customer_count=len(results))
	return run.name


def _mark(run, status: str, **values):
	run.db_set({"status": status, "finished_at": now_datetime(), **values})
	_persist()


def _persist():
	"""Commit so run state survives a failing job. Tests keep their own transaction."""
	if not frappe.flags.in_test:
		frappe.db.commit()
