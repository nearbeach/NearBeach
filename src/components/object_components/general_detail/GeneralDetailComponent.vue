<script setup lang="ts">
import {onMounted, ref, computed} from 'vue';
import {maxLength, minLength, required, WlkButton, WlkCard, WlkCardHeader, WlkRichText, WlkTextInput} from 'whelk-ui';
import {useObjectStore} from "@/stores/object/object.ts";
import {useRoute} from "vue-router";
import {useI18n} from "petite-vue-i18n";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import type {ObjectInterface} from "@/utils/interfaces/stores/ObjectInterface.ts";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";

// Define i18n
const {t} = useI18n()

// Define router
const route = useRoute();

// Define refs
const updateState = ref("normal");

// Define stores
const errorStore = useErrorStore();
const objectStore = useObjectStore();
const permissionStore = usePermissionStore();

// Define data
const fieldValidation: Record<string, boolean> = {
	"titleModel": false,
};

const parentDestination: Record<string, string> = {
	"change_task": "request_for_change",
	"kanban_card": "kanban_board",
	"requirement_item": "requirement",
}

// Define onMount
onMounted(async () => {
	// Clear the source
	objectStore.$reset();

	// Get the object id
	const id: string | string[] | undefined = route.params.id;
	const parent_id: string | string[] | number = route.params.parentId ?? 0;
	const destination: unknown = route.meta.destination;
	if (typeof (id) !== 'string' || isNaN(parseInt(id))) {
		errorStore.setError("Invalid id");
		router.push({name: "bad-request"});
		return;
	}
	if (parseInt(id) !== parseFloat(id)) {
		errorStore.setError("Invalid id - not set as an integer");
		router.push({name: "bad-request"});
		// id is not an int
		return;
	}
	if (typeof (destination) !== 'string') {
		errorStore.setError("Invalid destination");
		router.push({name: "bad-request"});
		return;
	}

	// Check to see if we are a child object
	const parent_destination: string = parentDestination[destination] ?? "";
	const url = parent_destination === ""
		? `/api/v1/${destination}/${id}/`
		: `/api/v1/${parent_destination}/${parent_id}/${destination}/${id}/`;

	// Fetch the object
	try {
		const response = await fetch(
			url,
			{
				method: "GET",
				headers: {
					"Content-Type": "application/json",
					"X-CSRFTOKEN": getCsrfToken(),
				}
			}
		);

		switch (response.status) {
			case 200: {
				// Get data
				const data: ObjectInterface = await response.json();
				data.destination = destination;
				data.is_loaded = true;
				data.parent_destination = parent_destination;
				data.parent_id = isNaN(parseInt(parent_id.toString())) ? 0 : parseInt(parent_id.toString());

				// Patch
				objectStore.$patch(data);

				// Calculate permissions
				const group_list = data.group_list ?? data.parent_group_list ?? [];
				const current_group_ids = new Set(group_list.map(x => x.id));
				permissionStore.SetCurrentObjectPermissions(
					parent_destination === "" ? destination : parent_destination,
					current_group_ids
				);
				break;
			}
			case 403:
				// Use does not have access to the object
				await router.push({name: "forbidden"});
				break;
			case 404:
				// Object does not exist
				await router.push({name: "not-found"});
				break;
			default:
				// Assuming a 500 error
				errorStore.setError(response);
				await router.push({name: "server-error"});
				break;
		}
	} catch (error) {
		errorStore.setError(error);
		await router.push({name: "server-error"});
	}
});

// Define computed
const isUpdateButtonDisabled = computed(() => {
	return updateState.value !== "normal";
});

const renderUpdateButton = computed(() => {
	switch (updateState.value) {
		case "error":
			return t("general_detail_component.update_error");
		case "updated":
			return t("general_detail_component.updated");
		case "updating":
			return t("general_detail_component.updating");
		default:
			return t("general_detail_component.update");
	}
});

// Define functions
async function updateData() {
	// Notify the user of the state change
	updateState.value = "updating"

	try {
		const response = await fetch(
			getObjectUrl(""),
			{
				method: "PATCH",
				body: JSON.stringify({
					title: objectStore.title,
					description: objectStore.description,
				}),
				headers: {
					"Content-Type": "application/json",
					"X-CSRFTOKEN": getCsrfToken(),
				}
			}
		);

		switch (response.status) {
			case 200:
				updateState.value = "updated";
				break;
			case 400: {
				// Get error data and stringify
				const data = await response.json();
				const errorString = Object.entries(data)
					.map(([key, value]) => `${key}: ${value}`)
					.join(", ");

				// Set error modal
				updateState.value = "error";
				errorStore.setError(`${response.status} - ${response.statusText} | ${errorString}`);
				errorStore.showErrorModal = true;
				break;
			}
			case 403:
				// User does not have access to the object
				updateState.value = "error";
				errorStore.setError(t("general_detail_component.error_forbidden"));
				errorStore.showErrorModal = true;
				break;
			default: {
				// Get error data and stringify
				const data = await response.json();

				// Set error modal
				updateState.value = "error";
				errorStore.setError(`${response.status} - ${response.statusText} | ${data}`);
				errorStore.showErrorModal = true;
				break;
			}
		}
	} catch (error) {
		// Network failure - let the user know and allow them to try again
		updateState.value = "error";
		errorStore.setError(error);
		errorStore.showErrorModal = true;
	}

	setTimeout(() => {
		updateState.value = "normal";
	}, 2000);
}
</script>

<template>
	<WlkCard class="general-details">
		<WlkCardHeader>
			<h1 id="main-title">{{ t(`general_detail_component.${objectStore.destination}_details`) }}</h1>
			<p class="sub-text">
				{{ t(`general_detail_component.${objectStore.destination}_sub_text`) }}
				<br/>
				<RouterLink v-if="objectStore.destination === 'requirement_item'"
					:to="`/requirement/${objectStore.parent_id}/`"
				>
					Back to requirement
				</RouterLink>
			</p>
		</WlkCardHeader>
		<WlkTextInput
			v-model="objectStore.title"
			:label="t('general_detail_component.title')"
			:validationRules="[required(), maxLength(255), minLength(5)]"
			:placeholderText="t(`general_detail_component.${objectStore.destination}_title_placeholder`)"
			v-on:change="(event: { isValid: boolean }) => (fieldValidation['titleModel'] = event.isValid)"
		/>
		<WlkRichText
			v-model="objectStore.description"
			:label="t('general_detail_component.description')"
			:placeholderText="t(`general_detail_component.${objectStore.destination}_description_placeholder`)"
		/>

		<WlkButton
			v-if="permissionStore.currentObjectPermissions.currentObject > 1"
			class="primary"
			:disabled="isUpdateButtonDisabled"
			v-on:click="updateData"
		>
			{{ renderUpdateButton }}
		</WlkButton>
	</WlkCard>

</template>

<style scoped>
.general-details {
	padding: 0 0.5rem;

	@media (--medium-screen) {
		padding: 0.5rem 1rem;
	}

	@media (--large-screen) {
		padding: 0.5rem 1rem;
	}

	> button {
		margin: 1rem 0 0.75rem 0;
	}
}

.sub-text > a {
	font-size: 0.875rem;
	font-weight: bold;
	color: var(--secondary);
}
</style>
