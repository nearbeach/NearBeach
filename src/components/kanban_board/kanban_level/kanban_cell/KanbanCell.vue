<script setup lang="ts">
import KanbanCard from "@/components/kanban_board/kanban_level/kanban_cell/kanban_card/KanbanCard.vue";
import {nextTick, onMounted, ref} from "vue";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import DragAndDrop from "@/components/dashboard/dashboard_page/drag_and_drop/DragAndDrop.vue";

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
const objectStore = useObjectStore();

// Define refs
const model = ref<KanbanCardInterface[]>([]);

// Define computed
// const getCellCards = computed<KanbanCardInterface[]>(() => {
// 	return objectStore.kanban_card.filter((row) => {
// 		return row.kanban_column.id === props.columnId && row.kanban_level.id === props.levelId;
// 	});
// });

// Define onMounted
onMounted(() => {
	model.value = objectStore.kanban_card.filter((row) => {
		return row.kanban_column.id === props.columnId && row.kanban_level.id === props.levelId;
	});
})
</script>

<template>
	<DragAndDrop
		class="kanban-cell"
		group="people"
		ghostClass="ghost"
		:animation="150"
		:id="`kanban_cell_${levelId}_${columnId}`"
		:data-column="columnId"
		:data-level="levelId"
		v-model="model"
	>
		<KanbanCard v-for="(card, index) in model"
					:card="card"
					:index="index"
					:key="card.id"
					:data-card="card.id"
		/>
	</DragAndDrop>
</template>

<style scoped>
.kanban-cell {
	min-width: calc(400px + 1.5rem);
	max-width: calc(400px + 1.5rem);
	min-height: 80px;
	margin: 0.125rem 0;
}

</style>