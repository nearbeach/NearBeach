<script setup lang="ts">
import {computed, ref} from 'vue'
import {WlkButton, WlkFileUpload, WlkModalFooter, WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {useDocumentationStore} from "@/stores/documentation/documentation.ts";
import type {DocumentItemInterface} from "@/utils/interfaces/documents/DocumentItemInterface.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const documentationStore = useDocumentationStore();
const errorStore = useErrorStore();
const objectStore = useObjectStore();

// Define emits
const emit = defineEmits(["closeModal"]);

// Define refs
const documentModel = ref();
const documentNameModel = ref<string>("");

// Define computed
const isUploadDisabled = computed(() => {
	// Two conditions;
	// 1. Document Model has to have documents within it
	// 2. Document Name Model has to have a value
	return !(documentModel?.value?.length > 0) || !(documentNameModel?.value?.length > 0);
})

// Define functions
function documentChanged() {
	for (const document of documentModel.value) {
		documentNameModel.value = document?.name;
	}
}

async function uploadDocument() {
	// Set-up form data
	const body = new FormData();
	body.set("type", "document");
	body.set("description", documentNameModel.value);
	for (const document of documentModel.value) {
		body.append("document", document);
	}

	// Set parent folder id if current folder id is not 0
	if (documentationStore.currentFolderId !== 0) {
		body.set("parent_folder_id", documentationStore.currentFolderId.toString());
	}

	const response = await safeFetch(
		getObjectUrl("documents"),
		{
			method: "POST",
			headers: {
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body,
		},
	)

	// Close modal
	emit("closeModal");

	switch (response.status) {
		case 201: {
			const data: DocumentItemInterface[] = await response.json();

			// Loop through the results and add to store
			data.forEach((row: DocumentItemInterface) => {
				documentationStore.documents.push({
					description: row.description,
					key: row.key,
					parent_folder_id: row.parent_folder_id,
					url_location: null,
					document: null,
					folder: null,
				})
			});

			// Clear the models
			documentModel.value = []
			documentNameModel.value = "";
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
}
</script>

<template>
	<WlkFileUpload class="compact"
	               :label="t('upload_document.upload_document')"
	               v-model="documentModel"
	               @change="documentChanged"
	/>

	<WlkTextInput class="compact"
	              :label="t('upload_document.document_name')"
	              v-model="documentNameModel"
	/>
	<WlkModalFooter class="upload-document-footer">
		<WlkButton
			class="compact"
			v-on:click="emit('closeModal')"
		>
			{{ t("upload_document.cancel") }}
		</WlkButton>
		<WlkButton
			class="compact primary"
			:disabled="isUploadDisabled"
			v-on:click="uploadDocument()"
		>
			{{ t("upload_document.upload_document") }}
		</WlkButton>
	</WlkModalFooter>
</template>

<style scoped>
.upload-document-footer {
	display: flex;
	flex-direction: row;
	justify-content: space-between;
	padding-top: 1rem;
	margin-top: 0;
}
</style>