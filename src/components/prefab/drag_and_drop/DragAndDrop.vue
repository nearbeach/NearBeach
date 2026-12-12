<script setup lang="ts">
import {onMounted, onBeforeUnmount, useTemplateRef, watch, type PropType} from 'vue'
import Sortable from 'sortablejs';
import type {DragAndDropInterface} from "@/utils/interfaces/drag_and_drop/DragAndDropInterface.ts";
import type {SourceInterface} from "@/utils/interfaces/drag_and_drop/SourceInterface.ts";

// Define props
const props = defineProps({
	options: {
		type: Object as PropType<Sortable.Options>,
		default: () => ({})
	},
	group: {
		type: String,
		default: 'kanban'
	},
});

// Define emits
const emit = defineEmits(['moved'])

// Define data
let sortable: Sortable | null = null

// Define template refs
const sortZone = useTemplateRef<HTMLElement>('sort-zone')

// Let the parent lock and unlock dragging after the zone was created
watch(() => props.options.disabled, (value) => sortable?.option("disabled", value ?? false));

// Define on mount
onMounted(() => {
	if (!sortZone.value) {
		return;
	}

	sortable = Sortable.create(sortZone.value, {
		group: props.group,
		animation: 150,
		draggable: '[data-id]', // ignore non-card children
		emptyInsertThreshold: 24, // makes empty columns easier to drop into
		...props.options,
		onEnd({item, from, to, oldIndex, newIndex, oldDraggableIndex, newDraggableIndex}) {
			// Dropped back in the same place, nothing to do
			if (from === to && oldIndex === newIndex) {
				return;
			}

			// Remove the element in the to
			to.removeChild(item);

			const same_cell: boolean = from.dataset.column === to.dataset.column && from.dataset.level === to.dataset.level;

			const source: SourceInterface = {
				column_id: parseInt(from.dataset.column ?? "0"),
				index: oldDraggableIndex ?? oldIndex ?? 0,
				level_id: parseInt(from.dataset.level ?? "0"),
			}

			const destination: SourceInterface = {
				column_id: parseInt(to.dataset.column ?? "0"),
				index: newDraggableIndex ?? newIndex ?? 0,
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
	<div ref="sort-zone" class="sort-zone">
		<slot/>
	</div>
</template>

<style scoped>
:where(.sort-zone) {
	min-height: 3rem;
}
</style>