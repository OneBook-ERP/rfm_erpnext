"""Seed synthetic customers and invoices into the current site. Test and demo data only."""

import frappe
from frappe.utils import now

from rfm_erpnext.engine.models import Transaction
from rfm_erpnext.tests.invoice_lines import CATALOG, split_into_lines

SEED_PREFIX = "RFM-"
TEST_COMPANY = "RFM Test Co"
PRICE_LIST = "Standard Selling"

STAMP_FIELDS = ("name", "owner", "creation", "modified", "modified_by", "docstatus", "idx")

INVOICE_FIELDS = (
	*STAMP_FIELDS,
	"customer",
	"customer_name",
	"company",
	"posting_date",
	"due_date",
	"is_return",
	"currency",
	"debit_to",
	"selling_price_list",
	"total_qty",
	"total",
	"net_total",
	"grand_total",
	"rounded_total",
	"base_total",
	"base_net_total",
	"base_grand_total",
	"base_rounded_total",
	"status",
)

ITEM_FIELDS = (
	*STAMP_FIELDS,
	"parent",
	"parenttype",
	"parentfield",
	"item_code",
	"item_name",
	"description",
	"qty",
	"uom",
	"stock_uom",
	"conversion_factor",
	"stock_qty",
	"rate",
	"amount",
	"base_rate",
	"base_amount",
	"net_rate",
	"net_amount",
	"base_net_rate",
	"base_net_amount",
	"price_list_rate",
	"base_price_list_rate",
	"income_account",
)


def get_company() -> str:
	company = frappe.db.get_value("Company", {}, "name")
	if not company:
		frappe.throw("Integration tests need a site with a Company. Run the ERPNext setup wizard first.")
	return company


def get_test_company() -> str:
	"""A company reserved for tests, so test data never mixes with demo data on the same site."""
	if not frappe.db.exists("Company", TEST_COMPANY):
		frappe.get_doc(
			{
				"doctype": "Company",
				"company_name": TEST_COMPANY,
				"abbr": "RTC",
				"default_currency": "INR",
				"country": "India",
				"chart_of_accounts": "Standard",
			}
		).insert(ignore_permissions=True)
		frappe.db.commit()
	return TEST_COMPANY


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


def seed_catalog(company: str):
	"""Create the demo items with a standard selling price each."""
	currency = frappe.db.get_value("Company", company, "default_currency")
	for code, price in CATALOG:
		if not frappe.db.exists("Item", code):
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": code,
					"item_name": code,
					"item_group": get_leaf("Item Group"),
					"stock_uom": "Nos",
					"is_stock_item": 0,
				}
			).insert(ignore_permissions=True)
		if not frappe.db.exists("Item Price", {"item_code": code, "price_list": PRICE_LIST}):
			frappe.get_doc(
				{
					"doctype": "Item Price",
					"item_code": code,
					"price_list": PRICE_LIST,
					"price_list_rate": price,
					"currency": currency,
					"selling": 1,
				}
			).insert(ignore_permissions=True)


def insert_invoice_rows(rows: list[dict]):
	"""Insert submitted Sales Invoice rows directly, bypassing GL posting.

	A row may carry `items`, a list of (item_code, qty, rate), which become the invoice lines.
	"""
	stamp = now()
	invoices, lines = [], []
	for index, row in enumerate(rows):
		row = dict(row)
		items = row.pop("items", [])
		invoice = _invoice_values(row, stamp, index)
		invoices.append([invoice[field] for field in INVOICE_FIELDS])
		lines.extend(_item_values(invoice, items, stamp))
	frappe.db.bulk_insert("Sales Invoice", INVOICE_FIELDS, invoices)
	if lines:
		frappe.db.bulk_insert("Sales Invoice Item", ITEM_FIELDS, lines)


def seed_transactions(transactions: list[Transaction], company: str, prefix: str = SEED_PREFIX):
	"""Write engine transactions as Customers, a price list of items, and Sales Invoices."""
	seed_customers(sorted({t.customer for t in transactions}))
	seed_catalog(company)
	insert_invoice_rows(
		[
			{
				"name": f"{prefix}{t.document}",
				"customer": t.customer,
				"company": company,
				"posting_date": t.posting_date,
				"is_return": int(t.is_return),
				"base_net_total": -t.amount if t.is_return else t.amount,
				"items": _lines_for(t.amount, t.document, t.is_return),
			}
			for t in transactions
		]
	)


