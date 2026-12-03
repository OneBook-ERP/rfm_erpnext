"""Whitelisted endpoints for the RFM workspace. Logic lives in `rfm_erpnext.runner`."""

import frappe

from rfm_erpnext.runner import analytics
from rfm_erpnext.runner.run import execute_profile


def _require_read():
	frappe.has_permission("RFM Snapshot", "read", throw=True)


@frappe.whitelist()
def get_profiles():
	_require_read()
	return analytics.get_profiles()


@frappe.whitelist()
def get_overview(profile, run=None):
	_require_read()
	return analytics.get_overview(profile, run)


@frappe.whitelist()
def get_matrix(profile, run=None):
	_require_read()
	return analytics.get_matrix(profile, run)


@frappe.whitelist()
def get_migration(profile, run=None):
	_require_read()
	return analytics.get_migration(profile, run)


@frappe.whitelist()
def get_customers(
	profile, run=None, segment=None, movement=None, customer_group=None, territory=None, limit=50, offset=0
):
	_require_read()
	return analytics.get_customers(
		profile,
		run,
		limit=limit,
		offset=offset,
		segment=segment,
		movement=movement,
		customer_group=customer_group,
		territory=territory,
	)


@frappe.whitelist()
def run_now(profile):
	frappe.has_permission("RFM Profile", "write", throw=True)
	frappe.enqueue(execute_profile, queue="long", profile_name=profile)
