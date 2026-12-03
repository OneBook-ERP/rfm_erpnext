"""Read qualifying Sales Invoices as engine transactions."""

from datetime import date, timedelta

import frappe
from frappe.utils import getdate

from rfm_erpnext.engine.models import Transaction

AMOUNT_FIELDS = {"Net Total": "base_net_total", "Grand Total": "base_grand_total"}


def load_transactions(profile, as_of: date) -> list[Transaction]:
	"""Submitted, non-internal invoices and credit notes of the profile's company inside the window."""
	amount_field = AMOUNT_FIELDS[profile.monetary_basis]
	start = as_of - timedelta(days=profile.lookback_days)
	rows = frappe.get_all(
		"Sales Invoice",
		filters={
			"docstatus": 1,
			"company": profile.company,
			"is_internal_customer": 0,
			"posting_date": ["between", [start, as_of]],
		},
		fields=["name", "customer", "posting_date", "is_return", amount_field],
	)
	return [
		Transaction(
			row.customer, row.name, getdate(row.posting_date), abs(row[amount_field]), bool(row.is_return)
		)
		for row in rows
	]
