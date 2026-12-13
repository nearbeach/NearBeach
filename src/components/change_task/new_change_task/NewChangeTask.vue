<script setup lang="ts">
import {onMounted, ref} from "vue";
import {
	maxLength,
	minLength,
	required,
	WlkButton,
	WlkCard,
	WlkCardFooter,
	WlkCardHeader,
	WlkDatetime,
	WlkSelect,
	WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import router from "@/router/router.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {loadRfcUserOptions, type UserOption} from "@/composables/loadRfcUserOptions.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";

// Define i18n
const {t} = useI18n();

// Define props - the id of the request for change the task is added to
const props = defineProps<{ parentId: string }>();

// Define stores
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();

// Define refs
const assignedModel = ref<string | number>("");
const endModel = ref<string | null>(null);
const isFormSubmitting = ref<boolean>(false);
const qaModel = ref<string | number>("");
const startModel = ref<string | null>(null);
const titleModel = ref<string>("");
const userOptions = ref<UserOption[]>([]);

// Define functions
function isFilledOut(): boolean {
	return titleModel.value.length >= 5
		&& assignedModel.value !== ""
		&& qaModel.value !== ""
		&& !!startModel.value
		&& !!endModel.value;
}

async function createChangeTask(): Promise<void> {
	if (!isFilledOut()) {
		errorStore.setError(t("change_task.fill_out"));
		errorStore.showErrorModal = true;
		return;
	}

	isFormSubmitting.value = true;

	const response = await safeFetch(
		`/api/v1/request_for_change/${props.parentId}/change_task/`,
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify({
				title: titleModel.value,
				start_date: startModel.value,
				end_date: endModel.value,
				assigned_user: assignedModel.value,
				qa_user: qaModel.value,
			}),
		},
	);

	switch (response.status) {
		case 201: {
			const data: { id: number } = await response.json();
			await router.push(`/request_for_change/${props.parentId}/change_task/${data.id}`);
			break;
		}
		case 400: {
			// Stay on the page so the user can fix it
			const data: Record<string, string[]> = await response.json();
			errorStore.setError(Object.values(data).flat().join(" || "));
			errorStore.showErrorModal = true;
			break;
		}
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

	isFormSubmitting.value = false;
}

onMounted(async () => {
	// Change tasks use the request for change permission level
	if (permissionStore.maximumPermissions.request_for_change <= 1) {
		await router.push({name: "forbidden"});
		return;
	}

	userOptions.value = await loadRfcUserOptions(props.parentId);
});
</script>

<template>
	<WlkCard class="new-change-task">
		<WlkCardHeader>
			<h1 id="main-title">{{ t("change_task.new_title") }}</h1>
			<p class="sub-text">
				{{ t("change_task.new_sub_title") }}
				<br/>
				<RouterLink :to="`/request_for_change/${props.parentId}`">
					{{ t("change_task.back_to_request_for_change") }}
				</RouterLink>
			</p>
		</WlkCardHeader>

		<WlkTextInput
			v-model="titleModel"
			:label="t('change_task.title')"
			:placeholderText="t('change_task.title_placeholder')"
			:validationRules="[required(), maxLength(255), minLength(5)]"
		/>
		<WlkDatetime v-model="startModel" :label="t('change_task.start_date')"/>
		<WlkDatetime v-model="endModel" :label="t('change_task.end_date')"/>
		<WlkSelect
			v-model="assignedModel"
			:label="t('change_task.assigned_user')"
			:options="userOptions"
			:validationRules="[required()]"
		/>
		<WlkSelect
			v-model="qaModel"
			:label="t('change_task.qa_user')"
			:options="userOptions"
			:validationRules="[required()]"
		/>

		<WlkCardFooter>
			<WlkButton
				class="primary"
				:is-action-running="isFormSubmitting"
				v-on:click="createChangeTask"
			>
				<template v-slot:default>{{ t("new_object.button_create") }}</template>
				<template v-slot:action-state>{{ t("new_object.button_submitting") }}</template>
			</WlkButton>
		</WlkCardFooter>
	</WlkCard>
</template>

<style scoped>
.new-change-task {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	@media (--large-screen) {
		padding: 1rem 2rem;
	}
}
</style>
