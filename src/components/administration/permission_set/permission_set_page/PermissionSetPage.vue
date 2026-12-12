<script setup lang="ts">
import {computed, onMounted, reactive, ref} from "vue";
import {useRoute} from "vue-router";
import {
	maxLength, required, WlkButton, WlkCard, WlkCardFooter, WlkCardHeader, WlkCheckBox, WlkSelect, WlkTextInput,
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
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useUserStore} from "@/stores/user/user.ts";
import {
	ADDITIVE_FIELDS,
	ADMIN_ASSIGN,
	ADMIN_PERMISSION_SET,
	ADMINISTRATION_LEVEL_FIELDS,
	OBJECT_LEVEL_FIELDS,
	PROTECTED_ID,
} from "@/utils/administration.ts";
import type {
	PermissionSetAdminInterface,
	PermissionSetFieldName,
} from "@/utils/interfaces/AdministrationInterface.ts";
import type {MaximumPermissionInterface} from "@/utils/interfaces/stores/MaximumPermissionInterface.ts";

// Define i18n
const {t} = useI18n();

// Define route and stores
const route = useRoute();
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();
const userStore = useUserStore();

const {canEdit, canDelete} = useAdministrationAccess(ADMIN_PERMISSION_SET);
const {canCreate: canAssign, canDelete: canUnassign, canEdit: canSetLeader} = useAdministrationAccess(ADMIN_ASSIGN);

// Define refs
const isDeleting = ref<boolean>(false);
const isFormValid = ref<boolean>(true);
const isSubmitting = ref<boolean>(false);
const loaded = ref<PermissionSetAdminInterface | null>(null);
const nameModel = ref<string>("");
const refreshKey = ref<number>(0);
const saveStatus = ref<string>("");
const showDeleteModal = ref<boolean>(false);
// Every level and additive field - the form edits this copy
const values = reactive<Record<string, number>>({});

