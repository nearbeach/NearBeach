<script setup lang="ts">
import {computed, ref, watch} from "vue";
import {
	WlkModalHeader,
	WlkModal,
	WlkModalFooter,
	WlkButton,
	WlkSelect,
	type SelectOptionInterface,
} from "whelk-ui";
import {useObjectStore} from "@/stores/object/object.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import type {ObjectLinkInterface} from "@/utils/interfaces/ObjectLinkInterface.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useI18n} from "petite-vue-i18n";
import {useKanbanCardStore} from "@/stores/kanban_card/kanban_card.ts";

// The objects a card can link to - the others are not on the kanban board
const LINKABLE_TYPES = ["project", "task", "requirement", "requirement_item"];

// Define i18n
const {t} = useI18n();

// Define store
const errorStore = useErrorStore();
const kanbanCardStore = useKanbanCardStore();
const objectStore = useObjectStore();

// Define refs
const objectModel = ref<string>("");
const potentialObjects = ref<ObjectLinkInterface[]>([]);

// Define computed
const isButtonDisabled = computed(() => objectModel.value === "");

const kanbanColumnOptions = computed<SelectOptionInterface[]>(() => {
	return objectStore.kanban_column?.map<SelectOptionInterface>((column) => {
		return {label: column.name, value: column.id};
	}) ?? [];
});

const kanbanLevelOptions = computed<SelectOptionInterface[]>(() => {
	return objectStore.kanban_level?.map<SelectOptionInterface>((level) => {
		return {label: level.name, value: level.id};
	}) ?? [];
});

const modalClass = computed(() => {
	return kanbanCardStore.showNewObjectLinkModal ? "open" : "";
});

const objectOptions = computed<SelectOptionInterface[]>(() => {
	// Objects already on the board are not offered again
	const onBoard = new Set<string>();
	for (const card of objectStore.kanban_card ?? []) {
		for (const type of LINKABLE_TYPES) {
			const linked = card[type as keyof KanbanCardInterface] as number | { id: number } | null;
			if (linked !== null && linked !== undefined) {
				onBoard.add(`${type}-${typeof linked === "object" ? linked.id : linked}`);
			}
		}
	}

	return potentialObjects.value
		.filter((row) => LINKABLE_TYPES.includes(row.object_type))
		.filter((row) => !onBoard.has(`${row.object_type}-${row.object_id}`))
		.map<SelectOptionInterface>((row) => {
			return {
				label: `${row.object_type} ${row.object_id} - ${row.object_title}`,
				value: `${row.object_type}-${row.object_id}`,
			};
		});
});

const openNewObjectLink = computed<boolean>(() => {
	return kanbanCardStore.openNewObjectLink;
})

// Define functions
function closeModal() {
	kanbanCardStore.showNewObjectLinkModal = false;
}

async function createLink() {
	// Split the barcode into the type and id
	const separator = objectModel.value.lastIndexOf("-");
	const body = {
		[objectModel.value.slice(0, separator)]: Number(objectModel.value.slice(separator + 1)),
		kanban_column: kanbanCardStore.kanban_column,
		kanban_level: kanbanCardStore.kanban_level,
	};

	// Send it to backend
	const response = await safeFetch(
		`/api/v1/kanban_board/${objectStore.id}/kanban_card/`,
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify(body),
		},
	);

	// Close the modal
	closeModal();

	switch (response.status) {
		case 201: {
			const data: KanbanCardInterface = await response.json();

			// Add to the store
			objectStore.kanban_card.push(data);
			break;
		}
		case 400: {
			// The backend answers with either a field dictionary or a plain message
			const data: Record<string, string[]> | string = await response.json();
			errorStore.setError(typeof data === "string" ? data : Object.values(data).flat().join(" || "));
			errorStore.showErrorModal = true;
			break;
		}
		case 403:
			errorStore.setError(t("general_detail_component.error_forbidden"));
			errorStore.showErrorModal = true;
			break;
		default:
			errorStore.setError(response.statusText);
			errorStore.showErrorModal = true;
			break;
	}
}

async function loadPotentialObjects() {
	const response = await safeFetch(
		"/api/v1/data/potential_object_links/",
		{
			method: "GET",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
		},
	);

	if (response.status !== 200) {
		errorStore.setError(`${t("new_kanban_object_link.error_loading")}: ${response.statusText}`);
		errorStore.showErrorModal = true;
		return;
	}

	potentialObjects.value = await response.json();
}

// Each time the modal opens, start fresh with the default location and a current list of objects
watch(openNewObjectLink, async (isOpen) => {
	if (!isOpen) {
		return;
	}

	objectModel.value = "";
	await loadPotentialObjects();
});
</script>

<template>
	<WlkModal :class="modalClass">
		<WlkModalHeader>
			<div class="modal-header-row">
				<h3>{{ t('new_kanban_object_link.heading') }}</h3>
			</div>
		</WlkModalHeader>
		<p class="sub-text">{{ t('new_kanban_object_link.text') }}</p>
		<WlkSelect
			:label="t('new_kanban_object_link.object_label')"
			v-model="objectModel"
			:options="objectOptions"
		/>
		<div class="location">
			<WlkSelect
				:label="t('new_kanban_card.column_label')"
				v-model="kanbanCardStore.kanban_column"
				:options="kanbanColumnOptions"
			/>
			<WlkSelect
				:label="t('new_kanban_card.level_label')"
				v-model="kanbanCardStore.kanban_level"
				:options="kanbanLevelOptions"
			/>
		</div>
		<WlkModalFooter>
			<WlkButton class="danger" @click="closeModal">{{ t('new_kanban_card.close') }}</WlkButton>
			<WlkButton
				class="success"
				:disabled="isButtonDisabled"
				@click="createLink"
			>{{ t('new_kanban_object_link.create') }}</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>

<style scoped>
.location {
	display: flex;
	flex-direction: row;

	> div {
		width: 100%;

		&:first-child {
			margin-right: 0.5rem;
		}

		&:last-child {
			margin-left: 0.5rem;
		}
	}
}

.wlk-modal-footer {
	display: flex;
	justify-content: space-between;
	padding-top: 1rem;
}
</style>
