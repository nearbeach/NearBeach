<script setup lang="ts">
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import type {PropType} from "vue";
import {Info} from "@lucide/vue";
import shortObjectDictionary from "@/utils/dictionary/ShortObjectDictionary.ts";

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

// Define data
const LINKED_FIELDS = [
    "project",
    "task",
    "requirement",
    "requirement_item"
] as const;

// Define functions
function getCardId() {
    const linkedField = LINKED_FIELDS.find((k) => typeof props.card[k] === "number");
    const prefix: string = linkedField
      ? shortObjectDictionary[linkedField]
      : shortObjectDictionary.kanban_card; // "Card"

    return `${prefix}-${props.card.id}`;
}

</script>

<template>
    <div class="kanban-card"
         :data-card-id="card.id"
         :data-sort-number="index"
    >
        <div class="card-header">
            <div :class="`priority ${card.priority.label.toLowerCase()}`"></div>
            <Info width="30px" height="30px" />
        </div>

        <div class="card-content">
            <div class="card-id">#{{getCardId()}}</div>
            <div class="title">{{card.title}}</div>
            <div class="creation-date">Creation Date: {{card.date_created}}</div>
        </div>
    </div>
</template>

<style scoped>
.kanban-card {
    background-color: #212529;
    padding: 0.5rem;

    > .card-header {
        display: flex;
        flex-direction: row;
        justify-content: space-between;

        > .priority {
            height: 10px;
            width: 100%;
            margin: 0.25rem 0.5rem 0 0;

            &.lowest {
                background: linear-gradient(90deg, rgb(212, 212, 212) 0%, rgb(0, 0, 0) 35%);
            }

            &.low {
                background: linear-gradient(90deg, rgb(73, 197, 238) 0%, rgb(0, 0, 0) 50%);
            }

            &.normal {
                background: linear-gradient(90deg, rgb(115, 223, 175) 0%, rgb(0, 0, 0) 80%);
            }

            &.high {
                background: linear-gradient(90deg, rgb(115, 223, 175) 0%, rgb(0, 0, 0) 80%);
            }

            &.highest {
                background: #ff534b;
            }
        }
    }

    > .card-content {
        > .card-id, .creation-date {
            font-family: "Roboto",serif;
            font-weight: lighter;
        }

        > .title {
            font-weight: bold;
            margin-bottom: 0.25rem;
        }
    }
}

</style>
