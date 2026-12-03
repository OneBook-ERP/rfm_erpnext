"""Fields this app adds to standard doctypes."""

from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

CUSTOMER_FIELDS = {
	"Customer": [
		{
			"fieldname": "rfm_section",
			"fieldtype": "Section Break",
			"label": "RFM",
			"insert_after": "tax_category",
			"collapsible": 1,
		},
		{
			"fieldname": "rfm_segment",
			"fieldtype": "Data",
			"label": "RFM Segment",
			"read_only": 1,
			"in_list_view": 1,
			"in_standard_filter": 1,
			"search_index": 1,
			"no_copy": 1,
			"insert_after": "rfm_section",
		},
		{
			"fieldname": "rfm_code",
			"fieldtype": "Data",
			"label": "RFM Code",
			"read_only": 1,
			"no_copy": 1,
			"insert_after": "rfm_segment",
		},
	]
}


def ensure_customer_fields():
	create_custom_fields(CUSTOMER_FIELDS, ignore_validate=True)


def after_install():
	ensure_customer_fields()
