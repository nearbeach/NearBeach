<script setup lang="ts">
import {useObjectStore} from "@/stores/object/object.ts";
import {computed} from "vue";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import KanbanCard from "@/components/kanban_board/kanban_level/kanban_card/KanbanCard.vue";

// Define props
const props = defineProps({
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

// Define functions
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
</script>

<template>
    <div class="kanban-level">
        <div class="level-header">{{levelName}} - [{{calculateLevelCount}}]</div>
        <div class="cell-row">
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
        background-color: #0a7e5b;
        padding: 0.75rem 0.5rem;
    }

    > .cell-row {
        display: flex;
        flex-direction: row;

        > .cell {
            min-width: calc(400px + 1.5rem);
            max-width: calc(400px + 1.5rem);
            min-height: 80px;
            background-color: lightgrey;
            margin: 1px;
        }
    }
}
</style>