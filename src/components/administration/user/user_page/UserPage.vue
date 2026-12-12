<script setup lang="ts">
import {computed, onMounted, ref} from "vue";
import {useRoute} from "vue-router";
import {
	email as emailRule, maxLength, minLength, required, WlkButton, WlkCard, WlkCardFooter, WlkCardHeader, WlkModal,
	WlkModalFooter, WlkModalHeader, WlkPasswordInput, WlkSwitch, WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import AddUserGroup from "@/components/administration/shared/add_user_group/AddUserGroup.vue";
import UserGroupList from "@/components/administration/shared/user_group_list/UserGroupList.vue";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useAdministrationAccess} from "@/composables/useAdministrationAccess.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useUserStore} from "@/stores/user/user.ts";
import {ADMIN_ASSIGN, ADMIN_USER} from "@/utils/administration.ts";
import type {UserAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define route and stores
const route = useRoute();
const errorStore = useErrorStore();
const userStore = useUserStore();

const {canEdit} = useAdministrationAccess(ADMIN_USER);
const {canCreate: canAssign, canDelete: canUnassign, canEdit: canSetLeader} = useAdministrationAccess(ADMIN_ASSIGN);

// Define refs
const emailModel = ref<string>("");
const firstNameModel = ref<string>("");
const isActiveModel = ref<boolean>(true);
const isFormValid = ref<boolean>(true);
const isResetting = ref<boolean>(false);
const isSubmitting = ref<boolean>(false);
const isSuperuserModel = ref<boolean>(false);
const lastNameModel = ref<string>("");
const loaded = ref<UserAdminInterface | null>(null);
const newPassword1 = ref<string>("");
const newPassword2 = ref<string>("");
const refreshKey = ref<number>(0);
const saveStatus = ref<string>("");
const showPasswordModal = ref<boolean>(false);

const id = Number(route.params.id);
const url = `/api/v1/administration/user/${id}/`;
const headers = () => ({"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()});

// Define computed
const isSelf = computed<boolean>(() => userStore.id === id);
// Superusers are looked after by superusers
const isReadOnly = computed<boolean>(() => {
	return !canEdit.value || (loaded.value?.is_superuser === true && !userStore.is_superuser);
});
const passwordsMatch = computed<boolean>(() => newPassword1.value === newPassword2.value);
const fullName = computed<string>(() => {
	return `${loaded.value?.first_name ?? ""} ${loaded.value?.last_name ?? ""}`.trim() || (loaded.value?.username ?? "");
});

// Define functions
function fill(user: UserAdminInterface): void {
	loaded.value = user;
	emailModel.value = user.email;
	firstNameModel.value = user.first_name;
	isActiveModel.value = user.is_active;
	isSuperuserModel.value = user.is_superuser;
	lastNameModel.value = user.last_name;
}

async function loadUser(): Promise<void> {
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

async function saveUser(): Promise<void> {
	isSubmitting.value = true;
	saveStatus.value = "";

	const body: Record<string, unknown> = {
		first_name: firstNameModel.value,
		last_name: lastNameModel.value,
		email: emailModel.value,
		is_active: isActiveModel.value,
	};
	// Only a superuser may change it, and the API refuses a change from anyone else
	if (userStore.is_superuser) {
		body.is_superuser = isSuperuserModel.value;
	}

	const response = await safeFetch(url, {method: "PATCH", headers: headers(), body: JSON.stringify(body)});
	isSubmitting.value = false;

	switch (response.status) {
		case 200:
			fill(await response.json());
			saveStatus.value = t("user_page.saved");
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

function closePasswordModal(): void {
	showPasswordModal.value = false;
	newPassword1.value = "";
	newPassword2.value = "";
}

async function resetPassword(): Promise<void> {
	isResetting.value = true;

	const response = await safeFetch(
		`${url}password/`,
		{method: "POST", headers: headers(), body: JSON.stringify({password: newPassword1.value})},
	);
	isResetting.value = false;

	switch (response.status) {
		case 204:
			closePasswordModal();
			saveStatus.value = t("user_page.password_reset_done");
			break;
		case 400:
			// Stay open, so the user can pick a better password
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

onMounted(loadUser);
</script>

<template>
	<WlkCard class="user-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("user_page.title") }}</h1>
			<RouterLink to="/settings/user/">{{ t("user_page.back") }}</RouterLink>
		</WlkCardHeader>

		<template v-if="loaded !== null">
			<p class="user-heading"><strong>{{ fullName }}</strong> ({{ loaded.username }})</p>
			<p class="last-login">
				{{ loaded.last_login ? t("user_page.last_login", {date: new Date(loaded.last_login).toLocaleString()}) : t("user_page.never_logged_in") }}
			</p>
			<p v-if="loaded.is_superuser && !userStore.is_superuser" class="superuser-note" role="note">
				{{ t("user_page.superuser_note") }}
			</p>

			<div class="names">
				<WlkTextInput
					:label="t('user_page.first_name')"
					:disabled="isReadOnly"
					:validationRules="[maxLength(150)]"
					v-model="firstNameModel"
				/>
				<WlkTextInput
					:label="t('user_page.last_name')"
					:disabled="isReadOnly"
					:validationRules="[maxLength(150)]"
					v-model="lastNameModel"
				/>
			</div>
			<WlkTextInput
				:label="t('user_page.email')"
				:disabled="isReadOnly"
				:validationRules="[maxLength(254), emailRule()]"
				v-model="emailModel"
				v-on:change="(event: { isValid: boolean }) => (isFormValid = event.isValid)"
			/>

			<!-- WlkSwitch can not be disabled, so what can not be changed is shown as text -->
			<WlkSwitch
				v-if="!isReadOnly && !isSelf"
				v-model="isActiveModel"
				:label="t('user_page.is_active')"
				:on-text="t('user_page.yes')"
				:off-text="t('user_page.no')"
			/>
			<p v-else class="static-field is-active-field">
				<strong>{{ t("user_page.is_active") }}:</strong> {{ loaded.is_active ? t("user_page.yes") : t("user_page.no") }}
			</p>
			<template v-if="userStore.is_superuser">
				<WlkSwitch
					v-if="!isReadOnly && !isSelf"
					v-model="isSuperuserModel"
					:label="t('user_page.is_superuser')"
					:on-text="t('user_page.yes')"
					:off-text="t('user_page.no')"
				/>
				<p v-else class="static-field is-superuser-field">
					<strong>{{ t("user_page.is_superuser") }}:</strong> {{ loaded.is_superuser ? t("user_page.yes") : t("user_page.no") }}
				</p>
			</template>

			<WlkCardFooter>
				<WlkButton v-if="!isReadOnly" class="reset-password-button" v-on:click="showPasswordModal = true">
					{{ t("user_page.button_reset_password") }}
				</WlkButton>
				<WlkButton
					v-if="!isReadOnly"
					class="primary save-button"
					:is-action-running="isSubmitting"
					:disabled="!isFormValid"
					v-on:click="saveUser"
				>
					<template v-slot:default>{{ t("user_page.button_update") }}</template>
					<template v-slot:action-state>{{ t("user_page.button_updating") }}</template>
				</WlkButton>
			</WlkCardFooter>
			<p v-if="saveStatus !== ''" class="save-status" role="status">{{ saveStatus }}</p>

			<section class="permissions" :aria-label="t('user_page.permissions')">
				<h2>{{ t("user_page.permissions") }}</h2>
				<p class="group-note">{{ t("user_page.group_note") }}</p>
				<UserGroupList
					:filter="{user: id}"
					show-group
					show-permission-set
					:can-edit="canSetLeader"
					:can-delete="canUnassign"
					:refresh-key="refreshKey"
				/>
				<AddUserGroup v-if="canAssign" :preset="{user: id}" v-on:added="refreshKey++"/>
			</section>
		</template>

		<!-- WlkModal stays hidden until it has the "open" class -->
		<WlkModal v-if="showPasswordModal" class="password-modal open">
			<WlkModalHeader>{{ t("user_page.reset_password_title") }}</WlkModalHeader>
			<WlkPasswordInput
				:label="t('new_user.password')"
				:validationRules="[required(), minLength(8)]"
				v-model="newPassword1"
			/>
			<WlkPasswordInput
				:label="t('new_user.password_again')"
				:validationRules="[required()]"
				v-model="newPassword2"
			/>
			<p v-if="newPassword2 !== '' && !passwordsMatch" class="password-mismatch" role="alert">
				{{ t("new_user.passwords_differ") }}
			</p>
			<WlkModalFooter>
				<WlkButton class="cancel-password" v-on:click="closePasswordModal">
					{{ t("confirm_delete_modal.cancel") }}
				</WlkButton>
				<WlkButton
					class="primary confirm-password"
					:is-action-running="isResetting"
					:disabled="newPassword1.length < 8 || !passwordsMatch"
					v-on:click="resetPassword"
				>
					<template v-slot:default>{{ t("user_page.button_reset_password") }}</template>
					<template v-slot:action-state>{{ t("user_page.button_resetting") }}</template>
				</WlkButton>
			</WlkModalFooter>
		</WlkModal>
	</WlkCard>
</template>

<style scoped>
.user-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.names {
		display: flex;
		flex-direction: column;

		@media (--medium-screen) {
			flex-direction: row;
			gap: 1rem;

			> * {
				flex: 1;
			}
		}
	}

	.last-login, .save-status, .superuser-note, .group-note, .password-mismatch {
		font-size: 0.85rem;
	}

	.permissions {
		margin-top: 2rem;
	}
}
</style>
