// Shapes API results for the charts. Pure functions, no Vue and no desk.

const SEGMENT_ORDER = [
	"Champions",
	"Loyal Customers",
	"Potential Loyalists",
	"New Customers",
	"At Risk",
	"Cannot Lose Them",
	"Hibernating",
	"Lost",
];

const SEGMENT_COLORS = {
	Champions: "#2f9e6a",
	"Loyal Customers": "#3b82f6",
	"Potential Loyalists": "#06b6d4",
	"New Customers": "#8b5cf6",
	"At Risk": "#f59e0b",
	"Cannot Lose Them": "#ef4444",
	Hibernating: "#94a3b8",
	Lost: "#475569",
};

const CUSTOM_COLORS = ["#ec4899", "#14b8a6", "#a855f7", "#84cc16", "#f97316"];
const NEEDS_A_CALL = ["At Risk", "Cannot Lose Them"];

export function segmentColor(segment) {
	if (SEGMENT_COLORS[segment]) return SEGMENT_COLORS[segment];
	const hash = [...segment].reduce((total, char) => total + char.charCodeAt(0), 0);
	return CUSTOM_COLORS[hash % CUSTOM_COLORS.length];
}

export function segmentOrder(segments) {
	const lost = SEGMENT_ORDER.indexOf("Lost");
	const rank = (name) => (SEGMENT_ORDER.includes(name) ? SEGMENT_ORDER.indexOf(name) : lost - 0.5);
	return [...segments].sort((a, b) => rank(a) - rank(b));
}

/** The RFM grid: one row per recency, best on top, each with a cell per frequency. */
export function gridRows(cells, levels = 5) {
	const found = new Map(cells.map((cell) => [`${cell.recency}-${cell.frequency}`, cell]));
	return Array.from({ length: levels }, (_, index) => {
		const recency = levels - index;
		return {
			recency,
			cells: Array.from({ length: levels }, (_, column) => {
				const frequency = column + 1;
				const cell = found.get(`${recency}-${frequency}`);
				return {
					recency,
					frequency,
					customers: cell?.customers ?? 0,
					monetary: cell?.monetary ?? 0,
					segment: cell?.segment ?? null,
				};
			}),
		};
	});
}

/** One row per cell of the recency by frequency grid, best recency on top, empty cells as zero. */
export function heatmapRows(cells, levels = 5) {
	const found = new Map(cells.map((cell) => [`${cell.recency}-${cell.frequency}`, cell]));
	const rows = [];
	for (let recency = levels; recency >= 1; recency--) {
		for (let frequency = 1; frequency <= levels; frequency++) {
			const cell = found.get(`${recency}-${frequency}`);
			rows.push({
				recency: `R${recency}`,
				frequency: `F${frequency}`,
				customers: cell?.customers ?? 0,
				monetary: cell?.monetary ?? 0,
			});
		}
	}
	return rows;
}

/** One row per pair of previous and current segment, healthy segments first, empty pairs as zero. */
export function transitionRows(transitions) {
	const names = segmentOrder([...new Set(transitions.flatMap((t) => [t.from_segment, t.to_segment]))]);
	const found = new Map(transitions.map((t) => [`${t.from_segment}|${t.to_segment}`, t.customers]));
	return names.flatMap((before) =>
		names.map((now) => ({ before, now, customers: found.get(`${before}|${now}`) ?? 0 }))
	);
}

export function atRiskRevenueShare(segments) {
	const share = segments
		.filter((row) => NEEDS_A_CALL.includes(row.segment))
		.reduce((total, row) => total + row.revenue_share, 0);
	return Math.round(share * 100) / 100;
}

export function movementCount(movements, movement) {
	return movements.find((row) => row.movement === movement)?.customers ?? 0;
}
