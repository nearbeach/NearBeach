// store/kanban_card.ts

import {defineStore} from "pinia";
import type {KanbanCardPriorityInterface} from "@/utils/interfaces/stores/KanbanCardPriorityInterface.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";

export const useKanbanCardStore = defineStore('kanbanCard', {
    state: () => ({
        id: 0 as number,
        date_created: null as string | null,
        description: "" as string,
        priority: {} as KanbanCardPriorityInterface,
        sort_number: 0 as number,
        kanban_column: 0 as number,
        kanban_level: 0 as number,
        project: null as number | null,
        task: null as number | null,
        title: "" as string,
        requirement: null as number | null,
        requirement_item: null as number | null,
        showEditModal: false as boolean,
        // Board-wide switch from the Kanban menu - off locks every card in place
        canDragCards: true as boolean,
        showNewKanbanCardModal: false as boolean,
        showNewObjectLinkModal: false as boolean,
    }),
    actions: {
        loadCard(card: KanbanCardInterface) {
            // Copies a card from the object store into this store, ready for editing
            this.id = card.id;
            this.date_created = card.date_created;
            this.description = card.description;
            this.priority = {...card.priority};
            this.sort_number = card.sort_number;
            this.kanban_column = card.kanban_column.id;
            this.kanban_level = card.kanban_level.id;
            this.project = card.project;
            this.task = card.task;
            this.title = card.title;
            this.requirement = card.requirement;
            this.requirement_item = card.requirement_item;
        },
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
    },
    getters: {
        openNewObjectLink: (state) => {
           return state.showNewObjectLinkModal;
       },
    },
});