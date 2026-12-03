from datetime import date
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.run import execute_profile
from rfm_erpnext.tests.scenarios import build_population
from rfm_erpnext.tests.seed import get_test_company, seed_customers, seed_transactions

AS_OF = date(2026, 6, 30)


class TestRunner(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.population = build_population(AS_OF, per_persona=4)
		seed_transactions(cls.population.transactions, get_test_company(), prefix="RFMT-")

	def setUp(self):
		self.profile = create_profile(f"Runner {frappe.generate_hash(length=6)}", get_test_company(), "D2C")

	def snapshots(self, run, **filters):
		return frappe.get_all("RFM Snapshot", {"run": run, **filters}, "*")

	def test_run_completes_and_writes_one_snapshot_per_customer(self):
		run = execute_profile(self.profile.name, AS_OF)
		doc = frappe.get_doc("RFM Run", run)
		self.assertEqual(doc.status, "Completed")
		self.assertEqual(doc.customer_count, len(self.population.persona_of))
		self.assertEqual(len(self.snapshots(run)), doc.customer_count)

	def test_snapshot_carries_scores_metrics_and_slice_dimensions(self):
		run = execute_profile(self.profile.name, AS_OF)
		snapshot = self.snapshots(run, entity="champion-000")[0]
		self.assertEqual(snapshot.entity_type, "Customer")
		self.assertEqual(snapshot.rfm_code, f"{snapshot.r_score}{snapshot.f_score}{snapshot.m_score}")
		self.assertGreater(snapshot.frequency, 1)
		customer = frappe.db.get_value(
			"Customer", "champion-000", ["customer_group", "territory"], as_dict=True
		)
		self.assertTrue(customer.territory)
		self.assertEqual(
			(snapshot.customer_group, snapshot.territory), (customer.customer_group, customer.territory)
		)
		self.assertEqual(snapshot.movement, "new_entry")

	def test_second_run_records_previous_segment_and_movement(self):
		first = execute_profile(self.profile.name, AS_OF)
		later = execute_profile(self.profile.name, date(2026, 10, 30))
		previous = {s.entity: s.segment for s in self.snapshots(first)}
		for snapshot in self.snapshots(later):
			self.assertEqual(snapshot.previous_segment, previous.get(snapshot.entity))
		self.assertIn("slipped", {s.movement for s in self.snapshots(later)})

	def test_runs_on_the_same_date_do_not_count_as_history(self):
		execute_profile(self.profile.name, AS_OF)
		again = execute_profile(self.profile.name, AS_OF)
		self.assertEqual({s.movement for s in self.snapshots(again)}, {"new_entry"})

	def test_disabled_profile_cannot_run(self):
		self.profile.db_set("enabled", 0)
		with self.assertRaises(frappe.ValidationError):
			execute_profile(self.profile.name, AS_OF)
		self.assertFalse(frappe.db.exists("RFM Run", {"profile": self.profile.name}))

	def test_failure_marks_the_run_failed_and_raises(self):
		with patch("rfm_erpnext.runner.run.load_transactions", side_effect=RuntimeError("source offline")):
			with self.assertRaises(RuntimeError):
				execute_profile(self.profile.name, AS_OF)
		run = frappe.get_last_doc("RFM Run", {"profile": self.profile.name})
		self.assertEqual(run.status, "Failed")
		self.assertIn("source offline", run.error)
		self.assertFalse(self.snapshots(run.name))

	def test_lost_customers_are_stored_without_scores_and_flagged(self):
		execute_profile(self.profile.name, AS_OF)
		later = execute_profile(self.profile.name, date(2027, 6, 30))
		lost = self.snapshots(later, segment="Lost")
		self.assertTrue(lost)
		for snapshot in lost:
			self.assertEqual((snapshot.is_lapsed, snapshot.movement), (1, "slipped"))
			self.assertIsNone(snapshot.rfm_code)
			self.assertEqual((snapshot.frequency, snapshot.monetary), (0, 0))

	def test_lost_customers_are_not_carried_into_a_third_run(self):
		execute_profile(self.profile.name, AS_OF)
		execute_profile(self.profile.name, date(2027, 6, 30))
		third = execute_profile(self.profile.name, date(2027, 9, 30))
		self.assertEqual(self.snapshots(third), [])
