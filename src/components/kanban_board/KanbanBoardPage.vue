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
import NewKanbanObjectLink from "@/components/kanban_board/new_kanban_object_link/NewKanbanObjectLink.vue";
import EditKanbanCard from "@/components/kanban_board/edit_kanban_card/EditKanbanCard.vue";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define router
const router = useRouter();

// Define stores
const errorStore = useErrorStore();
const kanbanCardStore = useKanbanCardStore();
const objectStore = useObjectStore();
const permissionStore = usePermissionStore();

// Define refs
const dropdownModel = ref(false);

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

function toggleDragging() {
	kanbanCardStore.canDragCards = !kanbanCardStore.canDragCards;
	dropdownModel.value = false;
}

function newObjectLink() {
	// Close the menu
	dropdownModel.value = false;

	// Set defaults
	if (!setDefaultLevelAndColumn()) {
		// Failed to get column or levels - do nothing
		return;
	}

	// Bring up modal
	kanbanCardStore.showNewObjectLinkModal = true;
}

function newCard() {
	// Close the menu
	dropdownModel.value = false;

	// Set defaults
	if (!setDefaultLevelAndColumn()) {
		// Failed to get column or levels - do nothing
		return;
	}

	// Reset the kanban card store
	kanbanCardStore.resetKanbanCard();

	// Apply the defaults
	kanbanCardStore.showNewKanbanCardModal = true;
}

function setDefaultLevelAndColumn() {
	// Get the default kanban column and level
	const kanban_column: KanbanColumnLevelInterface | undefined = objectStore.kanban_column?.[0];
	const kanban_level: KanbanColumnLevelInterface | undefined = objectStore.kanban_level?.[0];

	// Escape conditions
	if (kanban_column === undefined || kanban_level === undefined) {
		// Show the error
		errorStore.setError("Kanban Column or Level not found");
		errorStore.showErrorModal = true;
		return false;
	}

	// Patch
	kanbanCardStore.$patch({
		kanban_column: kanban_column.id,
		kanban_level: kanban_level.id,
	});

	return true;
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
			<template #button>{{ t('kanban_board_page.menu') }}</template>
			<template #drop-down-items>
				<WlkDropDownItem @click="newCard">{{ t('kanban_board_page.add_card') }}</WlkDropDownItem>
				<WlkDropDownItem @click="newObjectLink">{{ t('kanban_board_page.add_object_link') }}</WlkDropDownItem>
				<WlkDropDownItem
					v-if="permissionStore.currentObjectPermissions.currentObject > 1"
					@click="toggleDragging"
				>{{ kanbanCardStore.canDragCards ? t('kanban_board_page.lock_cards') : t('kanban_board_page.unlock_cards') }}</WlkDropDownItem>
				<WlkDropDownSeparator />
				<WlkDropDownItem @click="editBoard">{{ t('kanban_board_page.edit_board') }}</WlkDropDownItem>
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
		<NewKanbanCard/>
		<NewKanbanObjectLink/>
		<EditKanbanCard/>
	</teleport>
</template>

<style scoped>
.kanban-board-page {
	margin: 0.125rem;

    @media (--small-screen) {
        margin: 0.25rem;
    }

    @media (--medium-screen) {
        margin: 1rem;
    }

	> h1 {
		white-space: nowrap;
		overflow: clip;
		text-overflow: ellipsis;
	}

	> .kanban-menu {
		margin: 0.5rem 0;
	}

	> .kanban-board {
		width: calc(100vw - 0.25rem);
		height: calc(100dvh - 146px - 0.25rem);
		overflow: scroll;

		@media (--small-screen) {
		    width: calc(100vw - 0.5rem);
			height: calc(100dvh - 168px - 0.5rem);
		}

        @media (--medium-screen) {
            width: calc(100vw - 2rem);
            height: calc(100dvh - 168px - 2rem);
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