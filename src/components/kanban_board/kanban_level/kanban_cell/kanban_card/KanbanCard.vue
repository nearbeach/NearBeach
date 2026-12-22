<script setup lang="ts">
import type { KanbanCardInterface } from '@/utils/interfaces/KanbanCardInterface.ts';
import type { PropType } from 'vue';
import { Info } from '@lucide/vue';
import { useKanbanCardStore } from '@/stores/kanban_card/kanban_card.ts';
import shortObjectDictionary from '@/utils/dictionary/ShortObjectDictionary.ts';
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define props
const props = defineProps({
    card: {
        type: Object as PropType<KanbanCardInterface>,
        required: true,
    },
    index: {
        type: Number,
        required: true,
    },
});

// Define stores
const kanbanCardStore = useKanbanCardStore();

// Define data
const LINKED_FIELDS = [
    'project',
    'task',
    'requirement',
    'requirement_item',
] as const;

// Define functions
function editCard() {
	// Check to see if this card is an object link
	const location_id = (typeof(props.card.project) === "number" ? props.card.project : 0)
		+ (typeof(props.card.requirement) === "number" ? props.card.requirement : 0)
		+ (typeof(props.card.requirement_item) === "number" ? props.card.requirement_item : 0)
		+ (typeof(props.card.task) === "number" ? props.card.task : 0);

	// If card is an object link, we will navigate to that object
	console.log("Card: ", props.card.task);
	if (location_id > 0) {
		const destination = (typeof(props.card.project) === "number" ? "project" : "")
			+ (typeof(props.card.requirement) === "number" ? "requirement" : "")
			+ (typeof(props.card.requirement_item) === "number" ? "requirement_item" : "")
			+ (typeof(props.card.task) === "number" ? "task" : "");

		const url = destination === "requirement_item"
			? `/requirement/requirement_item/${location_id}/`
			: `/${destination}/${location_id}/`;

		window.open(url, "_blank", "no-follow")

		// Nothing else to do :)
		return;
	}

    kanbanCardStore.loadCard(props.card);
    kanbanCardStore.showEditModal = true;
}

function getCardId() {
    const linkedField = LINKED_FIELDS.find(
        (k) => typeof props.card[k] === 'number'
    );
    const prefix: string = linkedField
        ? shortObjectDictionary[linkedField]
        : shortObjectDictionary.kanban_card; // "Card"

    return `${prefix}-${props.card.id}`;
}
</script>

<template>
    <div
        class="kanban-card"
        :data-id="card.id"
        :data-sort-number="index"
        role="button"
        tabindex="0"
        @click="editCard"
        @keydown.enter.self="editCard"
    >
        <div class="card-header">
            <div :class="`priority ${card.priority.label.toLowerCase()}`"></div>
            <Info width="30px" height="30px" />
        </div>

        <div class="card-content">
            <div class="card-id">#{{ getCardId() }}</div>
            <div class="title">{{ card.title }}</div>
            <div class="creation-date">
                {{ t('kanban_card_item.creation_date') }} {{ card.date_created }}
            </div>
	        <div class="movement-status">
		        <p v-if="!kanbanCardStore.canDragCards">- Movement Locked</p>
	        </div>
        </div>
    </div>
</template>

<style scoped>
.kanban-card {
    padding: 0.5rem;
    cursor: pointer;
    border: 1px dashed black;

    > .card-header {
        display: flex;
        flex-direction: row;
        justify-content: space-between;

        > .priority {
            height: 10px;
            width: 100%;
            margin: 0.25rem 0.5rem 0 0;

            &.lowest {
                background: linear-gradient(
                    90deg,
                    rgb(212, 212, 212) 0%,
                    rgb(0, 0, 0) 35%
                );
            }

            &.low {
                background: linear-gradient(
                    90deg,
                    rgb(73, 197, 238) 0%,
                    rgb(0, 0, 0) 50%
                );
            }

            &.normal {
                background: linear-gradient(
                    90deg,
                    rgb(115, 223, 175) 0%,
                    rgb(0, 0, 0) 80%
                );
            }

            &.high {
                background: linear-gradient(
                    90deg,
                    rgb(115, 223, 175) 0%,
                    rgb(0, 0, 0) 80%
                );
            }

            &.highest {
                background: #ff534b;
            }
        }
    }

    > .card-content {
        > .card-id,
        .creation-date {
            font-family: 'Roboto', serif;
            font-weight: lighter;
        }

        > .title {
            font-weight: bold;
            margin-bottom: 0.25rem;
        }

	    > .movement-status {
		    height: 1rem;

		    > p {
			    margin: 0;
				line-height: 1rem;
				font-size: 1rem;
				font-weight: lighter;

		    }
	    }
    }
}
</style>
