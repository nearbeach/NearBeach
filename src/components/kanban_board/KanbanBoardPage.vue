<script setup lang="ts">
import {onMounted, ref} from "vue";
import {useRouter} from "vue-router";
import {loadObjectData} from "@/composables/loadObjectData.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import KanbanLevel from "@/components/kanban_board/kanban_level/KanbanLevel.vue";
import {WlkDropDown, WlkDropDownItem, WlkDropDownSeparator} from "whelk-ui";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useKanbanCardStore} from "@/stores/kanban_card/kanban_card.ts";
import NewKanbanCard from "@/components/kanban_board/new_kanban_card/NewKanbanCard.vue";
import EditKanbanCard from "@/components/kanban_board/edit_kanban_card/EditKanbanCard.vue";

// Define router
const router = useRouter();

// Define stores
const errorStore = useErrorStore();
const kanbanCardStore = useKanbanCardStore();
const objectStore = useObjectStore();

// Define refs
const dropdownModel = ref(false);
const showNewKanbanCardModal = ref(false);

// Define functions
async function editBoard() {
	dropdownModel.value = false;
	await router.push({name: "EditKanbanBoard", params: {id: objectStore.id}});
}

function calculateColumnCount(column_id: number): number {
    if (objectStore.kanban_card === undefined || objectStore.kanban_card === null) {
        return 0;
    }

    return objectStore.kanban_card.filter((row: KanbanCardInterface) => {
        return row.kanban_column.id === column_id;
    }).length;
}

function newCard() {
	// Get the default kanban column and level
	const kanban_column: KanbanColumnLevelInterface | undefined = objectStore.kanban_column?.[0];
	const kanban_level: KanbanColumnLevelInterface | undefined = objectStore.kanban_level?.[0];

	// Escape conditions
	if (kanban_column === undefined || kanban_level === undefined) {
		// Show the error
		errorStore.setError("Kanban Column or Level not found");
		errorStore.showErrorModal = true;
		return;
	}

	// Reset the kanban card store
	kanbanCardStore.resetKanbanCard();

	// Apply the defaults
	kanbanCardStore.$patch({
		kanban_column: kanban_column.id,
		kanban_level: kanban_level.id,
	});

	// Close the menu
	dropdownModel.value = false;

	// Bring up modal
	showNewKanbanCardModal.value = true;
}

// On Mounted get data
onMounted(async () => {
    await loadObjectData();

	// Load permissions
	objectStore.applyPermissions();
});
</script>

<template>
    <div class="kanban-board-page">
        <h1 id="main-title">{{ objectStore.title }}</h1>
		<WlkDropDown
			class="kanban-menu"
			v-model="dropdownModel"
		>
			<template #button>Kanban Menu</template>
			<template #drop-down-items>
				<WlkDropDownItem @click="newCard">Add New Card</WlkDropDownItem>
				<WlkDropDownItem>Add New Object Link</WlkDropDownItem>
				<WlkDropDownSeparator />
				<WlkDropDownItem @click="editBoard">Edit Kanban Board</WlkDropDownItem>
			</template>
		</WlkDropDown>
		<div class="kanban-board">
			<div class="header-row">
				<div v-for="column in objectStore.kanban_column"
					 :key="column.id"
					 class="column-header"
				>
					{{column.name}} - [{{calculateColumnCount(column.id)}}]
				</div>
			</div>

			<div class="board">
				<KanbanLevel v-for="(level, index) in objectStore.kanban_level"
				             :index="index"
							 :key="level.id"
							 :level-id="level.id"
							 :level-name="level.name"
				/>
			</div>
		</div>
    </div>

	<teleport to="body">
		<NewKanbanCard
			v-model="showNewKanbanCardModal"
		/>
		<EditKanbanCard
			v-model="kanbanCardStore.showEditModal"
		/>
	</teleport>
</template>

<style scoped>
.kanban-board-page {
	margin: 1px;

	> h1 {
		white-space: nowrap;
		overflow: clip;
		text-overflow: ellipsis;
	}

	> .kanban-menu {
		margin: 0.5rem 0;
	}

	> .kanban-board {
		width: 100vw;
		height: calc(100dvh - 146px);
		overflow: scroll;

		@media (--small-screen) {
			height: calc(100dvh - 168px);
		}

		> .header-row {
			display: flex;
			position: sticky;
			top: 0;

			> .column-header {
				width: 400px;
				min-width: 400px;
				text-align: center;
				padding: 0.75rem;
				overflow: clip;
				text-overflow: ellipsis;
				margin: 0 1px;
				border: 1px dashed black;
				background-color: hotpink;
				font-weight: bold;
			}

			:first-child {
				margin-left: 0;
			}

			:last-child {
				margin-right: 0;
			}
		}
	}
}

</style>