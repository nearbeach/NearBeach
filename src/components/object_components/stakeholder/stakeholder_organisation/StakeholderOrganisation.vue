<script setup lang="ts">
import {TrashIcon} from "@lucide/vue";
import {useObjectStore} from "@/stores/object/object.ts";
import AddObject from "@/components/prefab/add_object/AddObject.vue";
import {useObjectMetaDataStore} from "@/stores/object_meta_data/object_meta_data.ts";
import {ref} from "vue";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import type {OrganisationLinkInterface} from "@/utils/interfaces/stores/OrganisationLinkInterface.ts";
import {WlkRenderErrorMessage} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {getObjectUrl} from "@/composables/getObjectUrl.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const objectStore = useObjectStore();
const objectMetaDataStore = useObjectMetaDataStore();
const permissionStore = usePermissionStore();

// Define refs
const errorMessage = ref<string>("");
const organisationModel = ref<number>(0);

// Define functions
async function addOrganisation() {
	// Make sure organisation Model is not 0 or null
	if (organisationModel.value === 0 || organisationModel.value === null || organisationModel.value === undefined) {
		// Nothing to do
		return;
	}

	// Send request to backend
	const body = {
		id: organisationModel.value,
	}

	const response = await safeFetch(
		getObjectUrl("organisation"),
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify(body),
		},
	)

	// Check response status
	switch (response.status) {
		case 201: {
			// Zero out the model
			organisationModel.value = 0;

			// Set data in store
			const data: OrganisationLinkInterface = await response.json();

			// Object Store
			objectStore.customers = [];
			objectStore.organisation = data.organisation;

			// Object Data Meta Store
			objectMetaDataStore.potential_customers = data.potential_customers ?? [];
			break;
		}
		case 403:
			errorMessage.value = t("general_detail_component.error_forbidden");
			break;
		default:
			errorMessage.value = response.statusText;
			break;
	}
}

async function removeOrganisation() {
	// Backup
	const backup = objectStore.organisation;

	// Optimistically remove organisation id
	objectStore.organisation = null;

	const response = await safeFetch(
		getObjectUrl("organisation"),
		{
			method: "DELETE",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
		},
	)

	switch (response.status) {
		case 204:
			break;
		case 403:
			objectStore.organisation = backup;
			errorMessage.value = t("general_detail_component.error_forbidden");
			break;
		default:
			objectStore.organisation = backup;
			errorMessage.value = response.statusText;
			break;
	}
}
</script>

<template>
	<div class="stakeholder-organisation">
		<WlkRenderErrorMessage v-if="errorMessage !== ''">{{ errorMessage }}</WlkRenderErrorMessage>
		<p class="organisation-title"
		   v-if="objectStore?.organisation !== null"
		>
			{{ t('stakeholder_organisation.heading') }}
		</p>
		<div
			class="organisation-name"
			v-if="objectStore?.organisation !== null"
		>
			<RouterLink :to="`/organisation/${objectStore?.organisation?.id}`">
				{{ objectStore?.organisation.name }}
			</RouterLink>
			<TrashIcon
				v-on:click="removeOrganisation()"
				v-if="permissionStore.currentObjectPermissions.currentObject > 1"
				type="button"
				:aria-label="t('stakeholder_organisation.remove_organisation')"
			/>
		</div>
		<div v-else>
			<AddObject
				v-if="permissionStore.currentObjectPermissions.currentObject > 1"
				:label="t('stakeholder_organisation.organisation_label')"
				optionsLabel="name"
				optionsValue="id"
				:options="objectMetaDataStore.potential_organisations"
				v-model="organisationModel"
				@change="addOrganisation"
			/>
		</div>
	</div>
</template>

<style scoped>
.stakeholder-organisation {
	> .organisation-title {
		font-weight: bold;
		font-size: 1rem;
		margin-bottom: 0.25rem;
	}

	> p {
		font-size: 0.75rem;
		line-height: 1rem;
	}

	> .organisation-name {
		display: grid;
		grid-template-columns: [name] minmax(0, 1fr) [icon] 20px;

		> a {
			grid-area: name;
			overflow: hidden;
			white-space: nowrap;
			text-overflow: ellipsis;
			padding: 0;
			margin: 0;
			font-size: 1rem;
		}

		> svg {
			grid-area: icon;
			width: 20px;
			height: 20px;
			color: var(--border-muted);
		}

		&:hover {
			background-color: var(--primary-hover);

			> svg {
				color: black;
			}
		}
	}
}
</style>