<script setup lang="ts">
import KanbanCard from '@/components/kanban_board/kanban_level/kanban_cell/kanban_card/KanbanCard.vue';
import { computed } from 'vue';
import type { KanbanCardInterface } from '@/utils/interfaces/KanbanCardInterface.ts';
import { useObjectStore } from '@/stores/object/object.ts';
import DragAndDrop from '@/components/prefab/drag_and_drop/DragAndDrop.vue';
import type { DragAndDropInterface } from '@/utils/interfaces/drag_and_drop/DragAndDropInterface.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { useI18n } from 'petite-vue-i18n';
import { safeFetch } from '@/composables/safeFetch.ts';
import { getCsrfToken } from '@/composables/getCsrfToken.ts';
import { useKanbanCardStore } from '@/stores/kanban_card/kanban_card.ts';
import {WlkButton} from "whelk-ui";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";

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

// Define i18n
const { t } = useI18n();

// Define stores
const errorStore = useErrorStore();
const kanbanCardStore = useKanbanCardStore();
const objectStore = useObjectStore();

// Define computed
const getCellCards = computed<KanbanCardInterface[]>(() => {
    return objectStore.kanban_card
        .filter((row) => {
            return (
                row.kanban_column.id === props.columnId &&
                row.kanban_level.id === props.levelId
            );
        })
        .sort((a, b) => a.sort_number - b.sort_number);
});

// Define functions
function archiveCards() {
	// ADD CARD
}

async function cardMoved(event: DragAndDropInterface) {
    // Get variables
    const kanban_column = objectStore.getKanbanColumn(
        event.destination.column_id ?? 0
    );
    const kanban_level = objectStore.getKanbanLevel(
        event.destination.level_id ?? 0
    );
    const movedCard = objectStore.kanban_card.find(
        (row) => row.id === event.object_id
    );

    // Return error if column, level or card data is not found
    if (
        kanban_column === null ||
        kanban_level === null ||
        movedCard === undefined
    ) {
        errorStore.setError('Kanban Column or Level not found');
        errorStore.showErrorModal = true;
        return;
    }

    // Remember the board as it was, so a failed save can put it back
    const previous = objectStore.kanban_card.map((row) => ({
        id: row.id,
        kanban_column: row.kanban_column,
        kanban_level: row.kanban_level,
        sort_number: row.sort_number,
    }));

    // The card takes the sort number of the card it displaces; the cards from there on move down one.
    // With nothing to displace it goes to the end of the cell
    const destinationCards = objectStore.kanban_card
        .filter((row) => {
            return (
                row.id !== movedCard.id &&
                row.kanban_column.id === kanban_column.id &&
                row.kanban_level.id === kanban_level.id
            );
        })
        .sort((a, b) => a.sort_number - b.sort_number);
    const displaced =
        destinationCards[event.destination.index ?? destinationCards.length];
    const sort_number =
        displaced !== undefined
            ? displaced.sort_number
            : (destinationCards.at(-1)?.sort_number ?? -1) + 1;

    // Update the store straight away so the board does not flicker
    if (displaced !== undefined) {
        destinationCards
            .filter((row) => row.sort_number >= sort_number)
            .forEach((row) => {
                objectStore.updateKanbanCard({
                    id: row.id,
                    sort_number: row.sort_number + 1,
                });
            });
    }
    objectStore.updateKanbanCard({
        id: event.object_id,
        kanban_column: kanban_column,
        kanban_level: kanban_level,
        sort_number,
    });

    // Save it
    const response = await safeFetch(
        `/api/v1/kanban_board/${objectStore.id}/kanban_card/${event.object_id}/`,
        {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFTOKEN': getCsrfToken(),
            },
            body: JSON.stringify({
                kanban_column: kanban_column.id,
                kanban_level: kanban_level.id,
                sort_number,
            }),
        }
    );

    if (response.status === 200) {
        return;
    }

    // Put the board back as it was
    previous.forEach((row) => objectStore.updateKanbanCard(row));

    errorStore.setError(
        response.status === 403
            ? t('general_detail_component.error_forbidden')
            : `${t('kanban_card.move_failed')}: ${response.statusText}`
    );
    errorStore.showErrorModal = true;
}

function newCard() {
	// Set the column and level
	if (!setColumnAndLevel()) {
		// Column or level had an issue - nothing to do
		return;
	}

	// Reset the kanban card store
	kanbanCardStore.resetKanbanCard();

	// Apply the defaults
	kanbanCardStore.showNewKanbanCardModal = true;
}

function newObjectLink() {
	// Set defaults
	if (!setColumnAndLevel()) {
		// Failed to get column or levels - do nothing
		return;
	}

	// Bring up modal
	kanbanCardStore.showNewObjectLinkModal = true;
}

function setColumnAndLevel(): boolean {
	// Get the current kanban column and level
	const kanban_column: KanbanColumnLevelInterface | undefined = objectStore.kanban_column?.filter((row) => {
		return row.id === props.columnId;
	})?.[0];

	const kanban_level: KanbanColumnLevelInterface | undefined = objectStore.kanban_level?.filter((row) => {
		return row.id === props.levelId;
	})?.[0];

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
        :options="{ disabled: !kanbanCardStore.canDragCards }"
        @moved="cardMoved"
    >
        <KanbanCard
            v-for="(card, index) in getCellCards"
            :card="card"
            :index="index"
            :key="card.id"
        />

	    <div class="cell-control">
		    <WlkButton class="primary"
		               @click="newCard"
		    >
			    {{ t("kanban_card.new") }}
		    </WlkButton>
		    <WlkButton class="info"
		               @click="newObjectLink"
		    >
			    {{ t("kanban_card.object_link") }}
		    </WlkButton>
		    <WlkButton class="danger"
		               @click="archiveCards"
		    >
			    {{ t("kanban_card.archive") }}
		    </WlkButton>
	    </div>
    </DragAndDrop>
</template>

<style scoped>
.kanban-cell {
	display: flex;
	flex-direction: column;
    min-width: calc(400px + 1.5rem);
    max-width: calc(400px + 1.5rem);
    min-height: 80px;
    height: 100%;
    margin: 0.125rem 2px;
    background-color: white;

	.cell-control {
		height: 100%;
		display: flex;
		justify-content: space-between;
		align-items: flex-end;
		margin: 0.25rem;
		opacity: 0;
	}

	&:hover {
		.cell-control {
			opacity: 100;
		}
	}
}
</style>
