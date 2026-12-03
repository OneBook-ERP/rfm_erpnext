import frappe
from frappe.model.document import Document


class RFMProfile(Document):
	def validate(self):
		from rfm_erpnext.runner.profile import engine_from_profile

		try:
			engine_from_profile(self, frappe.utils.getdate())
		except ValueError as error:
			frappe.throw(str(error), title="Invalid RFM profile")
