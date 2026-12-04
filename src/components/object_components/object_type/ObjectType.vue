<script setup lang="ts">
import {required, WlkSelect} from "whelk-ui";
import {ref, watch} from "vue";
import {useObjectMetaDataStore} from "@/stores/object_meta_data/object_meta_data.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {useI18n} from "petite-vue-i18n";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";

// Define i18n
const {t} = useI18n()

// Define ref
const statusMessage = ref<string>("");
const typeClass = ref<string>("");
const typeModel = ref<string>("0");

// Define store
const objectMetaDataStore = useObjectMetaDataStore();
const objectStore = useObjectStore();

// Define subscribes
objectStore.$subscribe((mutation, state) => {
	if (state?.type?.id === undefined || state?.type?.id.toString() === typeModel.value.toString()) {
		// nothing needs to be done;
		return;
	}

	// update the model
	typeModel.value = state.type.id.toString();
});

// Define watchers
watch(typeModel, async (new_value) => {
	if (new_value === "0") {
		// Nothing to do
		return;
	}

	// If the new value is the same as the state - do nothing
	if (new_value === objectStore.type.id.toString()) {
		return;
	}

	// Fetch the type
	const type = objectMetaDataStore.fetchType(parseInt(new_value));
	if (type.length === 0) {
		// We have an issue
		statusMessage.value = "Error Updating";
		typeClass.value = "error";
		return;
	}

	objectStore.$patch({
		type: type[0],
	});

	statusMessage.value = t("object_type.type_updating");
	typeClass.value = "info";

	// Save data
	const response = await safeFetch(
		getObjectUrl(""),
		{
			method: "PATCH",
			body: JSON.stringify({
				type: new_value,
			}),
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
		},
	)

	switch (response.status) {
		case 200:
			statusMessage.value = t("object_type.type_success");
			typeClass.value = "success";

			setTimeout(() => {
				statusMessage.value = "";
			}, 5000);
			break;
		case 403:
			statusMessage.value = t("general_detail_component.error_forbidden");
			typeClass.value = "error";
			break;
		default:
			statusMessage.value = response.statusText;
			typeClass.value = "error";
			break;
	}
})
</script>

<template>
	<WlkSelect
		class="type compact"
		optionsLabel="type"
		optionsValue="id"
		:label="t('requirement_page.type')"
		:options="objectMetaDataStore.type"
		:status="statusMessage"
		:validationRules="[required()]"
		v-model="typeModel"
	/>
</template>