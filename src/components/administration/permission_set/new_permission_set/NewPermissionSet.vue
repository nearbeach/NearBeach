<script setup lang="ts">
import {ref} from "vue";
import {maxLength, required, WlkButton, WlkCard, WlkCardFooter, WlkCardHeader, WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {PermissionSetAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();

// Define refs
const isFormValid = ref<boolean>(false);
const isSubmitting = ref<boolean>(false);
const nameModel = ref<string>("");

// Define functions
async function createPermissionSet(): Promise<void> {
	isSubmitting.value = true;

	// The levels are set on the next page, once it exists
	const response = await safeFetch(
		"/api/v1/administration/permission_set/",
		{
			method: "POST",
			headers: {"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()},
			body: JSON.stringify({name: nameModel.value}),
		},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 201: {
			const data: PermissionSetAdminInterface = await response.json();
			await router.push(`/settings/permission_set/${data.id}/`);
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
	<WlkCard class="new-permission-set">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("new_permission_set.title") }}</h1>
			<p class="sub-text">{{ t("new_permission_set.sub_title") }}</p>
		</WlkCardHeader>

		<WlkTextInput
			:label="t('permission_set_page.name')"
			:validationRules="[required(), maxLength(255)]"
			v-model="nameModel"
			v-on:change="(event: { isValid: boolean }) => (isFormValid = event.isValid)"
		/>

		<WlkCardFooter>
			<WlkButton
				class="primary"
				:is-action-running="isSubmitting"
				:disabled="!isFormValid"
				v-on:click="createPermissionSet"
			>
				<template v-slot:default>{{ t("new_permission_set.button_create") }}</template>
				<template v-slot:action-state>{{ t("new_permission_set.button_creating") }}</template>
			</WlkButton>
		</WlkCardFooter>
	</WlkCard>
</template>

<style scoped>
.new-permission-set {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}
}
</style>
