<script setup lang="ts">
import {onMounted, onBeforeUnmount, useTemplateRef} from 'vue'
import Sortable from 'sortablejs';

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
			// Read the result BEFORE undoing the DOM move

			// Set-up payload
			const payload = {
				cardId: item.dataset.id,
				toColumnId: to.dataset.columnId,
				fromColumnId: from.dataset.columnId,
				prevId: item.previousElementSibling,
				nextId: item.nextElementSibling,
				oldIndex: oldIndex,
				newIndex: newIndex,
			}

			// Undo Sortable's move; Vue will re-render from the store
			// const from_children = oldIndex === undefined ? null : from.children[oldIndex];
			// to.removeChild(item)
			// from.insertBefore(item, from_children)

			console.log("PAYLOAD: ", payload);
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