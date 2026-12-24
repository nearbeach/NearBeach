<script setup lang="ts">
import {
	WlkButton,
	WlkCard,
	WlkCardHeader,
	WlkCardFooter,
	WlkTextInput,
	WlkSelect,
	required,
	maxLength,
	minLength
} from 'whelk-ui';
import {onMounted, ref} from 'vue';
import {useI18n} from "petite-vue-i18n";
import {useRoute} from "vue-router";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import router from "@/router/router.ts";
import {failedValidation} from "@/composables/failedValidation.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {useObjectMetaDataStore} from "@/stores/object_meta_data/object_meta_data.ts";

// Define i18n
const {t} = useI18n();

// Define props
const props = defineProps({
	parentId: {
		type: String,
	}
})

// Define Route
const errorStore = useErrorStore();
const route = useRoute();

// Define Store
const objectMetaDataStore = useObjectMetaDataStore();
const permissionStore = usePermissionStore();

// Define data
const fieldValidation: Record<string, boolean> = {
	statusModel: false,
	titleModel: false,
	typeModel: false,
};

// Define Refs
const isButtonDisabled = ref<boolean>(true);
const isFormSubmitting = ref<boolean>(false);
const statusModel = ref<string>("");
const titleModel = ref<string>("");
const typeModel = ref<string>("");

// Define Functions
async function createObject(): Promise<void> {
	// Validate all the fields first
	if (failedValidation(fieldValidation)) {
		// Nothing to do
		return;
	}

	// Notify the user of the action
	isFormSubmitting.value = true;

	// Set up the form for the ajax
	const body = {
		title: titleModel.value,
		status: statusModel.value,
		type: typeModel.value,
	}

	const response = await safeFetch(
		`/api/v1/requirement/${props.parentId}/requirement_item/`,
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify(body),
		}
	);

	switch (response.status) {
		case 201: {
			// Get the data
			const data: { id: string } = await response.json();

			// Get the ID of the response and redirect the user to the new object
			await router.push(`/requirement/${props.parentId}/requirement_item/${data.id}/`);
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
		case 403: {
			await router.push({name: "forbidden"});
			break;
		}
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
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

// Define on mounted
onMounted(async () => {
	// If user does not have permission, take them to the no permission page
	// Requirement items use the requirement permission level
	const permission = permissionStore.maximumPermissions.requirement;

	if (permission <= 1) {
		// No permission
		await router.push({name: "forbidden"});
	}

	// Update the status and types
	objectMetaDataStore.updateObjectStatus("requirement_item");
	objectMetaDataStore.updateObjectTypes("requirement_item");
});
</script>

<template>
	<WlkCard class="new-requirement-item">
		<WlkCardHeader>
			<h1 id="main-title">{{ t(`new_object.title_${route.meta.destination}`) }}</h1>
			<p class="sub-text">{{ t("new_object.sub_title") }}</p>
		</WlkCardHeader>

		<WlkTextInput
			class="title"
			v-model="titleModel"
			:label="t('new_object.input_label')"
			:placeholderText="t(`new_object.placeholder_${route.meta.destination}`)"
			:validationRules="[required(), maxLength(255), minLength(5)]"
			v-on:change="(event: { isValid: boolean }) => (updateValidation('titleModel', event.isValid))"
		/>

		<div class="group-status-and-type">
			<WlkSelect
				class="status"
				optionsLabel="status"
				optionsValue="id"
				:label="t('requirement_page.status')"
				:options="objectMetaDataStore.status"
				:validationRules="[required()]"
				v-model="statusModel"
				v-on:change="(event: { isValid: boolean }) => (updateValidation('statusModel', event.isValid))"
			/>

			<WlkSelect
				class="type"
				optionsLabel="type"
				optionsValue="id"
				:label="t('requirement_page.type')"
				:options="objectMetaDataStore.type"
				:validationRules="[required()]"
				ref="group-ref"
				v-model="typeModel"
				v-on:change="(event: { isValid: boolean }) => (updateValidation('typeModel', event.isValid))"
			/>
		</div>

		<WlkCardFooter class="footer">
			<WlkButton
				class="danger"
				role="button"
				type="link"
				v-on:click="() => router.push({name: 'Requirement', params: {id: route.params.id}})"
			>
				<RouterLink :to="`/requirement/${parentId}/`">
					{{ t("new_object.button_cancel") }}
				</RouterLink>
			</WlkButton>
			<WlkButton
				class="primary"
				:is-action-running="isFormSubmitting"
				:disabled="isButtonDisabled"
				v-on:click="createObject"
			>
				<template v-slot:default>
					{{ t("new_object.button_create") }}
				</template>

				<template v-slot:action-state>
					{{ t("new_object.button_submitting")}}
				</template>
			</WlkButton>
		</WlkCardFooter>
	</WlkCard>
</template>

<style scoped>
.new-requirement-item {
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

	> .group-status-and-type {
		display: flex;
		flex-direction: column;

		@media (--small-screen) {
			flex-direction: row;
			justify-content: space-between;

			> div {
				width: calc(50% - 0.5rem);
			}
		}
	}

	> .footer {
		display: flex;
		justify-content: space-between;

		> button > a {
			text-decoration: none;
			color: inherit;
		}
	}
}
</style>
