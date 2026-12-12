<script setup lang="ts">
import {computed, ref} from "vue";
import {WlkButton, WlkModal, WlkModalFooter, WlkModalHeader, WlkSelect} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {objectCountLabel} from "@/composables/objectCountLabel.ts";
import type {ObjectStatusAdminInterface} from "@/utils/interfaces/ObjectStatusAdminInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props and emits
const props = defineProps<{
	// The status going
	status: ObjectStatusAdminInterface,
	// Every status of this kind
	statuses: ObjectStatusAdminInterface[],
	isDeleting: boolean,
}>();
const emit = defineEmits<{
	cancel: [],
	confirm: [migrationStatusId: number],
}>();

// 0 is "nothing chosen yet" - the objects have to go somewhere, so the user has to say where
const migrationModel = ref<string | number>(0);

const options = computed(() => [
	{value: 0, label: t("object_status_page.choose_status")},
	...props.statuses
		.filter((row) => row.id !== props.status.id)
		.map((row) => ({value: row.id, label: row.status})),
]);

function confirm(): void {
	emit("confirm", Number(migrationModel.value));
}
</script>

<template>
	<!-- WlkModal stays hidden until it has the "open" class - the parent decides when to render this -->
	<WlkModal class="object-status-delete-modal open">
		<WlkModalHeader>
			<h3>{{ t("object_status_page.delete_title", {name: status.status}) }}</h3>
		</WlkModalHeader>

		<p class="warning" role="note">{{ t("object_status_page.delete_warning") }}</p>
		<p class="object-count" role="note">
			{{ t("object_status_page.in_this_status", {count: objectCountLabel(t, status.object_count)}) }}
		</p>
		<WlkSelect
			:label="t('object_status_page.migration_status')"
			:options="options"
			v-model="migrationModel"
		/>

		<WlkModalFooter>
			<WlkButton class="cancel-delete" v-on:click="emit('cancel')">{{ t("object_status_page.cancel") }}</WlkButton>
			<WlkButton
				class="danger confirm-delete"
				:is-action-running="isDeleting"
				:disabled="Number(migrationModel) === 0"
				v-on:click="confirm"
			>
				<template v-slot:default>{{ t("object_status_page.delete") }}</template>
				<template v-slot:action-state>{{ t("object_status_page.deleting") }}</template>
			</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>

<style scoped>
.object-status-delete-modal .warning, .object-status-delete-modal .object-count {
	font-size: 0.9rem;
}
</style>
