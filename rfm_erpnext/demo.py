"""Load synthetic demo data into the current site. Development only."""

from datetime import timedelta

import frappe
from frappe.utils import getdate

from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.run import execute_profile
from rfm_erpnext.tests.scenarios import build_population
from rfm_erpnext.tests.seed import get_company, seed_transactions

PROFILE = "D2C Demo"


def seed_demo_data(confirm: bool = False, per_persona: int = 20):
	"""Seed synthetic customers and invoices, then run the demo profile twice. Needs confirm=True."""
	if not confirm:
		frappe.throw("This writes synthetic customers and invoices. Pass confirm=True to continue.")
	today = getdate()
	company = get_company()
	seed_transactions(build_population(today, per_persona=per_persona).transactions, company)
	if not frappe.db.exists("RFM Profile", PROFILE):
		create_profile(PROFILE, company, "D2C")
	execute_profile(PROFILE, today - timedelta(days=60))
	execute_profile(PROFILE, today)
	frappe.db.commit()
