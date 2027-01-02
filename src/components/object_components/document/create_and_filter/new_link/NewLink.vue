<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import {required, WlkButton, WlkModalFooter, WlkTextInput, url} from "whelk-ui";
import {computed, ref} from "vue";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useDocumentationStore} from "@/stores/documentation/documentation.ts";
import type {DocumentItemInterface} from "@/utils/interfaces/documents/DocumentItemInterface.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";
import {failedValidation} from "@/composables/failedValidation.ts";

// Define i18n
const {t} = useI18n();

// Define emits
const emit = defineEmits(["closeModal"]);

// Define object store
const documentationStore = useDocumentationStore();
const errorStore = useErrorStore();

// Define refs
const descriptionModel = ref("");
const isButtonDisabled = ref(true);
const newLinkModel = ref("");

// Define data
const fieldValidation: Record<string, boolean> = {
	newLinkModel: false,
};

// Define function
async function createNewLink() {
	if (failedValidation(fieldValidation)) {
		// Nothing to do
		return;
	}

	// Define parent folder id
	const parent_folder_id = documentationStore.currentFolderId === 0 ? null : documentationStore.currentFolderId;

	// Create the body
	const body = {
		description: descriptionModel.value,
		type: "link",
		url_location: newLinkModel.value,
		parent_folder_id,
	}

	const response = await safeFetch(
		getObjectUrl("documents"),
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify(body),
		},
	)

	switch (response.status) {
		case 201: {
			const data = await response.json();

			// Handle parent folder id
			let parent_folder_id: number | null = parseInt(data.parent_folder_id);
			parent_folder_id = Number.isNaN(parent_folder_id) ? null : parent_folder_id;

			// Set the link
			const link: DocumentItemInterface = {
				description: data.description.toString(),
				key: data.key.toString(),
				parent_folder_id,
				url_location: data.url_location.toString(),
				document: null,
				folder: null,
			}
			documentationStore.documents.push(link);

			// Clear the model data
			descriptionModel.value = "";
			newLinkModel.value = "";
			break;
		}
		case 403:
			errorStore.setError(t("general_detail_component.error_forbidden"));
			errorStore.showErrorModal = true;
			break;
		default:
			errorStore.setError(response.statusText);
			errorStore.showErrorModal = true;
			break;
	}

	// Close modal
	emit("closeModal");
}

function updateValidation(field: string, value: boolean): void {
	// Updated the field
	fieldValidation[field] = value

	// Define if everything is filled out
	isButtonDisabled.value = Object.values(fieldValidation).some((value) => {
		return !value;
	});
}

</script>

<template>
	<WlkTextInput class="compact"
	              placeholder="https://nearbeach.org/"
	              :label="t('new_link.url')"
	              :validationRules="[required(), url()]"
	              v-model="newLinkModel"
				  v-on:change="(event: { isValid: boolean }) => (updateValidation('newLinkModel', event.isValid))"
	/>
	<WlkTextInput class="compact"
	              :label="t('new_link.description')"
	              v-model="descriptionModel"
	/>

	<WlkModalFooter class="new-link-footer">
		<WlkButton
			class="compact"
			v-on:click="emit('closeModal')"
		>
			{{ t("new_link.cancel") }}
		</WlkButton>
		<WlkButton
			class="compact primary"
			:disabled="isButtonDisabled"
			v-on:click="createNewLink"
		>
			{{ t("new_link.create_new_link") }}
		</WlkButton>
	</WlkModalFooter>
</template>

<style scoped>
.new-link-footer {
	display: flex;
	flex-direction: row;
	justify-content: space-between;
	padding-top: 1rem;
	margin-top: 0;
}
</style>