const id = Number(route.params.id);
const url = `/api/v1/administration/permission_set/${id}/`;
const headers = () => ({"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()});

// Define computed
const isProtected = computed<boolean>(() => id === PROTECTED_ID);
const isReadOnly = computed<boolean>(() => isProtected.value || !canEdit.value);

const levelLabels = computed(() => [0, 1, 2, 3, 4].map((level) => t(`permission_level.${level}`)));

function levelOptions(field: PermissionSetFieldName) {
	// Nobody can hand out more administration than they hold themselves - the API refuses it, so do not offer it
	const isAdministration = (ADMINISTRATION_LEVEL_FIELDS as readonly string[]).includes(field);
	const own = userStore.is_superuser
		? 4
		: permissionStore.maximumPermissions[field as keyof MaximumPermissionInterface] ?? 0;

	return levelLabels.value.map((label, level) => ({
		value: level,
		label,
		optGroup: "",
		disabled: isAdministration && level > own && level !== loaded.value?.[field],
	}));
}

// Define functions
function fill(permissionSet: PermissionSetAdminInterface): void {
	loaded.value = permissionSet;
	nameModel.value = permissionSet.name;
	for (const field of [...ADMINISTRATION_LEVEL_FIELDS, ...OBJECT_LEVEL_FIELDS, ...ADDITIVE_FIELDS]) {
		values[field] = permissionSet[field];
	}
}

async function loadPermissionSet(): Promise<void> {
	const response = await safeFetch(url, {method: "GET", headers: headers()});

	switch (response.status) {
		case 200:
			fill(await response.json());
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

async function savePermissionSet(): Promise<void> {
	isSubmitting.value = true;
	saveStatus.value = "";

	const response = await safeFetch(
		url,
		{method: "PATCH", headers: headers(), body: JSON.stringify({name: nameModel.value, ...values})},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 200:
			fill(await response.json());
			saveStatus.value = t("permission_set_page.saved");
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

async function deletePermissionSet(): Promise<void> {
	isDeleting.value = true;
	const response = await safeFetch(url, {method: "DELETE", headers: headers()});
	isDeleting.value = false;
	showDeleteModal.value = false;

	switch (response.status) {
		case 204:
		case 404:
			await router.push("/settings/permission_set/");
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

onMounted(loadPermissionSet);
</script>

<template>
	<WlkCard class="permission-set-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("permission_set_page.title") }}</h1>
			<RouterLink to="/settings/permission_set/">{{ t("permission_set_page.back") }}</RouterLink>
		</WlkCardHeader>

		<p v-if="isProtected" class="protected-note" role="note">{{ t("permission_set_page.protected") }}</p>

		<template v-if="loaded !== null">
			<WlkTextInput
				:label="t('permission_set_page.name')"
				:disabled="isReadOnly"
				:validationRules="[required(), maxLength(255)]"
				v-model="nameModel"
				v-on:change="(event: { isValid: boolean }) => (isFormValid = event.isValid)"
			/>

			<fieldset class="administration-levels">
				<legend>{{ t("permission_set_page.administration") }}</legend>
				<WlkSelect
					v-for="field in ADMINISTRATION_LEVEL_FIELDS"
					:key="field"
					:label="t(`permission_set_field.${field}`)"
					:options="levelOptions(field)"
					:disabled="isReadOnly"
					v-model="values[field]"
				/>
			</fieldset>

			<fieldset class="object-levels">
				<legend>{{ t("permission_set_page.objects") }}</legend>
				<WlkSelect
					v-for="field in OBJECT_LEVEL_FIELDS"
					:key="field"
					:label="t(`permission_set_field.${field}`)"
					:options="levelOptions(field)"
					:disabled="isReadOnly"
					v-model="values[field]"
				/>
			</fieldset>

			<fieldset class="additive-permissions">
				<legend>{{ t("permission_set_page.additive") }}</legend>
				<p class="instructions">{{ t("permission_set_page.additive_instructions") }}</p>
				<WlkCheckBox
					v-for="field in ADDITIVE_FIELDS"
					:key="field"
					:label="t(`permission_set_field.${field}`)"
					:id="`additive-${field}`"
					:disabled="isReadOnly"
					:model-value="values[field] === 1"
					v-on:update:model-value="(checked: boolean) => (values[field] = checked ? 1 : 0)"
				/>
			</fieldset>

			<WlkCardFooter>
				<WlkButton
					v-if="canDelete && !isProtected"
					class="danger delete-button"
					v-on:click="showDeleteModal = true"
				>
					{{ t("permission_set_page.button_delete") }}
				</WlkButton>
				<WlkButton
					v-if="!isReadOnly"
					class="primary save-button"
					:is-action-running="isSubmitting"
					:disabled="!isFormValid"
					v-on:click="savePermissionSet"
				>
					<template v-slot:default>{{ t("permission_set_page.button_update") }}</template>
					<template v-slot:action-state>{{ t("permission_set_page.button_updating") }}</template>
				</WlkButton>
			</WlkCardFooter>
			<p v-if="saveStatus !== ''" class="save-status" role="status">{{ saveStatus }}</p>

			<section class="members" :aria-label="t('permission_set_page.members')">
				<h2>{{ t("permission_set_page.members") }}</h2>
				<UserGroupList
					:filter="{permission_set: id}"
					show-user
					show-group
					:can-edit="canSetLeader"
					:can-delete="canUnassign"
					:refresh-key="refreshKey"
				/>
				<AddUserGroup v-if="canAssign" :preset="{permission_set: id}" v-on:added="refreshKey++"/>
			</section>
		</template>

		<ConfirmDeleteModal
			v-if="showDeleteModal"
			:title="t('permission_set_page.delete_title')"
			:message="t('permission_set_page.delete_message')"
			:is-deleting="isDeleting"
			v-on:cancel="showDeleteModal = false"
			v-on:confirm="deletePermissionSet"
		/>
	</WlkCard>
</template>

<style scoped>
.permission-set-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	fieldset {
		border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
		border-radius: var(--wlk-border-radius);
		margin: 1rem 0;
		padding: 0.5rem 0.75rem;
	}

	.instructions, .save-status, .protected-note {
		font-size: 0.85rem;
	}

	.members {
		margin-top: 2rem;
	}
}
</style>
