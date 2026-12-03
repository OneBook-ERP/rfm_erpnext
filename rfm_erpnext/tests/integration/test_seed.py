from datetime import date

import frappe
from frappe.tests import IntegrationTestCase

from rfm_erpnext.engine.models import Transaction
from rfm_erpnext.tests.invoice_lines import CATALOG
from rfm_erpnext.tests.seed import (
	backfill_invoice_items,
	get_test_company,
	insert_invoice_rows,
	seed_customers,
	seed_transactions,
)


def items_of(invoice):
	return frappe.get_all(
		"Sales Invoice Item",
		{"parent": invoice},
		["item_code", "qty", "rate", "amount", "base_net_amount", "income_account"],
		order_by="idx",
	)


class TestSeededInvoices(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		company = get_test_company()
		cls.rows = [
			Transaction("Seed A", "SEED-1", date(2026, 6, 1), 1234.56),
			Transaction("Seed A", "SEED-2", date(2026, 6, 5), 40),
			Transaction("Seed A", "SEED-3", date(2026, 6, 9), 300, is_return=True),
		]
		seed_transactions(cls.rows, company)

	def test_each_invoice_has_items_that_add_up_to_its_total(self):
		for transaction in self.rows:
			invoice = f"RFM-{transaction.document}"
			total = frappe.db.get_value("Sales Invoice", invoice, "base_net_total")
			items = items_of(invoice)
			self.assertTrue(items)
			self.assertAlmostEqual(sum(i.base_net_amount for i in items), total, places=2)
			self.assertAlmostEqual(sum(i.amount for i in items), total, places=2)

	def test_credit_note_lines_have_negative_quantities(self):
		items = items_of("RFM-SEED-3")
		self.assertTrue(all(i.qty < 0 and i.amount < 0 for i in items))

	def test_sale_lines_have_positive_quantities_and_prices(self):
		items = items_of("RFM-SEED-1")
		self.assertTrue(all(i.qty > 0 and i.rate > 0 for i in items))

	def test_lines_use_the_seeded_item_catalog(self):
		catalog = {code for code, _ in CATALOG}
		self.assertTrue({i.item_code for i in items_of("RFM-SEED-1")} <= catalog)
		for code, price in CATALOG:
			self.assertEqual(
				frappe.db.get_value("Item Price", {"item_code": code, "selling": 1}, "price_list_rate"), price
			)

	def test_lines_post_to_the_company_income_account(self):
		income = frappe.db.get_value("Company", get_test_company(), "default_income_account")
		self.assertEqual({i.income_account for i in items_of("RFM-SEED-1")}, {income})

	def test_header_totals_are_filled_in(self):
		invoice = frappe.db.get_value(
			"Sales Invoice",
			"RFM-SEED-1",
			[
				"customer_name",
				"currency",
				"total",
				"net_total",
				"grand_total",
				"base_total",
				"due_date",
				"debit_to",
			],
			as_dict=True,
		)
		for key, value in invoice.items():
			self.assertTrue(value, key)
		self.assertEqual(invoice.total, invoice.grand_total)

	def test_a_seeded_invoice_loads_as_a_document_with_its_items(self):
		doc = frappe.get_doc("Sales Invoice", "RFM-SEED-1")
		self.assertTrue(doc.items)
		self.assertEqual(doc.docstatus, 1)

	def test_backfill_adds_items_to_header_only_invoices_once(self):
		seed_customers(["Seed B"])
		insert_invoice_rows(
			[
				{
					"customer": "Seed B",
					"company": get_test_company(),
					"posting_date": "2026-06-02",
					"base_net_total": 640,
					"name": "RFM-BACKFILL-1",
				}
			]
		)
		self.assertEqual(items_of("RFM-BACKFILL-1"), [])
		self.assertGreaterEqual(backfill_invoice_items(), 1)
		first = items_of("RFM-BACKFILL-1")
		self.assertAlmostEqual(sum(i.amount for i in first), 640, places=2)
		self.assertEqual(backfill_invoice_items(), 0)
		self.assertEqual(items_of("RFM-BACKFILL-1"), first)
