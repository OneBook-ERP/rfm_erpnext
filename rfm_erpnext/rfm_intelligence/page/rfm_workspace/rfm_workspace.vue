<script setup>
import { computed, onMounted, ref, watch } from "vue";
import { Badge, Button, FormControl } from "frappe-ui";
import { BarChart, DonutChart, HeatmapChart, NumberCard } from "frappe-ui/charts";

import RfmGrid from "./RfmGrid.vue";
import {
	atRiskRevenueShare,
	gridRows,
	heatmapRows,
	movementCount,
	segmentColor,
	segmentOrder,
	transitionRows,
} from "./rfm_data.js";

const emit = defineEmits(["title", "actions"]);

const frappe = window.frappe;
const api = (method, args = {}) => frappe.xcall(`rfm_erpnext.api.${method}`, args);

const PAGE_SIZE = 15;

const profiles = ref([]);
const profile = ref("");
const overview = ref(null);
const matrix = ref([]);
const migration = ref({ movements: [], transitions: [] });
const customers = ref({ rows: [], total: 0 });
const loading = ref(true);
const message = ref("");
const running = ref(false);

const filters = ref({ segment: "", movement: "", territory: "", customer_group: "" });
const page = ref(0);

const segments = computed(() => {
	const rows = overview.value?.segments ?? [];
	return segmentOrder(rows.map((row) => row.segment)).map((name) => rows.find((row) => row.segment === name));
});
const donut = computed(() => segments.value.map((s) => ({ segment: s.segment, customers: s.customers })));
const revenue = computed(() => segments.value.map((s) => ({ segment: s.segment, revenue: s.monetary })));
const colors = computed(() => Object.fromEntries(segments.value.map((s) => [s.segment, segmentColor(s.segment)])));
const grid = computed(() => gridRows(matrix.value));
const heatmap = computed(() => heatmapRows(matrix.value));
const transitions = computed(() => transitionRows(migration.value.transitions));
const slipped = computed(() => movementCount(migration.value.movements, "slipped"));
const upgraded = computed(() => movementCount(migration.value.movements, "upgraded"));
const atRisk = computed(() => atRiskRevenueShare(segments.value));
const pages = computed(() => Math.max(1, Math.ceil(customers.value.total / PAGE_SIZE)));
const currentProfile = computed(() => profiles.value.find((p) => p.name === profile.value));
const hasRun = computed(() => Boolean(currentProfile.value?.latest_run));

const segmentOptions = computed(() => [
	{ label: "All segments", value: "" },
	...segments.value.map((s) => ({ label: s.segment, value: s.segment })),
]);
const movementOptions = [
	{ label: "Any movement", value: "" },
	{ label: "Upgraded", value: "upgraded" },
	{ label: "Slipped", value: "slipped" },
	{ label: "Unchanged", value: "unchanged" },
	{ label: "New entry", value: "new_entry" },
];

const money = (value) =>
	new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 }).format(value || 0);
const full = (value) => new Intl.NumberFormat().format(Math.round(value || 0));

async function loadProfiles() {
	profiles.value = await api("get_profiles");
	profile.value = profiles.value[0]?.name ?? "";
}

async function loadAnalytics() {
	if (!profile.value || !hasRun.value) {
		overview.value = null;
		loading.value = false;
		return;
	}
	loading.value = true;
	const args = { profile: profile.value };
	[overview.value, matrix.value, migration.value] = await Promise.all([
		api("get_overview", args),
		api("get_matrix", args).then((result) => result.cells),
		api("get_migration", args),
	]);
	await loadCustomers();
	loading.value = false;
}

async function loadCustomers() {
	customers.value = await api("get_customers", {
		profile: profile.value,
		...filters.value,
		limit: PAGE_SIZE,
		offset: page.value * PAGE_SIZE,
	});
}

function selectSegment(segment) {
	filters.value.segment = filters.value.segment === segment ? "" : segment;
}

async function runNow() {
	running.value = true;
	message.value = "";
	try {
		await api("run_now", { profile: profile.value });
		message.value = "Run queued. Refresh in a minute to see the new results.";
	} catch (error) {
		message.value = error?.message || "Could not start the run.";
	} finally {
		running.value = false;
	}
}

watch(profile, () => {
	page.value = 0;
	filters.value = { segment: "", movement: "", territory: "", customer_group: "" };
	loadAnalytics();
});
watch(
	filters,
	() => {
		page.value = 0;
		if (overview.value) loadCustomers();
	},
	{ deep: true }
);
watch(page, () => overview.value && loadCustomers());

onMounted(async () => {
	emit("title", "RFM Workspace");
	emit("actions", []);
	await loadProfiles();
	if (!profile.value) loading.value = false;
});
</script>

