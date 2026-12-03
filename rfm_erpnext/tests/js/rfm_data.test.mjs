import assert from "node:assert/strict";
import { test } from "node:test";

import {
	atRiskRevenueShare,
	gridRows,
	heatmapRows,
	movementCount,
	segmentColor,
	segmentOrder,
	transitionRows,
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

test("transitionRows makes a full grid of previous by current segment, zero for empty pairs", () => {
	const rows = transitionRows([
		{ from_segment: "Champions", to_segment: "Champions", customers: 8 },
		{ from_segment: "Champions", to_segment: "At Risk", customers: 2 },
		{ from_segment: "At Risk", to_segment: "Lost", customers: 3 },
	]);
	assert.equal(rows.length, 9);
	assert.equal(rows.find((r) => r.before === "Champions" && r.now === "At Risk").customers, 2);
	assert.equal(rows.find((r) => r.before === "Lost" && r.now === "Champions").customers, 0);
});

test("transitionRows lists healthy segments first on both axes", () => {
	const rows = transitionRows([{ from_segment: "Lost", to_segment: "Champions", customers: 1 }]);
	assert.deepEqual([...new Set(rows.map((r) => r.before))], ["Champions", "Lost"]);
	assert.deepEqual([...new Set(rows.map((r) => r.now))], ["Champions", "Lost"]);
});

test("transitionRows is empty without any transition", () => {
	assert.deepEqual(transitionRows([]), []);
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

test("gridRows lists recency from best to worst and frequency from low to high", () => {
	const rows = gridRows([]);
	assert.deepEqual(rows.map((row) => row.recency), [5, 4, 3, 2, 1]);
	assert.deepEqual(rows[0].cells.map((cell) => cell.frequency), [1, 2, 3, 4, 5]);
});

test("gridRows fills empty cells with zero and no segment", () => {
	const empty = gridRows([])[2].cells[3];
	assert.deepEqual(
		{ customers: empty.customers, monetary: empty.monetary, segment: empty.segment },
		{ customers: 0, monetary: 0, segment: null }
	);
});

test("gridRows puts a cell at its recency row and frequency column", () => {
	const rows = gridRows([{ recency: 2, frequency: 4, customers: 13, monetary: 900, segment: "Loyal Customers" }]);
	const cell = rows.find((row) => row.recency === 2).cells.find((c) => c.frequency === 4);
	assert.equal(cell.customers, 13);
	assert.equal(cell.segment, "Loyal Customers");
});
