<script setup lang="ts">
import {WlkCard, WlkCardHeader, WlkSwitch} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {useObjectStore} from "@/stores/object/object.ts";
import {ref} from "vue";
import KanbanPropertyList
    from "@/components/kanban_board/edit_kanban_board/kanban_property_list/KanbanPropertyList.vue";

// Define i18n
const {t} = useI18n()

// Define stores
const objectStore = useObjectStore();

// Define ref
// Locked by default so the order is not changed by accident
const canDrag = ref<boolean>(false);

</script>

<template>
    <WlkCard class="kanban-board-details">
        <WlkCardHeader>
            <h1 id="main-title">{{ objectStore.title }}</h1>
            <RouterLink :to="`/kanban_board/${objectStore.id}/`">
                {{ t("edit_kanban_board.back")}}
            </RouterLink>
        </WlkCardHeader>

        <p class="instructions">{{ t("edit_kanban_board.instructions") }}</p>
        <WlkSwitch
            v-model="canDrag"
            :label="t('edit_kanban_board.can_drag_label')"
            :on-text="t('edit_kanban_board.can_drag')"
            :off-text="t('edit_kanban_board.position_locked')"
        />

        <div class="lists">
            <KanbanPropertyList kind="column" :can-drag="canDrag"/>
            <KanbanPropertyList kind="level" :can-drag="canDrag"/>
        </div>
    </WlkCard>
</template>

<style scoped>
.kanban-board-details {
	padding: 0 0.5rem;

	@media (--medium-screen) {
		padding: 0.5rem 1rem;
	}

	@media (--large-screen) {
		padding: 0.5rem 1rem;
	}

    > .lists {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
        gap: 2rem;
        margin-top: 1rem;
    }
}
</style>