<template>
	<div class="h-full overflow-y-auto">
		<div class="mx-auto flex max-w-7xl flex-col gap-6 p-6 text-ink-gray-8">
		<div class="flex flex-wrap items-end justify-between gap-4">
			<div>
				<h1 class="text-2xl font-semibold text-ink-gray-9">RFM Intelligence</h1>
				<p v-if="overview" class="mt-1 text-sm text-ink-gray-6">
					Run {{ overview.run }} as of {{ currentProfile?.as_of_date }}
					· {{ full(overview.customers) }} customers
				</p>
			</div>
			<div class="flex items-end gap-3">
				<FormControl
					v-if="profiles.length"
					v-model="profile"
					type="select"
					label="Profile"
					:options="profiles.map((p) => ({ label: p.name, value: p.name }))"
					class="w-56"
				/>
				<Button variant="subtle" :loading="running" :disabled="!profile" @click="runNow">Run now</Button>
			</div>
		</div>

		<p v-if="message" class="rounded-md bg-surface-gray-2 px-3 py-2 text-sm">{{ message }}</p>

		<div v-if="!loading && !profiles.length" class="rounded-lg border p-10 text-center text-ink-gray-6">
			No RFM profile yet. Create one under RFM Profile to start.
		</div>
		<div v-else-if="!loading && !hasRun" class="rounded-lg border p-10 text-center text-ink-gray-6">
			This profile has not run yet. Press Run now.
		</div>
		<div v-else-if="loading" class="p-10 text-center text-ink-gray-5">Loading…</div>

		<template v-else-if="overview">
			<div class="grid grid-cols-2 gap-4 lg:grid-cols-4">
				<NumberCard title="Customers" :value="overview.customers" />
				<NumberCard title="Revenue in window" :value="overview.monetary" :format="money" />
				<NumberCard title="Revenue in At Risk and Cannot Lose Them" :value="atRisk" :format="(v) => `${v}%`" />
				<NumberCard title="Slipped / upgraded" :value="slipped" :format="(v) => `${v} / ${upgraded}`" />
			</div>

			<div class="grid gap-4 lg:grid-cols-2">
				<div class="h-80">
					<DonutChart
						title="Customers by segment"
						:data="donut"
						category="segment"
						value="customers"
						:colors="colors"
						center-label="Customers"
						order="rows"
					/>
				</div>
				<div class="h-80">
					<BarChart
						title="Revenue by segment"
						:data="revenue"
						x="segment"
						y="revenue"
						:y-axis="{ format: money }"
					/>
				</div>
			</div>

			<RfmGrid :rows="grid" :selected="filters.segment" :format="money" @select="selectSegment" />

			<div class="grid gap-4 lg:grid-cols-2">
				<div class="h-96">
					<HeatmapChart
						title="Recency by frequency"
						subtitle="Customers per score pair. Top right is best."
						:data="heatmap"
						x="frequency"
						y="recency"
						value="customers"
						show-data-labels
					/>
				</div>
				<div class="h-96">
					<HeatmapChart
						v-if="transitions.length"
						title="Segment migration"
						subtitle="Rows: segment at the previous run. Columns: segment now. The diagonal did not move."
						:data="transitions"
						x="now"
						y="before"
						value="customers"
						show-data-labels
					/>
					<div v-else class="flex h-full flex-col items-center justify-center rounded-lg border text-center text-sm text-ink-gray-5">
						<span class="font-medium text-ink-gray-7">Segment migration</span>
						Needs two runs on different dates.
					</div>
				</div>
			</div>

			<section class="rounded-lg border">
				<div class="flex flex-wrap items-center gap-2 border-b p-3">
					<button
						v-for="s in segments"
						:key="s.segment"
						class="rounded-full border px-3 py-1 text-sm transition"
						:class="filters.segment === s.segment ? 'bg-surface-gray-7 text-ink-white' : 'hover:bg-surface-gray-2'"
						@click="selectSegment(s.segment)"
					>
						<span class="mr-1.5 inline-block size-2 rounded-full" :style="{ background: segmentColor(s.segment) }" />
						{{ s.segment }} · {{ s.customers }}
					</button>
					<div class="ml-auto w-44">
						<FormControl v-model="filters.movement" type="select" :options="movementOptions" />
					</div>
				</div>
				<table class="w-full text-left text-sm">
					<thead class="text-ink-gray-6">
						<tr>
							<th class="px-4 py-2 font-normal">Customer</th>
							<th class="px-4 py-2 font-normal">Segment</th>
							<th class="px-4 py-2 font-normal">Was</th>
							<th class="px-4 py-2 text-right font-normal">RFM</th>
							<th class="px-4 py-2 text-right font-normal">Last order</th>
							<th class="px-4 py-2 text-right font-normal">Orders</th>
							<th class="px-4 py-2 text-right font-normal">Spend</th>
						</tr>
					</thead>
					<tbody>
						<tr v-for="row in customers.rows" :key="row.entity" class="border-t">
							<td class="px-4 py-2">
								<a :href="`/desk/customer/${encodeURIComponent(row.entity)}`" class="font-medium hover:underline">{{ row.entity }}</a>
							</td>
							<td class="px-4 py-2">
								<span class="mr-1.5 inline-block size-2 rounded-full" :style="{ background: segmentColor(row.segment) }" />{{ row.segment }}
							</td>
							<td class="px-4 py-2 text-ink-gray-6">
								{{ row.previous_segment || "—" }}
								<Badge v-if="row.movement === 'slipped'" theme="red" label="slipped" />
								<Badge v-else-if="row.movement === 'upgraded'" theme="green" label="upgraded" />
							</td>
							<td class="px-4 py-2 text-right tabular-nums">{{ row.is_lapsed ? "—" : row.rfm_code }}</td>
							<td class="px-4 py-2 text-right tabular-nums">{{ row.is_lapsed ? "—" : `${row.recency_days} d` }}</td>
							<td class="px-4 py-2 text-right tabular-nums">{{ row.frequency }}</td>
							<td class="px-4 py-2 text-right tabular-nums">{{ full(row.monetary) }}</td>
						</tr>
						<tr v-if="!customers.rows.length">
							<td colspan="7" class="px-4 py-8 text-center text-ink-gray-5">No customers match.</td>
						</tr>
					</tbody>
				</table>
				<div class="flex items-center justify-between border-t p-3 text-sm text-ink-gray-6">
					<span>{{ full(customers.total) }} customers</span>
					<div class="flex items-center gap-2">
						<Button variant="subtle" :disabled="page === 0" @click="page--">Previous</Button>
						<span>Page {{ page + 1 }} of {{ pages }}</span>
						<Button variant="subtle" :disabled="page + 1 >= pages" @click="page++">Next</Button>
					</div>
				</div>
			</section>
		</template>
		</div>
	</div>
</template>
