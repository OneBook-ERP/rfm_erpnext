from datetime import date

import frappe
from frappe.tests import IntegrationTestCase

from rfm_erpnext import api
from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.run import execute_profile
from rfm_erpnext.tests.scenarios import build_population
from rfm_erpnext.tests.seed import get_test_company, seed_transactions

AS_OF = date(2026, 6, 30)
LATER = date(2026, 10, 30)


class TestAnalytics(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.population = build_population(AS_OF, per_persona=5)
		seed_transactions(cls.population.transactions, get_test_company(), prefix="RFMT-")
		cls.profile = create_profile(
			f"Analytics {frappe.generate_hash(length=6)}", get_test_company(), "D2C"
		).name
		cls.first = execute_profile(cls.profile, AS_OF)
		cls.second = execute_profile(cls.profile, LATER)
		cls.total = len(cls.population.persona_of)
		cls.second_total = frappe.db.get_value("RFM Run", cls.second, "customer_count")

	def test_profiles_lists_enabled_profiles_with_their_latest_run(self):
		listed = {p["name"]: p for p in api.get_profiles()}
		self.assertEqual(listed[self.profile]["latest_run"], self.second)
		self.assertEqual(listed[self.profile]["as_of_date"], str(LATER))

	def test_overview_defaults_to_the_latest_completed_run(self):
		overview = api.get_overview(self.profile)
		self.assertEqual((overview["run"], overview["customers"]), (self.second, self.second_total))

	def test_segment_distribution_adds_up(self):
		segments = api.get_overview(self.profile, self.first)["segments"]
		self.assertEqual(sum(s["customers"] for s in segments), self.total)
		self.assertAlmostEqual(sum(s["customer_share"] for s in segments), 100, places=1)
		self.assertAlmostEqual(sum(s["revenue_share"] for s in segments), 100, places=1)

	def test_matrix_cells_cover_every_customer_and_revenue(self):
		matrix = api.get_matrix(self.profile, self.first)
		self.assertEqual(sum(c["customers"] for c in matrix["cells"]), self.total)
		revenue = frappe.db.sql("select sum(monetary) from `tabRFM Snapshot` where run=%s", self.first)[0][0]
		self.assertAlmostEqual(sum(c["monetary"] for c in matrix["cells"]), float(revenue), places=1)
		self.assertTrue(all(1 <= c["recency"] <= 5 and 1 <= c["frequency"] <= 5 for c in matrix["cells"]))

	def test_each_matrix_cell_names_its_most_common_segment(self):
		counts = frappe.db.sql(
			"""select r_score, f_score, segment, count(*) n from `tabRFM Snapshot`
			where run=%s and r_score > 0 group by r_score, f_score, segment""",
			self.first,
			as_dict=True,
		)
		for cell in api.get_matrix(self.profile, self.first)["cells"]:
			self.assertEqual(set(cell), {"recency", "frequency", "customers", "monetary", "segment"})
			in_cell = {
				c.segment: c.n
				for c in counts
				if (c.r_score, c.f_score) == (cell["recency"], cell["frequency"])
			}
			self.assertEqual(in_cell[cell["segment"]], max(in_cell.values()))

	def test_migration_counts_every_customer_by_movement(self):
		migration = api.get_migration(self.profile, self.second)
		self.assertEqual(sum(m["customers"] for m in migration["movements"]), self.second_total)
		self.assertIn("slipped", {m["movement"] for m in migration["movements"]})

	def test_migration_transitions_link_previous_to_current_segments(self):
		transitions = api.get_migration(self.profile, self.second)["transitions"]
		self.assertEqual(sum(t["customers"] for t in transitions), self.second_total)
		self.assertTrue(all(t["from_segment"] and t["to_segment"] for t in transitions))

	def test_customers_whose_last_order_leaves_the_window_are_reported_as_lost(self):
		self.assertEqual(self.second_total, self.total)
		lost = api.get_customers(self.profile, self.second, segment="Lost")
		self.assertGreater(lost["total"], 0)
		self.assertTrue(all(row["is_lapsed"] and row["rfm_code"] is None for row in lost["rows"]))

	def test_lost_customers_are_left_out_of_the_score_matrix(self):
		cells = api.get_matrix(self.profile, self.second)["cells"]
		lost = api.get_customers(self.profile, self.second, segment="Lost")["total"]
		self.assertEqual(sum(c["customers"] for c in cells), self.second_total - lost)

	def test_lost_customers_show_up_in_the_overview_with_no_revenue(self):
		lost = next(
			s for s in api.get_overview(self.profile, self.second)["segments"] if s["segment"] == "Lost"
		)
		self.assertEqual(lost["monetary"], 0)

	def test_first_run_has_no_transitions(self):
		self.assertEqual(api.get_migration(self.profile, self.first)["transitions"], [])

	def test_customer_drill_down_filters_by_segment(self):
		page = api.get_customers(self.profile, self.first, segment="Champions")
		self.assertTrue(page["rows"])
		self.assertEqual({r["segment"] for r in page["rows"]}, {"Champions"})
		self.assertEqual(page["total"], len(page["rows"]))

	def test_customer_drill_down_filters_by_movement_and_slice(self):
		page = api.get_customers(self.profile, self.second, movement="slipped")
		self.assertEqual({r["movement"] for r in page["rows"]}, {"slipped"})
		territory = page["rows"][0]["territory"]
		sliced = api.get_customers(self.profile, self.second, territory=territory)
		self.assertEqual({r["territory"] for r in sliced["rows"]}, {territory})

	def test_customer_drill_down_pages_results(self):
		page = api.get_customers(self.profile, self.first, limit=10, offset=0)
		rest = api.get_customers(self.profile, self.first, limit=10, offset=10)
		self.assertEqual((len(page["rows"]), page["total"]), (10, self.total))
		self.assertFalse({r["entity"] for r in page["rows"]} & {r["entity"] for r in rest["rows"]})

	def test_drill_down_rows_expose_scores_and_metrics(self):
		row = api.get_customers(self.profile, self.first, limit=1)["rows"][0]
		for key in ("entity", "segment", "rfm_code", "recency_days", "frequency", "monetary", "movement"):
			self.assertIn(key, row)

	def test_unknown_profile_has_no_completed_run(self):
		with self.assertRaises(frappe.DoesNotExistError):
			api.get_overview("No Such Profile")

	def test_users_without_read_permission_are_refused(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		with self.assertRaises(frappe.PermissionError):
			api.get_overview(self.profile)

	def test_run_now_enqueues_the_profile_run(self):
		from unittest.mock import patch

		with patch("rfm_erpnext.api.frappe.enqueue") as enqueue:
			api.run_now(self.profile)
		enqueue.assert_called_once()
		self.assertEqual(enqueue.call_args.kwargs["profile_name"], self.profile)

	def test_run_now_needs_write_permission(self):
		frappe.set_user("Guest")
		self.addCleanup(frappe.set_user, "Administrator")
		with self.assertRaises(frappe.PermissionError):
			api.run_now(self.profile)
