<script setup lang="ts">
import {computed, onMounted, ref} from "vue";
import {
	maxLength, required, WlkButton, WlkCard, WlkCardFooter, WlkCardHeader, WlkSelect, WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {GroupAdminInterface, PagedInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();

// Define refs
const groups = ref<GroupAdminInterface[]>([]);
const isFormValid = ref<boolean>(false);
const isSubmitting = ref<boolean>(false);
const nameModel = ref<string>("");
// 0 is "no parent"
const parentModel = ref<string | number>(0);

const parentOptions = computed(() => [
	{value: 0, label: t("group_page.no_parent"), optGroup: ""},
	...groups.value.map((group) => ({value: group.id, label: group.name, optGroup: ""})),
]);

// Define functions
async function loadGroups(): Promise<void> {
	const response = await safeFetch("/api/v1/administration/group/", {method: "GET"});

	if (response.status === 200) {
		const data: PagedInterface<GroupAdminInterface> = await response.json();
		groups.value = data.results;
	} else if (response.status === 403) {
		await router.push({name: "forbidden"});
	} else {
		errorStore.setError(response.statusText);
		await router.push({name: "server-error"});
	}
}

async function createGroup(): Promise<void> {
	isSubmitting.value = true;

	const response = await safeFetch(
		"/api/v1/administration/group/",
		{
			method: "POST",
			headers: {"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()},
			body: JSON.stringify({
				name: nameModel.value,
				parent_group: Number(parentModel.value) === 0 ? null : Number(parentModel.value),
			}),
		},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 201: {
			const data: GroupAdminInterface = await response.json();
			await router.push(`/settings/group/${data.id}/`);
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

onMounted(loadGroups);
</script>

<template>
	<WlkCard class="new-group">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("new_group.title") }}</h1>
			<p class="sub-text">{{ t("new_group.sub_title") }}</p>
		</WlkCardHeader>

		<WlkTextInput
			:label="t('group_page.name')"
			:validationRules="[required(), maxLength(50)]"
			v-model="nameModel"
			v-on:change="(event: { isValid: boolean }) => (isFormValid = event.isValid)"
		/>
		<WlkSelect :label="t('group_page.parent')" :options="parentOptions" v-model="parentModel"/>

		<WlkCardFooter>
			<WlkButton
				class="primary"
				:is-action-running="isSubmitting"
				:disabled="!isFormValid"
				v-on:click="createGroup"
			>
				<template v-slot:default>{{ t("new_group.button_create") }}</template>
				<template v-slot:action-state>{{ t("new_group.button_creating") }}</template>
			</WlkButton>
		</WlkCardFooter>
	</WlkCard>
</template>

<style scoped>
.new-group {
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
