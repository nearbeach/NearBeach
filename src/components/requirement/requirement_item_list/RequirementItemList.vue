<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import {watch, onMounted, ref} from "vue";
import type {ObjectLinkInterface} from "@/utils/interfaces/ObjectLinkInterface.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {WlkRenderErrorMessage, WlkTextInput} from "whelk-ui";

// Define i18n
const {t} = useI18n();

// Define stores
const objectStore = useObjectStore();

// Define ref
const errorText = ref<string>("");
const isLoaded = ref<boolean>(false);
const requirementLinkList = ref<ObjectLinkInterface[]>([]);
const searchModel = ref<string>("");

// Watch a specific state property
watch(
	() => objectStore.is_loaded,
	async (new_value) => {
		// If object data is now loaded - fetch data
		if (new_value) {
			await loadData();
		}
	}
)

// Define onMount
onMounted(async () => {
	// Only load data if the object has loaded in
	if (objectStore.is_loaded) {
		await loadData();
	}
});

// Define computed


// Define functions
async function fetchLinkList() {
	// Fetch the required data
	const response = await safeFetch(
		`/api/v1/requirement/${objectStore.id}/requirement_item/`,
		{
			method: "GET",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
		},
	);

	// Switch case the response
	switch (response.status) {
		case 200:
			// Set object link list
			requirementLinkList.value = await response.json();
			isLoaded.value = true;
			break;
		default:
			errorText.value = `${t("link_objects.error_text")}: ${response.statusText}`;
			break;
	}
}

async function loadData() {
	// State we are loading
	isLoaded.value = false;

	try {
		await fetchLinkList();
	} catch (error) {
		errorText.value = `${t("link_objects.error_text")}: ${error instanceof Error ? error.message : String(error)}`;
	}
}
</script>

<template>
	<div class="requirement-item-list">
		<WlkRenderErrorMessage>{{ errorText }}</WlkRenderErrorMessage>
		<WlkTextInput
			class="compact"
			label="Search Items"
			v-model="searchModel"
		/>
		<div
			v-show="requirementLinkList.length === 0"
			class="empty-folder"
		>
			No Requirement Items found
		</div>

		{{requirementLinkList}}
<!--		<LinkObjectsTable-->
<!--			v-if="isLoaded"-->
<!--			ref="link-objects-table"-->
<!--			:requirementLinkList="requirementLinkList"-->
<!--			v-on:delete-object-link="deleteObjectLink"-->
<!--			v-on:update-relationship="updateRelationship"-->
<!--		/>-->
<!--		<SmallLoadingSkeleton v-else>-->
<!--			{{ t("link_objects.loading") }}-->
<!--		</SmallLoadingSkeleton>-->
<!--		<AddRelationship-->
<!--			v-if="isLoaded && permissionStore.currentObjectPermissions.currentObject > 1"-->
<!--			:object-options="filteredObjectOptions"-->
<!--			v-on:create-object-link="createObjectLink"-->
<!--		/>-->
	</div>
</template>

<style scoped>
.link-objects {
	display: flex;
	flex-direction: column;
}
</style>