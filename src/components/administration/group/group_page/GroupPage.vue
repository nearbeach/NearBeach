<script setup lang="ts">
import {computed, onMounted, ref} from "vue";
import {useRoute} from "vue-router";
import {
	maxLength, required, WlkButton, WlkCard, WlkCardFooter, WlkCardHeader, WlkSelect, WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import AddUserGroup from "@/components/administration/shared/add_user_group/AddUserGroup.vue";
import ConfirmDeleteModal from "@/components/administration/shared/confirm_delete_modal/ConfirmDeleteModal.vue";
import UserGroupList from "@/components/administration/shared/user_group_list/UserGroupList.vue";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useAdministrationAccess} from "@/composables/useAdministrationAccess.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {ADMIN_ASSIGN, ADMIN_GROUP, PROTECTED_ID} from "@/utils/administration.ts";
import type {GroupAdminInterface, PagedInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define route and stores
const route = useRoute();
const errorStore = useErrorStore();

const {canEdit, canDelete} = useAdministrationAccess(ADMIN_GROUP);
const {canCreate: canAssign, canDelete: canUnassign, canEdit: canSetLeader} = useAdministrationAccess(ADMIN_ASSIGN);

// Define refs
const groups = ref<GroupAdminInterface[]>([]);
const isDeleting = ref<boolean>(false);
const isFormValid = ref<boolean>(true);
const isSubmitting = ref<boolean>(false);
const loaded = ref<GroupAdminInterface | null>(null);
const nameModel = ref<string>("");
// 0 is "no parent"
const parentModel = ref<string | number>(0);
const refreshKey = ref<number>(0);
const saveStatus = ref<string>("");
const showDeleteModal = ref<boolean>(false);

const id = Number(route.params.id);
const url = `/api/v1/administration/group/${id}/`;
const headers = () => ({"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()});

// Define computed
const isProtected = computed<boolean>(() => id === PROTECTED_ID);
const isReadOnly = computed<boolean>(() => isProtected.value || !canEdit.value);

// A group can not sit under itself - the API also refuses its descendants
const parentOptions = computed(() => [
	{value: 0, label: t("group_page.no_parent"), optGroup: ""},
	...groups.value
		.filter((group) => group.id !== id)
		.map((group) => ({value: group.id, label: group.name, optGroup: ""})),
]);

// Define functions
function fill(group: GroupAdminInterface): void {
	loaded.value = group;
	nameModel.value = group.name;
	parentModel.value = group.parent_group ?? 0;
}

async function loadGroup(): Promise<void> {
	const response = await safeFetch(url, {method: "GET", headers: headers()});

	switch (response.status) {
		case 200:
			fill(await response.json());
			break;
		case 403:
			await router.push({name: "forbidden"});
			return;
		case 404:
			await router.push({name: "not-found"});
			return;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
			return;
	}

	// The choices for the parent
	const listResponse = await safeFetch("/api/v1/administration/group/", {method: "GET", headers: headers()});
	if (listResponse.status === 200) {
		const data: PagedInterface<GroupAdminInterface> = await listResponse.json();
		groups.value = data.results;
	}
}

async function saveGroup(): Promise<void> {
	isSubmitting.value = true;
	saveStatus.value = "";

	const response = await safeFetch(
		url,
		{
			method: "PATCH",
			headers: headers(),
			body: JSON.stringify({
				name: nameModel.value,
				parent_group: Number(parentModel.value) === 0 ? null : Number(parentModel.value),
			}),
		},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 200:
			fill(await response.json());
			saveStatus.value = t("group_page.saved");
			break;
		case 400:
			errorStore.setError(flattenApiErrors(await response.json()));
			errorStore.showErrorModal = true;
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		case 404:
			await router.push({name: "not-found"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

async function deleteGroup(): Promise<void> {
	isDeleting.value = true;
	const response = await safeFetch(url, {method: "DELETE", headers: headers()});
	isDeleting.value = false;
	showDeleteModal.value = false;

	switch (response.status) {
		case 204:
		case 404:
			await router.push("/settings/group/");
			break;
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

onMounted(loadGroup);
</script>

<template>
	<WlkCard class="group-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("group_page.title") }}</h1>
			<RouterLink to="/settings/group/">{{ t("group_page.back") }}</RouterLink>
		</WlkCardHeader>

		<p v-if="isProtected" class="protected-note" role="note">{{ t("group_page.protected") }}</p>

		<template v-if="loaded !== null">
			<WlkTextInput
				:label="t('group_page.name')"
				:disabled="isReadOnly"
				:validationRules="[required(), maxLength(50)]"
				v-model="nameModel"
				v-on:change="(event: { isValid: boolean }) => (isFormValid = event.isValid)"
			/>
			<WlkSelect
				:label="t('group_page.parent')"
				:options="parentOptions"
				:disabled="isReadOnly"
				v-model="parentModel"
			/>

			<WlkCardFooter>
				<WlkButton
					v-if="canDelete && !isProtected"
					class="danger delete-button"
					v-on:click="showDeleteModal = true"
				>
					{{ t("group_page.button_delete") }}
				</WlkButton>
				<WlkButton
					v-if="!isReadOnly"
					class="primary save-button"
					:is-action-running="isSubmitting"
					:disabled="!isFormValid"
					v-on:click="saveGroup"
				>
					<template v-slot:default>{{ t("group_page.button_update") }}</template>
					<template v-slot:action-state>{{ t("group_page.button_updating") }}</template>
				</WlkButton>
			</WlkCardFooter>
			<p v-if="saveStatus !== ''" class="save-status" role="status">{{ saveStatus }}</p>

			<section class="members" :aria-label="t('group_page.members')">
				<h2>{{ t("group_page.members") }}</h2>
				<UserGroupList
					:filter="{group: id}"
					show-user
					show-permission-set
					:can-edit="canSetLeader"
					:can-delete="canUnassign"
					:refresh-key="refreshKey"
				/>
				<AddUserGroup v-if="canAssign" :preset="{group: id}" v-on:added="refreshKey++"/>
			</section>
		</template>

		<ConfirmDeleteModal
			v-if="showDeleteModal"
			:title="t('group_page.delete_title')"
			:message="t('group_page.delete_message')"
			:is-deleting="isDeleting"
			v-on:cancel="showDeleteModal = false"
			v-on:confirm="deleteGroup"
		/>
	</WlkCard>
</template>

<style scoped>
.group-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.save-status, .protected-note {
		font-size: 0.85rem;
	}

	.members {
		margin-top: 2rem;
	}
}
</style>
