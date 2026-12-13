<script setup lang="ts">
import {computed, onMounted, ref, watch} from "vue";
import {
	maxLength,
	WlkButton,
	WlkCard,
	WlkCardHeader,
	WlkDatetime,
	WlkRenderErrorMessage,
	WlkSelect,
	WlkSwitch,
	WlkTextInput,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {loadRfcUserOptions, type UserOption} from "@/composables/loadRfcUserOptions.ts";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {RfcStatus} from "@/utils/rfc.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();
const taskStore = useChangeTaskStore();

// Define refs - selects need a string/number, so "" is "not set"
const assignedModel = ref<string | number>("");
const buttonState = ref<"normal" | "updating" | "updated" | "error">("normal");
const downtimeModel = ref<boolean>(false);
const endModel = ref<string | null>(null);
const errorMessage = ref<string>("");
const qaModel = ref<string | number>("");
const requiredByModel = ref<string>("");
const startModel = ref<string | null>(null);
const userOptions = ref<UserOption[]>([]);

// Define computed - the run sheet can only be changed while the request for change is a draft
const canEdit = computed(() => {
	return rfcStore.statusValue === RfcStatus.DRAFT && permissionStore.currentObjectPermissions.currentObject > 1;
});
const buttonLabel = computed(() => t(`request_for_change.save_${buttonState.value}`));

// Define functions
function fillModels(): void {
	const task = taskStore.task;
	if (task === null) {
		return;
	}

	assignedModel.value = task.assigned_user.id;
	qaModel.value = task.qa_user.id;
	startModel.value = task.start_date;
	endModel.value = task.end_date;
	requiredByModel.value = task.required_by;
	downtimeModel.value = task.is_downtime;
}

async function save(): Promise<void> {
	buttonState.value = "updating";
	errorMessage.value = "";

	const result = await taskStore.patch({
		assigned_user: assignedModel.value,
		qa_user: qaModel.value,
		start_date: startModel.value,
		end_date: endModel.value,
		required_by: requiredByModel.value,
		is_downtime: downtimeModel.value,
	});
	switch (result.status) {
		case 200:
			buttonState.value = "updated";
			break;
		case 400:
			buttonState.value = "error";
			errorMessage.value = Object.entries(result.data ?? {})
				.map(([field, messages]) => `${field}: ${[messages].flat().join(" ")}`)
				.join(" | ");
			break;
		case 403:
			buttonState.value = "error";
			errorStore.setError(t("request_for_change.error_forbidden"));
			errorStore.showErrorModal = true;
			break;
		default:
			buttonState.value = "error";
			errorStore.setError(result.status);
			errorStore.showErrorModal = true;
	}

	setTimeout(() => {
		buttonState.value = "normal";
	}, 2000);
}

watch(() => taskStore.task, fillModels, {immediate: true});

onMounted(async () => {
	userOptions.value = await loadRfcUserOptions(taskStore.parent_id);
});
</script>

<template>
	<WlkCard class="change-task-details">
		<WlkCardHeader>
			<h2>{{ t("change_task.details_title") }}</h2>
			<p class="sub-text">{{ t("change_task.details_sub_text") }}</p>
		</WlkCardHeader>

		<div class="grid">
			<WlkDatetime v-model="startModel" :disabled="!canEdit" :label="t('change_task.start_date')"/>
			<WlkDatetime v-model="endModel" :disabled="!canEdit" :label="t('change_task.end_date')"/>
			<WlkSelect
				v-model="assignedModel"
				:disabled="!canEdit"
				:label="t('change_task.assigned_user')"
				:options="userOptions"
			/>
			<WlkSelect
				v-model="qaModel"
				:disabled="!canEdit"
				:label="t('change_task.qa_user')"
				:options="userOptions"
			/>
			<WlkTextInput
				v-model="requiredByModel"
				:disabled="!canEdit"
				:label="t('change_task.required_by')"
				:validationRules="[maxLength(255)]"
			/>
			<WlkSwitch
				v-model="downtimeModel"
				:label="t('change_task.is_downtime')"
				:onText="t('change_task.downtime_yes')"
				:offText="t('change_task.downtime_no')"
			/>
		</div>

		<WlkRenderErrorMessage v-if="errorMessage !== ''">{{ errorMessage }}</WlkRenderErrorMessage>

		<WlkButton v-if="canEdit" class="primary" :disabled="buttonState !== 'normal'" v-on:click="save">
			{{ buttonLabel }}
		</WlkButton>
	</WlkCard>
</template>

<style scoped>
.change-task-details {
	padding: 0 0.5rem;

	@media (--medium-screen) {
		padding: 0.5rem 1rem;
	}

	> .grid {
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		grid-column-gap: 1rem;

		@media (--medium-screen) {
			grid-template-columns: repeat(2, minmax(0, 1fr));
		}
	}
}
</style>
