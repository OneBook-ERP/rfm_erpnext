<script setup>
import { segmentColor } from "./rfm_data.js";

defineProps({
	rows: { type: Array, required: true },
	selected: { type: String, default: "" },
	format: { type: Function, required: true },
});
const emit = defineEmits(["select"]);

const tint = (segment) => `color-mix(in srgb, ${segmentColor(segment)} 20%, white)`;
</script>

<template>
	<section class="rounded-lg border p-4">
		<h3 class="text-base font-medium text-ink-gray-8">RFM grid</h3>
		<p class="mb-3 text-sm text-ink-gray-5">
			Each cell is a recency and frequency score pair, named by its most common segment. Click a cell to filter the table.
		</p>
		<div class="grid grid-cols-[2.5rem_repeat(5,minmax(0,1fr))] gap-1.5">
			<template v-for="row in rows" :key="row.recency">
				<div class="flex items-center justify-end pr-1 text-xs text-ink-gray-5">R{{ row.recency }}</div>
				<button
					v-for="cell in row.cells"
					:key="cell.frequency"
					:disabled="!cell.customers"
					class="flex min-h-20 flex-col justify-between rounded-md border p-2 text-left transition enabled:hover:shadow-sm"
					:class="{ 'ring-2 ring-ink-gray-8': cell.segment && cell.segment === selected, 'border-dashed': !cell.customers }"
					:style="cell.customers ? { background: tint(cell.segment), borderColor: segmentColor(cell.segment) } : {}"
					@click="emit('select', cell.segment)"
				>
					<template v-if="cell.customers">
						<span class="text-xs font-medium leading-tight text-ink-gray-8">{{ cell.segment }}</span>
						<span>
							<span class="block text-lg font-semibold leading-none text-ink-gray-9">{{ cell.customers }}</span>
							<span class="text-xs text-ink-gray-6">{{ format(cell.monetary) }}</span>
						</span>
					</template>
					<span v-else class="m-auto text-xs text-ink-gray-4">-</span>
				</button>
			</template>
			<div />
			<div v-for="frequency in 5" :key="frequency" class="text-center text-xs text-ink-gray-5">F{{ frequency }}</div>
		</div>
	</section>
</template>
