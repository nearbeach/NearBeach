<script setup lang="ts">
import {computed, ref} from "vue";
import {
	WlkButton,
	WlkModal,
	WlkModalFooter,
	WlkModalHeader,
	WlkSelect,
	WlkTextInput,
	maxLength,
	required,
	type SelectOptionInterface,
} from "whelk-ui";
import {X} from "@lucide/vue";
import {useI18n} from "petite-vue-i18n";
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";
import type {DragAndDropInterface} from "@/utils/interfaces/drag_and_drop/DragAndDropInterface.ts";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";

// Define props
const props = defineProps({
	canDrag: {
		type: Boolean,
		default: false,
	},
	kind: {
		type: String as () => "column" | "level",
		required: true,
	},
});

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();
const objectStore = useObjectStore();

// Define refs
const showEditModal = ref<boolean>(false);
const showDeleteModal = ref<boolean>(false);
const editId = ref<number | null>(null);
const nameModel = ref<string>("");
const isNameValid = ref<boolean>(false);
const propertyModel = ref<string>("Normal");
const deleteId = ref<number>(0);
const moveCards = ref<string>("move");
const destinationModel = ref<number>(0);

// Define computed
const apiUrl = computed<string>(() => `/api/v1/kanban_board/${objectStore.id}/kanban_${props.kind}/`);

const items = computed<KanbanColumnLevelInterface[]>({
	get: () => (props.kind === "column" ? objectStore.kanban_column : objectStore.kanban_level) ?? [],
	set: (value) => {
		if (props.kind === "column") {
			objectStore.kanban_column = value;
		} else {
			objectStore.kanban_level = value;
		}
	},
});

const propertyOptions = computed<SelectOptionInterface[]>(() => {
	return ["Backlog", "Normal", "Blocked", "Closed"].map((value) => ({
		label: t(`edit_kanban_board.property_${value.toLowerCase()}`),
		value: value,
	}));
});

const moveOptions = computed<SelectOptionInterface[]>(() => [
	{label: t("edit_kanban_board.move_cards"), value: "move"},
	{label: t("edit_kanban_board.remove_cards"), value: "remove"},
]);

const destinationOptions = computed<SelectOptionInterface[]>(() => {
	return items.value.filter((row) => row.id !== deleteId.value).map((row) => ({label: row.name, value: row.id}));
});

const heading = computed<string>(() => t(`edit_kanban_board.${props.kind}_heading`));

// Define functions
async function sendRequest(url: string, method: string, body?: object) {
	return await safeFetch(url, {
		method: method,
		headers: {
			"Content-Type": "application/json",
			"X-CSRFTOKEN": getCsrfToken(),
		},
		body: body === undefined ? undefined : JSON.stringify(body),
	});
}

async function showFailure(response: Response, message: string) {
	if (response.status === 403) {
		errorStore.setError(t("general_detail_component.error_forbidden"));
	} else if (response.status === 400) {
		const data: unknown = await response.json();
		errorStore.setError(typeof data === "string" ? data : Object.values(data as Record<string, string[]>).flat().join(" || "));
	} else {
		errorStore.setError(`${message}: ${response.statusText}`);
	}
	errorStore.showErrorModal = true;
}

function openAdd() {
	editId.value = null;
	nameModel.value = "";
	propertyModel.value = "Normal";
	showEditModal.value = true;
}

function openEdit(item: KanbanColumnLevelInterface) {
	editId.value = item.id;
	nameModel.value = item.name;
	propertyModel.value = item.property ?? "Normal";
	showEditModal.value = true;
}

async function saveItem() {
	if (!isNameValid.value) {
		return;
	}

	const body: Record<string, string> = {name: nameModel.value};
	if (props.kind === "column") {
		body.property = propertyModel.value;
	}

	const isNew = editId.value === null;
	const response = await sendRequest(isNew ? apiUrl.value : `${apiUrl.value}${editId.value}/`, isNew ? "POST" : "PATCH", body);
	if (response.status !== 200 && response.status !== 201) {
		showEditModal.value = false;
		await showFailure(response, t("edit_kanban_board.save_failed"));
		return;
	}

	const data: KanbanColumnLevelInterface = await response.json();
	items.value = isNew
		? [...items.value, data]
		: items.value.map((row) => (row.id === data.id ? data : row));
	showEditModal.value = false;
}

function openDelete(item: KanbanColumnLevelInterface) {
	deleteId.value = item.id;
	moveCards.value = "move";
	destinationModel.value = destinationOptions.value[0]?.value as number ?? 0;
	showDeleteModal.value = true;
}

