<script setup lang="ts">
import {onMounted, onBeforeUnmount, useTemplateRef} from 'vue'
import Sortable from 'sortablejs';
import type {DragAndDropInterface} from "@/utils/interfaces/drag_and_drop/DragAndDropInterface.ts";
import type {SourceInterface} from "@/utils/interfaces/drag_and_drop/SourceInterface.ts";

// Define props
const props = defineProps({
	options: {
		type: Object,
		default: () => ({})
	},
});

// Define emits
const emit = defineEmits(['moved'])

// Define data
let sortable: Sortable | null = null

// Define template refs
const sortZone = useTemplateRef<HTMLElement>('sort-zone')

// Define on mount
onMounted(() => {
	// Type checks
	if (typeof sortZone.value === null || sortZone.value === undefined) {
		// Nothing to do
		return;
	}

	sortable = Sortable.create(<HTMLElement>sortZone.value, {
		animation: 150,
		draggable: '[data-id]', // ignore non-card children
		...props.options,
		onEnd({item, from, to, oldIndex, newIndex}) {
			// Calculate some variables
			const same_cell: boolean = from.dataset.column === to.dataset.column && from.dataset.level === to.dataset.level;

			const source: SourceInterface = {
				column_id: parseInt(from.dataset.column ?? "0"),
				index: oldIndex ?? 0,
				level_id: parseInt(from.dataset.level ?? "0"),
			}

			const destination: SourceInterface = {
				column_id: parseInt(to.dataset.column ?? "0"),
				index: newIndex ?? 0,
				level_id: parseInt(to.dataset.level ?? "0"),
			}

			// Set up the payload
			const payload: DragAndDropInterface = {
				destination: destination,
				same_cell: same_cell,
				source: source,
				object_id: parseInt(item.dataset.id ?? "0"),
			}

			emit('moved', payload);
		},
	})
})

// Define on before unmount
onBeforeUnmount(() => sortable?.destroy());
</script>

<template>
	<div ref="sort-zone">
		<slot/>
	</div>
</template>

<style scoped>

</style>