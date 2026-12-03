from datetime import date

import frappe
from frappe.tests import IntegrationTestCase

from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.source import load_transactions
from rfm_erpnext.tests.seed import get_test_company, insert_invoice_rows, seed_customers

AS_OF = date(2026, 6, 30)


def invoice(customer, posting_date, net, **extra):
	return {
		"customer": customer,
		"company": get_test_company(),
		"posting_date": posting_date,
		"base_net_total": net,
		**extra,
	}


class TestSource(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		seed_customers(["Source A", "Source B"])

	def setUp(self):
		self.profile = create_profile(f"Source {frappe.generate_hash(length=6)}", get_test_company(), "D2C")

	def load(self):
		return {t.document: t for t in load_transactions(self.profile, AS_OF)}

	def test_submitted_invoice_becomes_a_sale(self):
		insert_invoice_rows([invoice("Source A", "2026-06-01", 500, name="SRC-1")])
		sale = self.load()["SRC-1"]
		self.assertEqual((sale.customer, sale.amount, sale.is_return), ("Source A", 500, False))

	def test_credit_note_becomes_a_positive_return(self):
		insert_invoice_rows([invoice("Source A", "2026-06-02", -120, name="SRC-CN", is_return=1)])
		credit = self.load()["SRC-CN"]
		self.assertEqual((credit.amount, credit.is_return), (120, True))

	def test_drafts_and_cancelled_invoices_are_excluded(self):
		insert_invoice_rows(
			[
				invoice("Source A", "2026-06-01", 10, name="SRC-DRAFT", docstatus=0),
				invoice("Source A", "2026-06-01", 10, name="SRC-CANCELLED", docstatus=2),
			]
		)
		self.assertFalse({"SRC-DRAFT", "SRC-CANCELLED"} & set(self.load()))

	def test_other_companies_are_excluded(self):
		insert_invoice_rows(
			[invoice("Source A", "2026-06-01", 10, name="SRC-OTHER", company="Some Other Co")]
		)
		self.assertNotIn("SRC-OTHER", self.load())

	def test_invoices_outside_the_window_are_excluded(self):
		insert_invoice_rows(
			[
				invoice("Source A", "2024-01-01", 10, name="SRC-OLD"),
				invoice("Source A", "2026-07-15", 10, name="SRC-FUTURE"),
				invoice("Source A", "2025-07-01", 10, name="SRC-EDGE"),
			]
		)
		loaded = self.load()
		self.assertNotIn("SRC-OLD", loaded)
		self.assertNotIn("SRC-FUTURE", loaded)
		self.assertIn("SRC-EDGE", loaded)

	def test_gross_basis_uses_the_grand_total(self):
		insert_invoice_rows([invoice("Source A", "2026-06-01", 100, name="SRC-TAX", base_grand_total=118)])
		self.profile.monetary_basis = "Grand Total"
		self.assertEqual(self.load()["SRC-TAX"].amount, 118)

	def test_real_submitted_invoice_and_credit_note_are_read(self):
		from rfm_erpnext.tests.seed import create_real_invoice

		sale = create_real_invoice("Source B", get_test_company(), "2026-06-10", rate=300)
		credit = create_real_invoice(
			"Source B", get_test_company(), "2026-06-12", rate=100, return_against=sale
		)
		loaded = self.load()
		self.assertEqual(loaded[sale].amount, 300)
		self.assertEqual((loaded[credit].amount, loaded[credit].is_return), (100, True))