def backfill_invoice_items() -> int:
	"""Give seeded header-only invoices item lines and full totals. Safe to repeat."""
	seed_catalog(get_company())
	invoices = frappe.db.sql(
		"""
		select si.name, si.customer, si.company, si.posting_date, si.base_net_total, si.is_return
		from `tabSales Invoice` si
		where si.name like %s and si.docstatus = 1
			and not exists (select 1 from `tabSales Invoice Item` item where item.parent = si.name)
		""",
		(f"{SEED_PREFIX}%",),
		as_dict=True,
	)
	stamp = now()
	lines = []
	for invoice in invoices:
		document = invoice.name.removeprefix(SEED_PREFIX)
		items = _lines_for(abs(invoice.base_net_total), document, bool(invoice.is_return))
		header = _invoice_values({**invoice, "items": items}, stamp, 0)
		frappe.db.set_value("Sales Invoice", invoice.name, _header_update(header), update_modified=False)
		lines.extend(_item_values(header, items, stamp))
	if lines:
		frappe.db.bulk_insert("Sales Invoice Item", ITEM_FIELDS, lines)
	return len(invoices)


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


def _lines_for(amount: float, document: str, is_return: bool):
	sign = -1 if is_return else 1
	return [(item, sign * qty, rate) for item, qty, rate in split_into_lines(amount, document)]


def _company_defaults(company: str) -> dict:
	"""Currency and accounts of the company. Unknown companies (used to test exclusion) borrow the default."""
	fields = ["default_currency", "default_receivable_account", "default_income_account"]
	exists = frappe.db.exists("Company", company)
	return frappe.db.get_value("Company", company if exists else get_company(), fields, as_dict=True)


def _invoice_values(row: dict, stamp, index: int) -> dict:
	defaults = _company_defaults(row["company"])
	total = row["base_net_total"]
	items = row.get("items", [])
	values = {
		"owner": "Administrator",
		"creation": stamp,
		"modified": stamp,
		"modified_by": "Administrator",
		"docstatus": 1,
		"idx": 0,
		"is_return": 0,
		"customer_name": row["customer"],
		"due_date": row["posting_date"],
		"currency": defaults.default_currency,
		"debit_to": defaults.default_receivable_account,
		"selling_price_list": PRICE_LIST,
		"total_qty": sum(qty for _, qty, _ in items),
		"total": total,
		"net_total": total,
		"grand_total": total,
		"rounded_total": total,
		"base_total": total,
		"base_grand_total": total,
		"base_rounded_total": total,
		"status": "Return" if row.get("is_return") else "Paid",
		"_income_account": defaults.default_income_account,
	}
	values.update({key: value for key, value in row.items() if key != "items"})
	values.setdefault("name", f"{SEED_PREFIX}TEST-{frappe.generate_hash(length=10)}-{index}")
	return values


def _header_update(header: dict) -> dict:
	keys = ("customer_name", "due_date", "currency", "debit_to", "selling_price_list", "total_qty")
	totals = ("total", "net_total", "grand_total", "rounded_total", "base_total", "base_grand_total")
	return {key: header[key] for key in (*keys, *totals, "base_rounded_total")}


def _item_values(invoice: dict, items: list, stamp) -> list[list]:
	rows = []
	for position, (code, qty, rate) in enumerate(items, start=1):
		amount = round(qty * rate, 2)
		rows.append(
			[
				f"{invoice['name']}-{position}",
				"Administrator",
				stamp,
				stamp,
				"Administrator",
				1,
				position,
				invoice["name"],
				"Sales Invoice",
				"items",
				code,
				code,
				code,
				qty,
				"Nos",
				"Nos",
				1,
				qty,
				rate,
				amount,
				rate,
				amount,
				rate,
				amount,
				rate,
				amount,
				rate,
				rate,
				invoice["_income_account"],
			]
		)
	return rows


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
