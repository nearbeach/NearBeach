<script setup lang="ts">
import {computed, ref} from "vue";
import {
	WlkModalHeader,
	WlkModal,
	WlkModalFooter,
	WlkButton,
	WlkTextInput,
	WlkSelect,
	type SelectOptionInterface, required, maxLength, minLength
} from "whelk-ui";
import {useKanbanCardStore} from "@/stores/kanban_card/kanban_card.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {failedValidation} from "@/composables/failedValidation.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define model
const model = defineModel<boolean>();

// Define store
const errorStore = useErrorStore();
const kanbanCardStore = useKanbanCardStore();
const objectStore = useObjectStore();

// Define refs
const isButtonDisabled = ref<boolean>(true);

// Define data
const fieldValidation: Record<string, boolean> = {
	titleModel: false,
};

// Define computed
const kanbanColumnOptions = computed<SelectOptionInterface[]>(() => {
	return objectStore.kanban_column?.map<SelectOptionInterface>((column) => {
		return {label: column.name, value: column.id};
	}) ?? [];
});

const kanbanLevelOptions = computed<SelectOptionInterface[]>(() => {
	return objectStore.kanban_level?.map<SelectOptionInterface>((level) => {
		return {label: level.name, value: level.id};
	}) ?? [];
})

const modalClass = computed(() => {
	return model.value ? "open" : "";
});

// Define functions
function closeModal() {
	model.value = false;
}

async function createCard() {
	// Validate all the fields first
	if (failedValidation(fieldValidation)) {
		// Nothing to do
		return;
	}

	// Create body
	const body = {
		title: kanbanCardStore.title,
		kanban_column: kanbanCardStore.kanban_column,
		kanban_level: kanbanCardStore.kanban_level,
	}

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

	switch(response.status) {
		case 201: {
			// Get the data
			const data: KanbanCardInterface = await response.json();

			// Add to the store
			objectStore.kanban_card.push(data);
			break;
		}
		case 400: {
			// Do not navigate away from the page - as user can edit results
			const data: Record<string, string[]> = await response.json();

			// Set error modal
			errorStore.setError(Object.values(data).flat().join(" || "));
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

function updateValidation(field: string, value: boolean): void {
	// Updated the field
	fieldValidation[field] = value

	// Define if everything is filled out
	isButtonDisabled.value = Object.values(fieldValidation).some((value) => {
		return !value;
	});
}
</script>

<template>
	<WlkModal :class="modalClass">
		<WlkModalHeader>
			<div class="modal-header-row">
				<h3>{{ t('new_kanban_card.heading') }}</h3>
			</div>
		</WlkModalHeader>
		<WlkTextInput
			:label="t('new_kanban_card.title_label')"
			:placeholder="t('new_kanban_card.title_placeholder')"
			v-model="kanbanCardStore.title"
			:validationRules="[required(), maxLength(255), minLength(5)]"
			v-on:change="(event: { isValid: boolean }) => (updateValidation('titleModel', event.isValid))"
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
				@click="createCard"
			>{{ t('new_kanban_card.create') }}</WlkButton>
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