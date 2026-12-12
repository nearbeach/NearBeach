<script setup lang="ts">
import KanbanCard from "@/components/kanban_board/kanban_level/kanban_cell/kanban_card/KanbanCard.vue";
import {computed} from "vue";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";
import type {DragAndDropInterface} from "@/utils/interfaces/drag_and_drop/DragAndDropInterface.ts";
import {useErrorStore} from "@/stores/error/error.ts";

// Define props
const props = defineProps({
	columnId: {
		type: Number,
		required: true,
	},
	levelId: {
		type: Number,
		required: true,
	},
});

// Define stores
const errorStore = useErrorStore();
const objectStore = useObjectStore();

// Define computed
const getCellCards = computed<KanbanCardInterface[]>(() => {
	return objectStore.kanban_card.filter((row) => {
		return row.kanban_column.id === props.columnId && row.kanban_level.id === props.levelId;
	}).sort((a, b) => a.sort_number - b.sort_number);
});

// Define functions
function cardMoved(event: DragAndDropInterface) {
	console.log("Card moved", event);

	// Get variables
	const kanban_column = objectStore.getKanbanColumn(event.destination.column_id ?? 0);
	const kanban_level = objectStore.getKanbanLevel(event.destination.level_id ?? 0);

	// Return error if column or level data is not found
	if (kanban_column === null || kanban_level === null) {
		errorStore.setError("Kanban Column or Level not found");
		errorStore.showErrorModal = true;
		return;
	}

	// Update store
	const partial : Partial<KanbanCardInterface> = {
		id: event.object_id,
		kanban_column: kanban_column,
		kanban_level: kanban_level,
	}

	// Apply update
	objectStore.updateKanbanCard(partial);
}
</script>

<template>
	<DragAndDrop
		class="kanban-cell"
		ghostClass="ghost"
		group="kanban-cell"
		:animation="150"
		:id="`kanban_cell_${levelId}_${columnId}`"
		:data-column="columnId"
		:data-level="levelId"
		:revert-dom="true"
		@moved="cardMoved"
	>
		<KanbanCard v-for="(card, index) in getCellCards"
					:card="card"
					:index="index"
					:key="card.id"
		/>
	</DragAndDrop>
</template>

<style scoped>
.kanban-cell {
	min-width: calc(400px + 1.5rem);
	max-width: calc(400px + 1.5rem);
	min-height: 80px;
	height: 100%;
	margin: 0.125rem 0;
	background-color: hotpink;
}

</style>