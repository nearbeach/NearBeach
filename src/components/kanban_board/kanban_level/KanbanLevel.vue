<script setup lang="ts">
import {useObjectStore} from "@/stores/object/object.ts";
import {computed, onMounted, ref} from "vue";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import KanbanCard from "@/components/kanban_board/kanban_level/kanban_card/KanbanCard.vue";
import { ChevronsUpDownIcon, ChevronsDownUp } from '@lucide/vue';
import {updateUserSettings} from "@/composables/updateUserSettings.ts";


// Define props
const props = defineProps({
	index: {
		type: Number,
		required: true,
	},
    levelId: {
        type: Number,
        required: true,
    },
    levelName: {
        type: String,
        required: true,
    },
});

// Define stores
const objectStore = useObjectStore();

// Define refs
const isCollapsed = ref<boolean>(false);

// Define functions
async function changeExpanded() {
	isCollapsed.value = !isCollapsed.value;

	// Update user settings
	if (objectStore?.user_setting?.setting_data?.levels[props.index]?.is_collapsed === undefined) {
		// Nothing to do
		return;
	}
	objectStore.user_setting.setting_data.levels[props.index].is_collapsed = isCollapsed.value;

	// Update user settings
	await updateUserSettings();
}

function getCellCards(column_id: number) : KanbanCardInterface[] {
    return objectStore.kanban_card.filter((row) => {
        return row.kanban_column.id === column_id && row.kanban_level.id === props.levelId;
    });
}

// Define computed
const calculateLevelCount = computed<number>(() => {
    if (objectStore.kanban_card === undefined || objectStore.kanban_card === null) {
        return 0;
    }

    return objectStore.kanban_card.filter((row) => {
        return row.kanban_level.id === props.levelId;
    }).length;
});

const calculateWidth = computed<string>(() => {
	// Get the column count
	const column_count : number = objectStore?.kanban_column?.length ?? 0;

	// Return the calculation
	return `width: calc(${column_count * 400}px + ${column_count * 1.5}rem);`;
});

// On Mount
onMounted(() => {
	// Load the user settings
	isCollapsed.value = objectStore.user_setting?.setting_data?.levels[props.index]?.is_collapsed ?? false;
});
</script>

<template>
    <div class="kanban-level">
        <div class="level-header"
             :style="calculateWidth"
             @click="changeExpanded"
		>
			<span v-if="isCollapsed"
				  class="expand-icon"
			>
				<ChevronsUpDownIcon :width="'15px'" :height="'15px'"/>
			</span>
			<span v-if="!isCollapsed"
				  class="collapse-icon"
			>
				<ChevronsDownUp :width="'15px'" :height="'15px'"/>
			</span>
			<span class="level-name">{{levelName}} - [{{calculateLevelCount}}]</span>
		</div>
        <div v-if="!isCollapsed"
			 class="cell-row"
		>
            <div v-for="column in objectStore.kanban_column"
                 class="cell"
                 :key="column.id"
                 :data-attribute-column="column.id"
                 :data-attribute-level="levelId"
            >
                <KanbanCard v-for="(card, index) in getCellCards(column.id)"
                            :card="card"
                            :index="index"
                            :key="card.id"
                />
            </div>
        </div>
    </div>
</template>

<style scoped>
.kanban-level {
    > .level-header {
		display: flex;
		flex-direction: row;
		align-items: center;
        padding: 0.5rem 0.25rem;
		border: 1px dashed black;
		background-color: lightcoral;

		> .expand-icon, .collapse-icon {
			position: sticky;
			left: 0.5rem;
		}

		> .level-name {
			position: sticky;
			font-size: 0.75rem;
			left: 1.5rem;
		}
    }

    > .cell-row {
        display: flex;
        flex-direction: row;

        > .cell {
            min-width: calc(400px + 1.5rem);
            max-width: calc(400px + 1.5rem);
            min-height: 80px;
			margin: 0.125rem 0;
        }
    }
}
</style>