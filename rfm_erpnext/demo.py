"""Load synthetic demo data into the current site. Development only."""

from datetime import timedelta

import frappe
from frappe.utils import getdate

from rfm_erpnext.engine.models import Transaction
from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.run import execute_profile
from rfm_erpnext.tests.people import demo_name_map
from rfm_erpnext.tests.scenarios import build_population
from rfm_erpnext.tests.seed import get_company, seed_transactions

PROFILE = "D2C Demo"


def seed_demo_data(confirm: bool = False, per_persona: int = 20):
	"""Seed synthetic customers and invoices, then run the demo profile twice. Needs confirm=True."""
	if not confirm:
		frappe.throw("This writes synthetic customers and invoices. Pass confirm=True to continue.")
	today = getdate()
	company = get_company()
	population = build_population(today, per_persona=per_persona)
	names = demo_name_map(population.persona_of)
	seed_transactions(
		[
			Transaction(names[t.customer], t.document, t.posting_date, t.amount, t.is_return)
			for t in population.transactions
		],
		company,
	)
	if not frappe.db.exists("RFM Profile", PROFILE):
		create_profile(PROFILE, company, "D2C")
	execute_profile(PROFILE, today - timedelta(days=60))
	execute_profile(PROFILE, today)
	frappe.db.commit()


def rename_demo_customers(mapping: dict[str, str]) -> int:
	"""Rename customers by old id to new name. Skips missing sources and taken targets. Returns the count."""
	renamed = 0
	for old, new in mapping.items():
		if not frappe.db.exists("Customer", old) or frappe.db.exists("Customer", new):
			continue
		frappe.rename_doc("Customer", old, new, force=True)
		frappe.db.set_value("Customer", new, "customer_name", new, update_modified=False)
		frappe.db.set_value("Sales Invoice", {"customer": new}, "customer_name", new, update_modified=False)
		renamed += 1
	return renamed


def rename_existing_demo_customers(per_persona: int = 20) -> int:
	"""Give the persona-named demo customers realistic names."""
	population = build_population(getdate(), per_persona=per_persona)
	count = rename_demo_customers(demo_name_map(population.persona_of))
	frappe.db.commit()
	return count
