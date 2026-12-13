<script setup lang="ts">
import {computed, reactive, ref} from "vue";
import {
	maxLength,
	required,
	WlkButton,
	WlkCardFooter,
	WlkDatetime,
	WlkSelect,
	WlkTextArea,
	WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {isoToLocalInput, localInputToIso} from "@/composables/notificationDates.ts";
import type {
	NotificationLocationType,
	NotificationPayloadInterface,
} from "@/utils/interfaces/NotificationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props and emits
const props = defineProps<{
	// Values to start from - the dates are ISO strings
	initial?: NotificationPayloadInterface,
	isSubmitting: boolean,
	submitLabel: string,
	submittingLabel: string,
}>();
const emit = defineEmits<{
	submit: [payload: NotificationPayloadInterface],
}>();

// A form that starts filled in (edit) is valid until the user says otherwise
const startsValid = props.initial !== undefined;
const fieldValidation = reactive<Record<string, boolean>>({
	header: startsValid,
	message: startsValid,
	start_date: startsValid,
	end_date: startsValid,
});

// Define refs
const headerModel = ref<string>(props.initial?.header ?? "");
const messageModel = ref<string>(props.initial?.message ?? "");
const startDateModel = ref<string | null>(isoToLocalInput(props.initial?.start_date));
const endDateModel = ref<string | null>(isoToLocalInput(props.initial?.end_date));
const locationModel = ref<string>(props.initial?.location ?? "all");

const locationOptions = computed(() => [
	{value: "all", label: t("notification_form.location_all"), optGroup: ""},
	{value: "dashboard", label: t("notification_form.location_dashboard"), optGroup: ""},
	{value: "login", label: t("notification_form.location_login"), optGroup: ""},
]);

const isEndBeforeStart = computed<boolean>(() => {
	const start = new Date(startDateModel.value ?? "");
	const end = new Date(endDateModel.value ?? "");

	return !isNaN(start.getTime()) && !isNaN(end.getTime()) && end < start;
});

const isButtonDisabled = computed<boolean>(() => {
	return isEndBeforeStart.value || Object.values(fieldValidation).some((valid) => !valid);
});

// Define functions
function updateValidation(field: string, isValid: boolean): void {
	fieldValidation[field] = isValid;
}

function submitForm(): void {
	emit("submit", {
		header: headerModel.value,
		message: messageModel.value,
		start_date: localInputToIso(startDateModel.value),
		end_date: localInputToIso(endDateModel.value),
		location: locationModel.value as NotificationLocationType,
	});
}
</script>

<template>
	<div class="notification-form">
		<WlkTextInput
			class="notification-header"
			:label="t('notification_form.header')"
			:validationRules="[required(), maxLength(255)]"
			v-model="headerModel"
			v-on:change="(event: { isValid: boolean }) => updateValidation('header', event.isValid)"
		/>

		<WlkTextArea
			class="notification-message"
			:label="t('notification_form.message')"
			:validationRules="[required()]"
			v-model="messageModel"
			v-on:change="(event: { isValid: boolean }) => updateValidation('message', event.isValid)"
		/>

		<p class="instructions">{{ t("notification_form.date_instructions") }}</p>
		<div class="notification-dates">
			<WlkDatetime
				:label="t('notification_form.start_date')"
				:validationRules="[required()]"
				v-model="startDateModel"
				v-on:change="(event: { isValid: boolean }) => updateValidation('start_date', event.isValid)"
			/>
			<WlkDatetime
				:label="t('notification_form.end_date')"
				:validationRules="[required()]"
				v-model="endDateModel"
				v-on:change="(event: { isValid: boolean }) => updateValidation('end_date', event.isValid)"
			/>
		</div>
		<p v-if="isEndBeforeStart" class="end-before-start" role="alert">
			{{ t("notification_form.end_before_start") }}
		</p>

		<p class="instructions">{{ t("notification_form.location_instructions") }}</p>
		<WlkSelect
			class="notification-location"
			:label="t('notification_form.location')"
			:options="locationOptions"
			:validationRules="[required()]"
			v-model="locationModel"
		/>

		<WlkCardFooter>
			<slot name="extra-buttons"></slot>
			<WlkButton
				class="primary"
				:is-action-running="isSubmitting"
				:disabled="isButtonDisabled"
				v-on:click="submitForm"
			>
				<template v-slot:default>{{ submitLabel }}</template>
				<template v-slot:action-state>{{ submittingLabel }}</template>
			</WlkButton>
		</WlkCardFooter>
	</div>
</template>

<style scoped>
.notification-form {
	.instructions {
		font-size: 0.85rem;
		margin: 0.75rem 0 0.25rem;
	}

	.end-before-start {
		color: var(--wlk-error-colour, inherit);
		font-size: 0.85rem;
	}

	.notification-dates {
		display: flex;
		flex-direction: column;
		gap: 0.5rem;

		@media (--medium-screen) {
			flex-direction: row;

			> * {
				flex: 1;
			}
		}
	}
}
</style>
