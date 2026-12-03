import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import getdate

from rfm_erpnext.demo import rename_demo_customers
from rfm_erpnext.engine.models import Transaction
from rfm_erpnext.tests.seed import get_test_company, seed_transactions

PREFIX = "RFMN-"


class TestRenameDemoCustomers(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.company = get_test_company()

	def setUp(self):
		token = frappe.generate_hash(length=6)
		self.old, self.new, self.document = f"zz-{token}", f"Zoya Zz{token}", f"N-{token}"
		self.seed(self.old, self.document)

	def seed(self, customer, document):
		seed_transactions([Transaction(customer, document, getdate(), 100)], self.company, prefix=PREFIX)

	def test_renames_customer_and_display_name_and_invoice_links(self):
		rename_demo_customers({self.old: self.new})
		assert frappe.db.exists("Customer", self.new)
		assert not frappe.db.exists("Customer", self.old)
		assert frappe.db.get_value("Customer", self.new, "customer_name") == self.new
		invoice = frappe.db.get_value(
			"Sales Invoice", f"{PREFIX}{self.document}", ["customer", "customer_name"], as_dict=True
		)
		assert (invoice.customer, invoice.customer_name) == (self.new, self.new)

	def test_second_call_changes_nothing(self):
		assert rename_demo_customers({self.old: self.new}) == 1
		assert rename_demo_customers({self.old: self.new}) == 0

	def test_does_not_overwrite_an_existing_customer(self):
		self.seed(self.new, f"{self.document}-b")
		assert rename_demo_customers({self.old: self.new}) == 0
		assert frappe.db.exists("Customer", self.old)
