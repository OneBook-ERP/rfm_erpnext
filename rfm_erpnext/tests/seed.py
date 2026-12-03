"""Seed synthetic customers and invoices into the current site. Test and demo data only."""

import frappe
from frappe.utils import now

from rfm_erpnext.engine.models import Transaction

INVOICE_FIELDS = (
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"idx",
	"customer",
	"company",
	"posting_date",
	"is_return",
	"base_net_total",
	"base_grand_total",
	"status",
)


def get_company() -> str:
	company = frappe.db.get_value("Company", {}, "name")
	if not company:
		frappe.throw("Integration tests need a site with a Company. Run the ERPNext setup wizard first.")
	return company


def get_leaf(doctype: str) -> str:
	"""First non-group node of a tree doctype such as Customer Group or Territory."""
	return frappe.db.get_value(doctype, {"is_group": 0}, "name")


def seed_customers(names, customer_group=None, territory=None):
	customer_group = customer_group or get_leaf("Customer Group")
	territory = territory or get_leaf("Territory")
	for name in names:
		if not frappe.db.exists("Customer", name):
			frappe.get_doc(
				{
					"doctype": "Customer",
					"customer_name": name,
					"customer_type": "Company",
					"customer_group": customer_group,
					"territory": territory,
				}
			).insert(ignore_permissions=True)


def insert_invoice_rows(rows: list[dict]):
	"""Insert minimal submitted Sales Invoice rows directly. Fast, bypasses GL posting."""
	stamp = now()
	values = []
	for index, row in enumerate(rows):
		base = {
			"owner": "Administrator",
			"creation": stamp,
			"modified": stamp,
			"modified_by": "Administrator",
			"docstatus": 1,
			"idx": 0,
			"is_return": 0,
			"base_grand_total": row["base_net_total"],
			"status": "Return" if row.get("is_return") else "Paid",
		}
		merged = {**base, **row}
		merged.setdefault("name", f"RFM-TEST-{frappe.generate_hash(length=10)}-{index}")
		values.append([merged[field] for field in INVOICE_FIELDS])
	frappe.db.bulk_insert("Sales Invoice", INVOICE_FIELDS, values)


def seed_transactions(transactions: list[Transaction], company: str):
	"""Write engine transactions as Customers and Sales Invoices."""
	seed_customers(sorted({t.customer for t in transactions}))
	insert_invoice_rows(
		[
			{
				"name": f"RFM-{t.document}",
				"customer": t.customer,
				"company": company,
				"posting_date": t.posting_date,
				"is_return": int(t.is_return),
				"base_net_total": -t.amount if t.is_return else t.amount,
			}
			for t in transactions
		]
	)


def create_real_invoice(customer, company, posting_date, rate, return_against=None) -> str:
	"""Create and submit a genuine Sales Invoice (or credit note) through the ERPNext API."""
	item = _get_service_item()
	invoice = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": customer,
			"company": company,
			"set_posting_time": 1,
			"posting_date": posting_date,
			"due_date": posting_date,
			"is_return": int(bool(return_against)),
			"return_against": return_against,
			"items": [{"item_code": item, "qty": -1 if return_against else 1, "rate": rate}],
		}
	)
	invoice.insert(ignore_permissions=True).submit()
	return invoice.name


def _get_service_item() -> str:
	code = "RFM Test Service"
	if not frappe.db.exists("Item", code):
		frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": code,
				"item_group": "Services",
				"stock_uom": "Nos",
				"is_stock_item": 0,
			}
		).insert(ignore_permissions=True)
	return code
