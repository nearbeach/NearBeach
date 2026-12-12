<script setup lang="ts">
import {onMounted, ref} from "vue";
import {useRouter} from "vue-router";
import {WlkButton, WlkSwitch} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {loadObjectData} from "@/composables/loadObjectData.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import KanbanPropertyList from "@/components/kanban_board/edit_kanban_board/kanban_property_list/KanbanPropertyList.vue";

// Define i18n
const {t} = useI18n();

// Define router and store
const router = useRouter();
const objectStore = useObjectStore();

// Define refs
// Locked by default so the order is not changed by accident
const canDrag = ref<boolean>(false);

// Define functions
async function backToBoard() {
	await router.push({name: "KanbanBoard", params: {id: objectStore.id}});
}

onMounted(async () => {
	await loadObjectData();
});
</script>

<template>
	<div class="edit-kanban-board-page">
		<h1 id="main-title">{{ objectStore.title }}</h1>
		<WlkButton class="compact" @click="backToBoard">{{ t("edit_kanban_board.back") }}</WlkButton>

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
	</div>
</template>

<style scoped>
.edit-kanban-board-page {
	margin: 1px;

	> .lists {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
		gap: 2rem;
		margin-top: 1rem;
	}
}
</style>
