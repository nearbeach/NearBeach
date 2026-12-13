<script setup lang="ts">
import {computed, ref} from "vue";
import {WlkButton} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {CHANGE_TASK_CLOSING, CHANGE_TASK_TRANSITIONS, RfcStatus} from "@/utils/rfc.ts";
import type {ChangeTaskInterface} from "@/utils/interfaces/ChangeTaskInterface.ts";

// Define props - the task and the status of the request for change it belongs to
const props = defineProps<{
	task: ChangeTaskInterface,
	rfcId: number,
	rfcStatus: number,
}>();

// Define emits - the new task, when the move worked
const emit = defineEmits<{ (event: "changed"): void }>();

// Define i18n
const {t} = useI18n();

// Define stores
const permissionStore = usePermissionStore();

// Define refs
const isBusy = ref<boolean>(false);
const confirming = ref<number | null>(null);
const errorMessage = ref<string>("");

// Define computed - tasks only move while the request for change runs, and not while something blocks them
const nextStatuses = computed(() => {
	if (
		props.rfcStatus !== RfcStatus.STARTED
		|| permissionStore.currentObjectPermissions.currentObject < 2
		|| props.task.is_blocked
	) {
		return [];
	}
	return CHANGE_TASK_TRANSITIONS[props.task.status.value] ?? [];
});

// Define functions
async function move(status: number): Promise<void> {
	// Finishing or failing a task can not be undone - ask once more
	if (CHANGE_TASK_CLOSING.includes(status) && confirming.value !== status) {
		confirming.value = status;
		return;
	}

	confirming.value = null;
	isBusy.value = true;
	errorMessage.value = "";

	const response = await safeFetch(
		`/api/v1/request_for_change/${props.rfcId}/change_task/${props.task.id}/status/`,
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify({status}),
		},
	);

	if (response.status === 200) {
		emit("changed");
	} else if ([400, 423].includes(response.status)) {
		const data: Record<string, string[]> = await response.json();
		errorMessage.value = Object.values(data).flat().join(" ");
	} else if (response.status === 403) {
		errorMessage.value = t("request_for_change.error_forbidden");
	} else {
		errorMessage.value = response.statusText;
	}

	isBusy.value = false;
}
</script>

<template>
	<div class="change-task-status">
		<WlkButton
			v-for="status in nextStatuses"
			:key="status"
			:class="confirming === status ? 'danger' : ''"
			:disabled="isBusy"
			v-on:click="move(status)"
		>
			{{ confirming === status ? t("change_task.confirm") : t(`request_for_change.move_to_${status}`) }}
		</WlkButton>
		<p v-if="errorMessage !== ''" class="error">{{ errorMessage }}</p>
	</div>
</template>

<style scoped>
.change-task-status {
	display: flex;
	flex-wrap: wrap;
	gap: 0.5rem;

	> .error {
		width: 100%;
		margin: 0;
		color: var(--text-error, inherit);
	}
}
</style>
