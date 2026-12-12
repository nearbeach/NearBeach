<script setup lang="ts">
import {computed, reactive, ref} from "vue";
import {
	email as emailRule, maxLength, minLength, required, WlkButton, WlkCard, WlkCardFooter, WlkCardHeader,
	WlkPasswordInput, WlkSwitch, WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useUserStore} from "@/stores/user/user.ts";
import type {UserAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();
const userStore = useUserStore();

// Define data
const fieldValidation = reactive<Record<string, boolean>>({
	username: false,
	email: false,
	password1: false,
	password2: false,
});

// Define refs
const emailModel = ref<string>("");
const firstNameModel = ref<string>("");
const isSubmitting = ref<boolean>(false);
const isSuperuserModel = ref<boolean>(false);
const lastNameModel = ref<string>("");
const password1Model = ref<string>("");
const password2Model = ref<string>("");
const usernameModel = ref<string>("");

// Define computed
const passwordsMatch = computed<boolean>(() => password1Model.value === password2Model.value);
const isButtonDisabled = computed<boolean>(() => {
	return !passwordsMatch.value || Object.values(fieldValidation).some((valid) => !valid);
});

// Define functions
function updateValidation(field: string, isValid: boolean): void {
	fieldValidation[field] = isValid;
}

async function createUser(): Promise<void> {
	isSubmitting.value = true;

	const response = await safeFetch(
		"/api/v1/administration/user/",
		{
			method: "POST",
			headers: {"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()},
			body: JSON.stringify({
				username: usernameModel.value,
				email: emailModel.value,
				first_name: firstNameModel.value,
				last_name: lastNameModel.value,
				password1: password1Model.value,
				password2: password2Model.value,
				is_superuser: isSuperuserModel.value,
			}),
		},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 201: {
			const data: UserAdminInterface = await response.json();
			await router.push(`/settings/user/${data.id}/`);
			break;
		}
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
</script>

<template>
	<WlkCard class="new-user">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("new_user.title") }}</h1>
			<p class="sub-text">{{ t("new_user.sub_title") }}</p>
		</WlkCardHeader>

		<WlkTextInput
			:label="t('user_page.username')"
			:validationRules="[required(), maxLength(150)]"
			v-model="usernameModel"
			v-on:change="(event: { isValid: boolean }) => updateValidation('username', event.isValid)"
		/>
		<div class="names">
			<WlkTextInput :label="t('user_page.first_name')" :validationRules="[maxLength(150)]" v-model="firstNameModel"/>
			<WlkTextInput :label="t('user_page.last_name')" :validationRules="[maxLength(150)]" v-model="lastNameModel"/>
		</div>
		<WlkTextInput
			:label="t('user_page.email')"
			:validationRules="[required(), maxLength(254), emailRule()]"
			v-model="emailModel"
			v-on:change="(event: { isValid: boolean }) => updateValidation('email', event.isValid)"
		/>
		<WlkPasswordInput
			:label="t('new_user.password')"
			:validationRules="[required(), minLength(8)]"
			v-model="password1Model"
			v-on:change="(event: { isValid: boolean }) => updateValidation('password1', event.isValid)"
		/>
		<WlkPasswordInput
			:label="t('new_user.password_again')"
			:validationRules="[required()]"
			v-model="password2Model"
			v-on:change="(event: { isValid: boolean }) => updateValidation('password2', event.isValid)"
		/>
		<p v-if="password2Model !== '' && !passwordsMatch" class="password-mismatch" role="alert">
			{{ t("new_user.passwords_differ") }}
		</p>

		<WlkSwitch
			v-if="userStore.is_superuser"
			v-model="isSuperuserModel"
			:label="t('user_page.is_superuser')"
			:on-text="t('user_page.yes')"
			:off-text="t('user_page.no')"
		/>

		<p class="group-note">{{ t("new_user.group_note") }}</p>

		<WlkCardFooter>
			<WlkButton
				class="primary"
				:is-action-running="isSubmitting"
				:disabled="isButtonDisabled"
				v-on:click="createUser"
			>
				<template v-slot:default>{{ t("new_user.button_create") }}</template>
				<template v-slot:action-state>{{ t("new_user.button_creating") }}</template>
			</WlkButton>
		</WlkCardFooter>
	</WlkCard>
</template>

<style scoped>
.new-user {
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

	.password-mismatch, .group-note {
		font-size: 0.85rem;
	}
}
</style>
