<script setup lang="ts">
import {required, WlkSelect} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {ref, onMounted} from "vue";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";

// Define i18n
const {t} = useI18n();

// Define the emits
const emit = defineEmits(["updateRelationship"]);

// Define object store
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();

// Define props
const props = defineProps({
	index: {
		type: Number,
		required: true,
	},
	objectAssignmentId: {
		type: Number,
		required: true,
	},
	objectId: {
		type: Number,
		required: true,
	},
	objectType: {
		type: String,
		required: true,
	},
	relationship: {
		type: String,
		required: true,
	},
	reverseRelationship: {
		type: Boolean,
		required: true,
	},
});

// Define ref
const relationshipModel = ref<string>("");
const state = ref<string>("");

// Define constants
const relationshipList = [
	{value: "relates", label: t("relationship_link.relates")},
	{value: "blocked_by", label: t("relationship_link.blocked_by")},
	{value: "blocking", label: t("relationship_link.blocking")},
	{value: "sub_object_of", label: t("relationship_link.is_sub_object_of")},
	{value: "parent_object_of", label: t("relationship_link.parent_object_of")},
	{value: "has_duplicate", label: t("relationship_link.has_duplicate")},
	{value: "duplicate_object", label: t("relationship_link.duplicate_object")},
]

// Define on mounted
onMounted(() => {
	const relationship = props.relationship?.toLowerCase() ?? "";

	// After an edit the row holds the option value itself (e.g. "blocking")
	if (relationshipList.some((option) => option.value === relationship)) {
		relationshipModel.value = relationship;
		return;
	}

	// From the API: the stored label plus which side of the link this object is on
	switch (relationship) {
		case "block":
			relationshipModel.value = props.reverseRelationship
				? "blocked_by"
				: "blocking";
			break;
		case "duplicate":
			relationshipModel.value = props.reverseRelationship
				? "has_duplicate"
				: "duplicate_object";
			break;
		case "subobject":
			relationshipModel.value = props.reverseRelationship
				? "sub_object_of"
				: "parent_object_of";
			break;
		default:
			relationshipModel.value = "relates";
			break;
	}
});

// Define function
async function updateRelationship(): Promise<void> {
	// Escape conditions
	if (relationshipModel.value === "") {
		return;
	}

	if (props.index < 0) {
		return;
	}


	// Update the state
	state.value = t("relationship_link.relationship_updating");

	// Save data
	const response = await fetch(
		getObjectUrl("link_list", props.objectAssignmentId),
		{
			method: "PATCH",
			body: JSON.stringify({
				object_id: props.objectId,
				object_relation: relationshipModel.value,
				object_type: props.objectType,
			}),
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
		},
	);

	switch (response.status) {
		case 200:
			state.value = t("relationship_link.relationship_success");
			emit("updateRelationship", {index: props.index, link_relationship: relationshipModel.value});

			// Set timeout to response message
			setTimeout(() => {
				state.value = "";
			}, 5000);
			break;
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
	<div class="relationship-link">
		<WlkSelect
			class="relationship-link compact"
			:label="t('relationship_link.label')"
			:options="relationshipList"
			:status="state"
			:validationRules="[required()]"
			:disabled="permissionStore.currentObjectPermissions.currentObject <= 1"
			v-model="relationshipModel"
			v-on:change="updateRelationship"
		/>
	</div>
</template>
