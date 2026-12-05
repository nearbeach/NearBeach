<script setup lang="ts">
import {onMounted} from "vue";
import {loadObjectData} from "@/composables/loadObjectData.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import KanbanLevel from "@/components/kanban_board/kanban_level/KanbanLevel.vue";

// Define stores
const objectStore = useObjectStore();

// Define functions
function calculateColumnCount(column_id: number): number {
    if (objectStore.kanban_card === undefined || objectStore.kanban_card === null) {
        return 0;
    }

    return objectStore.kanban_card.filter((row: KanbanCardInterface) => {
        return row.kanban_column.id === column_id;
    }).length;
}

// On Mounted get data
onMounted(async () => {
    await loadObjectData();
})
</script>

<template>
    <div class="kanban-board-page">
        <h1 id="main-title">{{ objectStore.title }}</h1>
        <div class="header-row">
            <div v-for="column in objectStore.kanban_column"
                 :key="column.id"
                 class="column-header"
            >
                {{column.name}} - [{{calculateColumnCount(column.id)}}]
            </div>
        </div>

        <div class="board">
            <KanbanLevel v-for="level in objectStore.kanban_level"
                         :key="level.id"
                         :level-id="level.id"
                         :level-name="level.name"
            />
        </div>

    </div>
</template>

<style scoped>
.kanban-board-page {
    > .header-row {
        display: flex;
        overflow: scroll;

        > .column-header {
            width: 400px;
            min-width: 400px;
            text-align: center;
            background-color: rgb(0, 126, 21);
            padding: 0.75rem;
            overflow: clip;
            text-overflow: ellipsis;
            margin: 0 1px;
        }
    }
}

</style>