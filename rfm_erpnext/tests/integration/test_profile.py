from datetime import date

import frappe
from frappe.tests import IntegrationTestCase

from rfm_erpnext.engine.presets import b2b_engine, d2c_engine
from rfm_erpnext.runner.presets import create_profile
from rfm_erpnext.runner.profile import engine_from_profile
from rfm_erpnext.tests.scenarios import build_population
from rfm_erpnext.tests.seed import get_test_company

AS_OF = date(2026, 6, 30)


def segments(engine, population):
	return [(r.customer, r.segment, r.scores.code) for r in engine.run(population.transactions)]


class TestProfile(IntegrationTestCase):
	def test_d2c_profile_matches_the_d2c_preset_engine(self):
		profile = create_profile("D2C Test", get_test_company(), "D2C")
		population = build_population(AS_OF)
		self.assertEqual(
			segments(engine_from_profile(profile, AS_OF), population), segments(d2c_engine(AS_OF), population)
		)

	def test_b2b_profile_matches_the_b2b_preset_engine(self):
		profile = create_profile("B2B Test", get_test_company(), "B2B")
		population = build_population(AS_OF, scale=100, time_scale=2)
		self.assertEqual(
			segments(engine_from_profile(profile, AS_OF), population), segments(b2b_engine(AS_OF), population)
		)

	def test_profile_stores_the_seven_default_segments(self):
		profile = create_profile("Segments Test", get_test_company(), "D2C")
		self.assertEqual(len(profile.segment_rules), 7)

	def test_duplicate_rule_priorities_are_rejected_on_save(self):
		profile = create_profile("Dup Test", get_test_company(), "D2C", save=False)
		profile.segment_rules[1].priority = profile.segment_rules[0].priority
		with self.assertRaises(frappe.ValidationError):
			profile.insert()

	def test_overlapping_threshold_bands_are_rejected_on_save(self):
		profile = create_profile("Overlap Test", get_test_company(), "B2B", save=False)
		profile.thresholds[0].max_value = None
		with self.assertRaises(frappe.ValidationError):
			profile.insert()

	def test_unknown_preset_is_rejected(self):
		with self.assertRaises(ValueError):
			create_profile("Bad Preset", get_test_company(), "Mystery", save=False)

	def test_lost_segment_comes_from_the_profile(self):
		profile = create_profile("Lost Test", get_test_company(), "D2C")
		self.assertEqual(engine_from_profile(profile, AS_OF).matrix.lost_segment, "Lost")
		profile.lost_segment = ""
		self.assertIsNone(engine_from_profile(profile, AS_OF).matrix.lost_segment)