async function deleteItem() {
	const destination = moveCards.value === "move" ? `?destination=${destinationModel.value}` : "";
	const response = await sendRequest(`${apiUrl.value}${deleteId.value}/${destination}`, "DELETE");
	showDeleteModal.value = false;
	if (response.status !== 204) {
		await showFailure(response, t("edit_kanban_board.delete_failed"));
		return;
	}

	// Mirror what the backend did to the cards
	const cardField = props.kind === "column" ? "kanban_column" : "kanban_level";
	if (moveCards.value === "move") {
		const target = items.value.find((row) => row.id === destinationModel.value);
		if (target !== undefined) {
			objectStore.kanban_card.forEach((card) => {
				if (card[cardField].id === deleteId.value) {
					card[cardField] = target;
				}
			});
		}
	} else {
		objectStore.kanban_card = objectStore.kanban_card.filter((card) => card[cardField].id !== deleteId.value);
	}
	items.value = items.value.filter((row) => row.id !== deleteId.value);
}

async function itemMoved(event: DragAndDropInterface) {
	const previous = [...items.value];
	const reordered = [...items.value];
	const [moved] = reordered.splice(event.source.index ?? 0, 1);
	reordered.splice(event.destination.index ?? reordered.length, 0, moved);
	items.value = reordered;

	const response = await sendRequest(`${apiUrl.value}resort/`, "POST", {order: reordered.map((row) => row.id)});
	if (response.status !== 200) {
		items.value = previous;
		await showFailure(response, t("edit_kanban_board.resort_failed"));
	}
}
</script>

<template>
	<section class="kanban-property-list">
		<h2>{{ heading }}</h2>
		<p v-if="items.length === 0" class="error">{{ t("edit_kanban_board.need_one", {name: heading}) }}</p>

		<DragAndDrop
			class="property-zone"
			:group="`kanban-${kind}-order`"
			:options="{disabled: !canDrag}"
			@moved="itemMoved"
		>
			<div v-for="item in items"
				 :key="item.id"
				 :data-id="item.id"
				 class="property-item"
				 role="button"
				 tabindex="0"
				 @click="openEdit(item)"
				 @keydown.enter.self="openEdit(item)"
			>
				<span class="name">{{ item.name }}</span>
				<span v-if="item.property" class="property">{{ item.property }}</span>
				<button v-if="items.length > 1"
						type="button"
						class="remove"
						:aria-label="t('edit_kanban_board.delete_item', {name: item.name})"
						@click.stop="openDelete(item)"
				>
					<X width="20px" height="20px"/>
				</button>
			</div>
		</DragAndDrop>

		<WlkButton class="primary" @click="openAdd">{{ t(`edit_kanban_board.add_${kind}`) }}</WlkButton>

		<teleport to="body">
			<WlkModal :class="showEditModal ? 'open' : ''">
				<WlkModalHeader>
					<div class="modal-header-row">
						<h3>{{ t(editId === null ? `edit_kanban_board.add_${kind}` : `edit_kanban_board.edit_${kind}`) }}</h3>
					</div>
				</WlkModalHeader>
				<WlkTextInput
					:label="t('edit_kanban_board.name_label')"
					v-model="nameModel"
					:validationRules="[required(), maxLength(255)]"
					v-on:change="(event: { isValid: boolean }) => (isNameValid = event.isValid)"
				/>
				<WlkSelect
					v-if="kind === 'column'"
					:label="t('edit_kanban_board.property_label')"
					v-model="propertyModel"
					:options="propertyOptions"
				/>
				<WlkModalFooter class="modal-footer">
					<WlkButton class="danger compact" @click="showEditModal = false">{{ t("edit_kanban_board.close") }}</WlkButton>
					<WlkButton class="success compact" :disabled="!isNameValid" @click="saveItem">{{ t("edit_kanban_board.save") }}</WlkButton>
				</WlkModalFooter>
			</WlkModal>

			<WlkModal :class="showDeleteModal ? 'open' : ''">
				<WlkModalHeader>
					<div class="modal-header-row">
						<h3>{{ t(`edit_kanban_board.delete_${kind}`) }}</h3>
					</div>
				</WlkModalHeader>
				<p>{{ t("edit_kanban_board.delete_warning") }}</p>
				<WlkSelect
					:label="t('edit_kanban_board.cards_label')"
					v-model="moveCards"
					:options="moveOptions"
				/>
				<WlkSelect
					v-if="moveCards === 'move'"
					:label="t('edit_kanban_board.destination_label')"
					v-model="destinationModel"
					:options="destinationOptions"
				/>
				<WlkModalFooter class="modal-footer">
					<WlkButton class="success compact" @click="showDeleteModal = false">{{ t("edit_kanban_board.close") }}</WlkButton>
					<WlkButton class="danger compact" @click="deleteItem">{{ t("edit_kanban_board.delete") }}</WlkButton>
				</WlkModalFooter>
			</WlkModal>
		</teleport>
	</section>
</template>

<style scoped>
.property-zone {
	margin-bottom: 1rem;

	> .property-item {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.75rem;
		margin-bottom: 0.25rem;
		border: 1px dashed black;
		cursor: pointer;

		> .name {
			flex: 1;
			font-weight: bold;
		}

		> .property {
			font-weight: lighter;
		}

		> .remove {
			background: none;
			border: none;
			cursor: pointer;
		}
	}
}

.modal-footer {
	display: flex;
	justify-content: space-between;
	padding-top: 1rem;
}
</style>
