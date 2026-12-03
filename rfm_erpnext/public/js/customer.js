const RFM_COLORS = {
	"Champions": "green",
	"Loyal Customers": "blue",
	"Potential Loyalists": "cyan",
	"New Customers": "purple",
	"At Risk": "orange",
	"Cannot Lose Them": "red",
	"Hibernating": "gray",
	"Lost": "gray",
};

frappe.ui.form.on("Customer", {
	refresh(frm) {
		if (frm.is_new()) return;
		frappe.call({
			method: "rfm_erpnext.api.get_customer_summary",
			args: { customer: frm.doc.name },
			callback({ message: summary }) {
				if (summary) rfm_show(frm, summary);
			},
		});
	},
});

function rfm_show(frm, s) {
	const e = frappe.utils.escape_html;
	frm.dashboard.add_indicator(__("RFM: {0}", [__(s.segment)]), RFM_COLORS[s.segment] || "blue");
	rfm_banner(frm, rfm_panel(s, e));
	const group = __("RFM");
	frm.add_custom_button(
		s.open_todo ? __("Open Follow-up") : __("Create Follow-up"),
		() => rfm_follow_up(frm, s),
		group
	);
	frm.add_custom_button(__("RFM Workspace"), () => frappe.set_route("rfm-workspace"), group);
}

function rfm_banner(frm, html) {
	const tabs = $(frm.wrapper).find(".form-tabs-list").first();
	$(frm.wrapper).find(".rfm-banner").remove();
	$(`<div class="rfm-banner" style="padding: 4px 16px; border-bottom: 1px solid var(--border-color)">${html}</div>`).insertBefore(tabs);
}

function rfm_panel(s, e) {
	const scores = s.is_lapsed ? __("no sale in the window") : `R${s.r_score} F${s.f_score} M${s.m_score}`;
	const moved = s.previous_segment && s.previous_segment !== s.segment ? ` ${e(__("from"))} ${e(s.previous_segment)}` : "";
	const facts = [
		[__("Segment"), `<b>${e(s.segment)}</b>${moved}`],
		[__("Scores"), e(scores)],
		[__("Movement"), e((s.movement || "").replace("_", " "))],
		[__("Last order"), s.is_lapsed ? "-" : e(__("{0} days ago", [s.recency_days]))],
		[__("Orders"), e(s.frequency)],
		[__("Spend"), format_currency(s.monetary)],
	];
	const cells = facts
		.map(([label, value]) => `<div class="col-sm-2 col-xs-6"><div class="text-muted small">${e(label)}</div><div>${value}</div></div>`)
		.join("");
	return `<div class="row" style="padding: 8px 0">${cells}</div>
		<div style="padding: 4px 0 8px"><span class="text-muted">${e(__("Recommended"))}:</span> ${e(s.action)}</div>`;
}

function rfm_follow_up(frm, s) {
	if (s.open_todo) return frappe.set_route("Form", "ToDo", s.open_todo);
	frappe.call({
		method: "rfm_erpnext.api.create_follow_up",
		args: { customer: frm.doc.name },
		freeze: true,
		callback({ message: r }) {
			frappe.show_alert({ message: __("Follow-up created"), indicator: "green" });
			frappe.set_route("Form", "ToDo", r.todo);
		},
	});
}
