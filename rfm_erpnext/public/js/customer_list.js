const RFM_INDICATOR = {
	"Champions": "green",
	"Loyal Customers": "blue",
	"Potential Loyalists": "cyan",
	"New Customers": "purple",
	"At Risk": "orange",
	"Cannot Lose Them": "red",
	"Hibernating": "gray",
	"Lost": "darkgray",
};

const existing = frappe.listview_settings["Customer"] || {};

frappe.listview_settings["Customer"] = {
	...existing,
	add_fields: [...(existing.add_fields || []), "rfm_segment", "rfm_code"],
	get_indicator(doc) {
		const inherited = existing.get_indicator && existing.get_indicator(doc);
		if (inherited) return inherited;
		if (!doc.rfm_segment) return;
		return [__(doc.rfm_segment), RFM_INDICATOR[doc.rfm_segment] || "blue", `rfm_segment,=,${doc.rfm_segment}`];
	},
	onload(listview) {
		existing.onload && existing.onload(listview);
		listview.page.add_action_item(__("Create RFM Follow-ups"), () => {
			const customers = listview.get_checked_items(true);
			frappe.call({
				method: "rfm_erpnext.api.create_follow_ups",
				args: { customers },
				freeze: true,
				callback({ message: r }) {
					frappe.show_alert({
						message: __("{0} created, {1} already open, {2} without RFM data", [r.created, r.existing, r.skipped]),
						indicator: r.created ? "green" : "orange",
					});
				},
			});
		});
	},
};
