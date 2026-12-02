<script setup lang="ts">
import {maxValue, minValue, type OnChangeInterface, WlkCard, WlkNumberInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {ObjectStatus} from "@/components/object_components/object_status";
import {ObjectType} from "@/components/object_components/object_type";
import {useObjectStore} from "@/stores/object/object.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {ref} from "vue";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const storyPointsStatus = ref<string>("");
const storyPointsStatusClass = ref<string>("");
const storyPointsTimeout = ref<null | ReturnType<typeof setTimeout>>(null);
const objectStore = useObjectStore();

// Define ref
function storyPointsChanged(data: OnChangeInterface) {
	// Stop the timeout
	if (storyPointsTimeout.value !== null) {
		clearTimeout(storyPointsTimeout.value);
	}

	// If invalid, escape
	if (!data.isValid) {
		// Notify the user
		storyPointsStatus.value = t("properties_component.story_point_invalid");

		// null the timeout
		storyPointsTimeout.value = null;

		return;
	}

	// Notify the user of the change
	storyPointsStatus.value = t("properties_component.story_point_updating");

	// Set timeout - update when finished
	storyPointsTimeout.value = setTimeout(async () => {
		await storyPointsUpdate();
	}, 500);
}

async function storyPointsUpdate() {
	const body = {
		story_point: objectStore.story_point,
	}

	const response = await safeFetch(
		getObjectUrl(""),
		{
			method: "PATCH",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify(body),
		}
	);

	switch (response.status) {
		case 200:
			// Update status and check response
			storyPointsStatus.value = t("properties_component.story_point_updated");
			storyPointsStatusClass.value = "";

			setTimeout(() => {
				storyPointsStatus.value = "";
			}, 2000);
			break;
		case 403:
			storyPointsStatus.value = t("general_detail_component.error_forbidden");
			storyPointsStatusClass.value = "error";
			break;
		default:
			storyPointsStatus.value = response.statusText;
			storyPointsStatusClass.value = "error";
			break;
	}

}

</script>

<template>
	<WlkCard class="requirement-item-properties">
		<h3>{{ t("properties_component.properties") }}</h3>

		<ObjectStatus/>
		<ObjectType/>

		<WlkNumberInput
			class="story-points compact"
			v-model="objectStore.story_point"
			:label="t('properties_component.story_point')"
			:status="storyPointsStatus"
			:statusClass="storyPointsStatusClass"
			:validationRules="[minValue(0), maxValue(5)]"
			v-on:change="storyPointsChanged"
		/>
	</WlkCard>
</template>

<style scoped>
.requirement-item-properties {
	display: grid;
	grid-template-columns: minmax(0, 1fr);
	grid-column-gap: 0.5rem;
	padding: 0 0.5rem;
	margin-bottom: 0.5rem;
}
</style>