import assert from "node:assert/strict";
import { test } from "node:test";

import {
	atRiskRevenueShare,
	heatmapRows,
	movementCount,
	sankeyRows,
	segmentColor,
	segmentOrder,
} from "../../rfm_intelligence/page/rfm_workspace/rfm_data.js";

test("heatmapRows fills the whole grid, with zero for empty cells", () => {
	const rows = heatmapRows([{ recency: 5, frequency: 5, customers: 12, monetary: 900 }]);
	assert.equal(rows.length, 25);
	assert.deepEqual(rows.find((r) => r.recency === "R5" && r.frequency === "F5"), {
		recency: "R5",
		frequency: "F5",
		customers: 12,
		monetary: 900,
	});
	assert.equal(rows.find((r) => r.recency === "R1" && r.frequency === "F1").customers, 0);
});

test("heatmapRows lists recency from best to worst so the best row is on top", () => {
	const recency = [...new Set(heatmapRows([]).map((r) => r.recency))];
	assert.deepEqual(recency, ["R5", "R4", "R3", "R2", "R1"]);
});

test("heatmapRows supports a different number of score levels", () => {
	assert.equal(heatmapRows([], 3).length, 9);
});

test("sankeyRows keeps both sides apart, so an unchanged segment is not a loop", () => {
	const rows = sankeyRows([
		{ from_segment: "Champions", to_segment: "Champions", customers: 8 },
		{ from_segment: "Champions", to_segment: "At Risk", customers: 2 },
	]);
	assert.deepEqual(rows[0], { source: "Before: Champions", target: "Now: Champions", value: 8 });
	assert.ok(rows.every((row) => row.source !== row.target));
});

test("sankeyRows ignores empty flows", () => {
	assert.deepEqual(sankeyRows([{ from_segment: "A", to_segment: "B", customers: 0 }]), []);
});

test("known segments keep a fixed colour and unknown ones still get one", () => {
	assert.notEqual(segmentColor("Champions"), segmentColor("At Risk"));
	assert.equal(segmentColor("Champions"), segmentColor("Champions"));
	assert.ok(segmentColor("Some Custom Segment"));
});

test("segmentOrder puts healthy segments first and lost last, with custom ones in between", () => {
	const order = segmentOrder(["Lost", "Custom", "At Risk", "Champions"]);
	assert.deepEqual(order, ["Champions", "At Risk", "Custom", "Lost"]);
});

test("atRiskRevenueShare adds the shares of the segments that need a call", () => {
	const segments = [
		{ segment: "Champions", revenue_share: 50 },
		{ segment: "At Risk", revenue_share: 20.5 },
		{ segment: "Cannot Lose Them", revenue_share: 10 },
	];
	assert.equal(atRiskRevenueShare(segments), 30.5);
	assert.equal(atRiskRevenueShare([]), 0);
});

test("movementCount reads one movement and treats a missing one as zero", () => {
	const movements = [{ movement: "slipped", customers: 15 }];
	assert.equal(movementCount(movements, "slipped"), 15);
	assert.equal(movementCount(movements, "upgraded"), 0);
});
