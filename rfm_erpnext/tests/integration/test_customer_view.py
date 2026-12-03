from datetime import date, timedelta

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate

from rfm_erpnext.install import ensure_customer_fields
from rfm_erpnext.runner.customer_view import create_follow_up, create_follow_ups, get_customer_summary
from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.run import execute_profile
from rfm_erpnext.tests.scenarios import build_population
from rfm_erpnext.tests.seed import get_test_company, seed_transactions

AS_OF = date(2026, 6, 30)
CHAMPION, AT_RISK = "champion-000", "at_risk-000"


class TestCustomerView(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		ensure_customer_fields()
		cls.population = build_population(AS_OF, per_persona=3)
		seed_transactions(cls.population.transactions, get_test_company(), prefix="RFMV-")

	def setUp(self):
		self.profile = create_profile(f"View {frappe.generate_hash(length=6)}", get_test_company(), "D2C")
		self.run = execute_profile(self.profile.name, AS_OF)
		frappe.db.delete("ToDo", {"reference_type": "Customer", "reference_name": AT_RISK})

	def snapshot(self, customer, run=None):
		return frappe.get_all("RFM Snapshot", {"run": run or self.run, "entity": customer}, "*")[0]

	def test_ensure_customer_fields_is_repeatable(self):
		ensure_customer_fields()
		for field in ("rfm_segment", "rfm_code"):
			self.assertEqual(frappe.db.count("Custom Field", {"dt": "Customer", "fieldname": field}), 1)

	def test_a_run_stamps_segment_and_code_on_the_customer(self):
		snapshot = self.snapshot(CHAMPION)
		customer = frappe.db.get_value("Customer", CHAMPION, ["rfm_segment", "rfm_code"], as_dict=True)
		self.assertEqual((customer.rfm_segment, customer.rfm_code), (snapshot.segment, snapshot.rfm_code))

	def test_a_lapsed_customer_is_stamped_lost_without_a_code(self):
		execute_profile(self.profile.name, AS_OF + timedelta(days=800))
		customer = frappe.db.get_value("Customer", CHAMPION, ["rfm_segment", "rfm_code"], as_dict=True)
		self.assertEqual((customer.rfm_segment, customer.rfm_code or ""), ("Lost", ""))

	def test_summary_has_scores_metrics_movement_and_the_recommended_action(self):
		summary = get_customer_summary(AT_RISK)
		snapshot = self.snapshot(AT_RISK)
		self.assertEqual(summary["segment"], snapshot.segment)
		self.assertEqual(
			(summary["r_score"], summary["f_score"], summary["m_score"]),
			(snapshot.r_score, snapshot.f_score, snapshot.m_score),
		)
		self.assertEqual(summary["recency_days"], snapshot.recency_days)
		self.assertEqual(summary["movement"], snapshot.movement)
		self.assertIn("win-back", summary["action"].lower())

	def test_summary_is_none_for_a_customer_without_rfm_data(self):
		self.assertIsNone(get_customer_summary("no such customer"))

	def test_follow_up_creates_a_todo_on_the_customer_with_the_action_and_a_due_date(self):
		todo = frappe.get_doc("ToDo", create_follow_up(AT_RISK)["todo"])
		self.assertEqual((todo.reference_type, todo.reference_name), ("Customer", AT_RISK))
		self.assertIn("win-back", todo.description.lower())
		self.assertGreater(getdate(todo.date), getdate(add_days(getdate(), -1)))
		self.assertEqual(todo.status, "Open")

	def test_follow_up_twice_reuses_the_open_todo(self):
		first, second = create_follow_up(AT_RISK), create_follow_up(AT_RISK)
		self.assertEqual(first["todo"], second["todo"])
		self.assertTrue(second["existing"])
		self.assertFalse(first["existing"])

	def test_follow_up_for_a_customer_without_rfm_data_fails_loudly(self):
		with self.assertRaises(frappe.ValidationError):
			create_follow_up("no such customer")

	def test_bulk_follow_ups_count_created_existing_and_skipped(self):
		create_follow_up(CHAMPION)
		result = create_follow_ups([CHAMPION, AT_RISK, "no such customer"])
		self.assertEqual((result["created"], result["existing"], result["skipped"]), (1, 1, 1))
