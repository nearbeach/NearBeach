<script setup lang="ts">
import {computed, ref} from "vue";
import {
	maxLength, required, WlkButton, WlkModal, WlkModalFooter, WlkModalHeader, WlkSelect, WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {HIGHER_ORDER_STATUSES} from "@/utils/administration.ts";
import type {
	ObjectStatusAdminInterface,
	ObjectStatusPayloadInterface,
} from "@/utils/interfaces/ObjectStatusAdminInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props and emits
const props = defineProps<{
	// The status being edited - leave out to add one
	status?: ObjectStatusAdminInterface,
	// Every status of this kind, to catch a name already taken
	statuses: ObjectStatusAdminInterface[],
	// The longest name this kind of object allows
	nameMaxLength: number,
	isSaving: boolean,
}>();
const emit = defineEmits<{
	cancel: [],
	save: [payload: ObjectStatusPayloadInterface],
}>();

// Define refs
const higherOrderModel = ref<string>(props.status?.higher_order_status.value ?? "Normal");
const isNameValid = ref<boolean>(props.status !== undefined);
const nameModel = ref<string>(props.status?.status ?? "");

// Define computed
const options = computed(() => HIGHER_ORDER_STATUSES.map((value) => ({
	value,
	label: t(`object_status_page.higher_order_${value.toLowerCase()}`),
})));

const isDuplicate = computed<boolean>(() => {
	const wanted = nameModel.value.trim().toLowerCase();

	return props.statuses.some((row) => row.id !== props.status?.id && row.status.toLowerCase() === wanted);
});

const canSave = computed<boolean>(() => isNameValid.value && !isDuplicate.value && nameModel.value.trim() !== "");

// Define functions
function save(): void {
	emit("save", {status: nameModel.value.trim(), higher_order_status: higherOrderModel.value});
}
</script>

<template>
	<!-- WlkModal stays hidden until it has the "open" class - the parent decides when to render this -->
	<WlkModal class="object-status-edit-modal open">
		<WlkModalHeader>
			<h3>{{ status === undefined ? t("object_status_page.add_title") : t("object_status_page.edit_title") }}</h3>
		</WlkModalHeader>

		<WlkTextInput
			:label="t('object_status_page.name')"
			:validationRules="[required(), maxLength(props.nameMaxLength)]"
			v-model="nameModel"
			v-on:change="(event: { isValid: boolean }) => (isNameValid = event.isValid)"
		/>
		<p v-if="isDuplicate" class="duplicate-name" role="alert">{{ t("object_status_page.duplicate") }}</p>

		<WlkSelect
			:label="t('object_status_page.higher_order')"
			:options="options"
			v-model="higherOrderModel"
		/>
		<p class="instructions">{{ t("object_status_page.higher_order_instructions") }}</p>

		<WlkModalFooter>
			<WlkButton class="cancel-status" v-on:click="emit('cancel')">{{ t("object_status_page.cancel") }}</WlkButton>
			<WlkButton class="primary save-status" :is-action-running="isSaving" :disabled="!canSave" v-on:click="save">
				<template v-slot:default>{{ t("object_status_page.save") }}</template>
				<template v-slot:action-state>{{ t("object_status_page.saving") }}</template>
			</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>

<style scoped>
.object-status-edit-modal {
	.instructions, .duplicate-name {
		font-size: 0.85rem;
	}

	.duplicate-name {
		color: var(--wlk-error-colour, inherit);
	}
}
</style>
