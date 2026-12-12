<script setup lang="ts">
import {computed, onMounted, ref} from "vue";
import {useRoute} from "vue-router";
import {WlkButton, WlkCard, WlkCardHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import ObjectStatusDeleteModal from "@/components/administration/object_status/object_status_delete_modal/ObjectStatusDeleteModal.vue";
import ObjectStatusEditModal from "@/components/administration/object_status/object_status_edit_modal/ObjectStatusEditModal.vue";
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {objectCountLabel} from "@/composables/objectCountLabel.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useObjectMetaDataStore} from "@/stores/object_meta_data/object_meta_data.ts";
import {OBJECT_STATUS_DESTINATIONS} from "@/utils/administration.ts";
import type {DragAndDropInterface} from "@/utils/interfaces/drag_and_drop/DragAndDropInterface.ts";
import type {
	ObjectStatusAdminInterface,
	ObjectStatusDestination,
	ObjectStatusPayloadInterface,
} from "@/utils/interfaces/ObjectStatusAdminInterface.ts";
import type {ObjectStatusInterface} from "@/utils/interfaces/stores/ObjectStatusInterface.ts";

// Define i18n
const {t} = useI18n();

// Define route and stores
const route = useRoute();
const errorStore = useErrorStore();
const metaDataStore = useObjectMetaDataStore();

const destination = String(route.params.destination) as ObjectStatusDestination;
const isKnownDestination = destination in OBJECT_STATUS_DESTINATIONS;
const url = `/api/v1/administration/object_status/${destination}/`;
const headers = () => ({"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()});

// Define refs
const deleteStatus = ref<ObjectStatusAdminInterface | null>(null);
const editStatus = ref<ObjectStatusAdminInterface | null>(null);
const hasLoaded = ref<boolean>(false);
const isAdding = ref<boolean>(false);
const isBusy = ref<boolean>(false);
const statuses = ref<ObjectStatusAdminInterface[]>([]);

// Define computed
const maxNameLength = computed<number>(() => isKnownDestination ? OBJECT_STATUS_DESTINATIONS[destination] : 100);

// Define functions
// The rest of the app picks statuses from this store, which was filled when the user logged in
function shareWithApp(): void {
	metaDataStore.object_status[destination as keyof ObjectStatusInterface] = [...statuses.value];
}

function setStatuses(list: ObjectStatusAdminInterface[]): void {
	statuses.value = list;
	shareWithApp();
}

async function showFailure(response: Response): Promise<void> {
	switch (response.status) {
		case 400:
			errorStore.setError(flattenApiErrors(await response.json()));
			errorStore.showErrorModal = true;
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

async function loadStatuses(): Promise<void> {
	if (!isKnownDestination) {
		await router.push({name: "not-found"});
		return;
	}

	const response = await safeFetch(url, {method: "GET", headers: headers()});
	if (response.status !== 200) {
		await showFailure(response);
		return;
	}

	statuses.value = await response.json();
	hasLoaded.value = true;
}

async function saveStatus(payload: ObjectStatusPayloadInterface): Promise<void> {
	const editing = editStatus.value;
	isBusy.value = true;
	const response = await safeFetch(
		editing === null ? url : `${url}${editing.id}/`,
		{method: editing === null ? "POST" : "PATCH", headers: headers(), body: JSON.stringify(payload)},
	);
	isBusy.value = false;

	if (response.status !== 200 && response.status !== 201) {
		// Keep the dialog open so the name can be fixed - a 400 is usually a taken name
		await showFailure(response);
		return;
	}

	const saved: ObjectStatusAdminInterface = await response.json();
	setStatuses(
		editing === null
			? [...statuses.value, saved]
			: statuses.value.map((row) => (row.id === saved.id ? saved : row)),
	);
	isAdding.value = false;
	editStatus.value = null;
}

async function removeStatus(migrationStatusId: number): Promise<void> {
	const doomed = deleteStatus.value;
	if (doomed === null) {
		return;
	}

	isBusy.value = true;
	const response = await safeFetch(
		`${url}${doomed.id}/?migration_status=${migrationStatusId}`,
		{method: "DELETE", headers: headers()},
	);
	isBusy.value = false;
	deleteStatus.value = null;

	if (response.status !== 200 && response.status !== 404) {
		await showFailure(response);
		return;
	}

	// What was in the deleted status is now in the one the user chose
	setStatuses(
		statuses.value
			.filter((row) => row.id !== doomed.id)
			.map((row) => (row.id === migrationStatusId ? {...row, object_count: row.object_count + doomed.object_count} : row)),
	);
}

async function reorder(fromIndex: number, toIndex: number): Promise<void> {
	if (fromIndex === toIndex || toIndex < 0 || toIndex >= statuses.value.length) {
		return;
	}

	const previous = [...statuses.value];
	const reordered = [...statuses.value];
	const [moved] = reordered.splice(fromIndex, 1);
	reordered.splice(toIndex, 0, moved);
	statuses.value = reordered;

	const response = await safeFetch(
		`${url}resort/`,
		{method: "POST", headers: headers(), body: JSON.stringify({order: reordered.map((row) => row.id)})},
	);

	if (response.status !== 200) {
		// Put it back the way the server has it
		statuses.value = previous;
		await showFailure(response);
		return;
	}

	setStatuses(await response.json());
}

function statusMoved(event: DragAndDropInterface): Promise<void> {
	return reorder(event.source.index ?? 0, event.destination.index ?? 0);
}

onMounted(loadStatuses);
</script>

<template>
	<WlkCard class="object-status-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t(`object_status_page.title_${destination}`) }}</h1>
			<RouterLink to="/settings/object_status/">{{ t("object_status_page.back") }}</RouterLink>
		</WlkCardHeader>

		<p class="instructions">{{ t("object_status_page.instructions") }}</p>
		<p class="instructions first-status-note">{{ t("object_status_page.first_status_note") }}</p>
		<p v-if="hasLoaded && statuses.length === 0" class="need-one" role="alert">{{ t("object_status_page.need_one") }}</p>

		<DragAndDrop v-if="hasLoaded" class="status-zone" :group="`object-status-${destination}`" @moved="statusMoved">
			<div v-for="(item, index) in statuses" :key="item.id" :data-id="item.id" class="status-item">
				<span class="status-name">{{ item.status }}</span>
				<span class="status-higher-order">{{ item.higher_order_status.label }}</span>
				<span class="status-object-count">{{ objectCountLabel(t, item.object_count) }}</span>
				<span class="status-buttons">
					<WlkButton
						class="move-up compact"
						:disabled="index === 0"
						:aria-label="t('object_status_page.move_up', {name: item.status})"
						v-on:click="reorder(index, index - 1)"
					>↑</WlkButton>
					<WlkButton
						class="move-down compact"
						:disabled="index === statuses.length - 1"
						:aria-label="t('object_status_page.move_down', {name: item.status})"
						v-on:click="reorder(index, index + 1)"
					>↓</WlkButton>
					<WlkButton
						class="edit-status compact"
						:aria-label="t('object_status_page.edit', {name: item.status})"
						v-on:click="editStatus = item"
					>{{ t("object_status_page.edit_button") }}</WlkButton>
					<WlkButton
						v-if="statuses.length > 1"
						class="delete-status danger compact"
						:aria-label="t('object_status_page.delete_button_label', {name: item.status})"
						v-on:click="deleteStatus = item"
					>{{ t("object_status_page.delete") }}</WlkButton>
				</span>
			</div>
		</DragAndDrop>

		<WlkButton v-if="hasLoaded" class="primary add-status" v-on:click="isAdding = true">
			{{ t("object_status_page.add") }}
		</WlkButton>

		<ObjectStatusEditModal
			v-if="isAdding || editStatus !== null"
			:status="editStatus ?? undefined"
			:statuses="statuses"
			:name-max-length="maxNameLength"
			:is-saving="isBusy"
			v-on:cancel="isAdding = false; editStatus = null"
			v-on:save="saveStatus"
		/>
		<ObjectStatusDeleteModal
			v-if="deleteStatus !== null"
			:status="deleteStatus"
			:statuses="statuses"
			:is-deleting="isBusy"
			v-on:cancel="deleteStatus = null"
			v-on:confirm="removeStatus"
		/>
	</WlkCard>
</template>

<style scoped>
.object-status-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.instructions {
		font-size: 0.85rem;
	}

	.need-one {
		color: var(--wlk-error-colour, inherit);
	}

	.status-zone {
		margin: 1rem 0;

		> .status-item {
			display: flex;
			flex-wrap: wrap;
			align-items: center;
			gap: 0.5rem;
			padding: 0.6rem 0.75rem;
			margin-bottom: 0.25rem;
			border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
			border-radius: var(--wlk-border-radius);
			background-color: var(--wlk-neutral-colour-11);
			cursor: grab;

			> .status-name {
				flex: 1;
				font-weight: bold;
				overflow-wrap: anywhere;
			}

			> .status-higher-order, > .status-object-count {
				font-weight: lighter;
				font-size: 0.85rem;
			}

			> .status-buttons {
				display: flex;
				gap: 0.25rem;
			}
		}
	}
}
</style>
