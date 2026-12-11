// store/kanban_card.ts

import {defineStore} from "pinia";
import type {KanbanCardPriorityInterface} from "@/utils/interfaces/stores/KanbanCardPriorityInterface.ts";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";

export const useKanbanCardStore = defineStore('kanbanCard', {
    state: () => ({
        id: 0 as number,
        date_created: null as string | null,
        description: "" as string,
        priority: {} as KanbanCardPriorityInterface,
        sort_number: 0 as number,
        kanban_column: {} as KanbanColumnLevelInterface,
        kanban_level: {} as KanbanColumnLevelInterface,
        project: null as number | null,
        task: null as number | null,
        title: "" as string,
        requirement: null as number | null,
        requirement_item: null as number | null,
    }),
    actions: {
        resetKanbanCard() {
            // Resets most fields in the kanban card
            this.id = 0;
            this.date_created = null;
            this.description = "";
            this.sort_number = 0;
            this.priority = {
                value: "2",
                label: "Normal",
            };
            this.project = null;
            this.task = null;
            this.title = "";
            this.requirement = null;
            this.requirement_item = null;
        },
    }
});