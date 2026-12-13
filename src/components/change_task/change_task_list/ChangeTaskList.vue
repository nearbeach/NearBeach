<script setup lang="ts">
import {computed, onMounted, ref, watch} from "vue";
import {useRouter} from "vue-router";
import {WlkButton} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {ChangeTaskStatus} from "@/components/change_task/change_task_status";
import {RfcStatus} from "@/utils/rfc.ts";
import type {ChangeTaskInterface} from "@/utils/interfaces/ChangeTaskInterface.ts";

// Define i18n
const {t} = useI18n();

// Define router and stores
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();
const router = useRouter();

// Define refs
const tasks = ref<ChangeTaskInterface[]>([]);
const isLoaded = ref<boolean>(false);
const hasFailed = ref<boolean>(false);

// Define computed
const rfcId = computed(() => rfcStore.rfc?.id ?? 0);
const canAdd = computed(() => {
	return rfcStore.statusValue === RfcStatus.DRAFT && permissionStore.currentObjectPermissions.currentObject > 1;
});

// Define functions
async function loadTasks(): Promise<void> {
	if (rfcId.value === 0) {
		return;
	}

	const response = await safeFetch(`/api/v1/request_for_change/${rfcId.value}/change_task/`);
	hasFailed.value = response.status !== 200;
	if (response.status === 200) {
		tasks.value = await response.json();
	}
	isLoaded.value = true;
}

function niceDate(value: string): string {
	return new Date(value).toLocaleString();
}

function userName(user: { first_name: string, last_name: string, username: string }): string {
	return `${user.first_name} ${user.last_name}`.trim() || user.username;
}

async function addTask(): Promise<void> {
	await router.push(`/request_for_change/${rfcId.value}/change_task/new`);
}

// The list follows the request for change - a new status moves the tasks too (submitting approves them)
onMounted(loadTasks);
watch(() => [rfcStore.rfc?.id, rfcStore.statusValue], loadTasks);
</script>

<template>
	<div class="change-task-list">
		<p class="instructions">{{ t("change_task.list_instructions") }}</p>

		<p v-if="hasFailed" class="error">{{ t("change_task.list_error") }}</p>
		<p v-else-if="isLoaded && tasks.length === 0" class="empty">{{ t("change_task.list_empty") }}</p>

		<div v-for="task in tasks" :key="task.id" class="change-task-row">
			<RouterLink
				class="name"
				:to="`/request_for_change/${rfcId}/change_task/${task.id}`"
			>
				{{ task.title }}
			</RouterLink>
			<span class="dates">{{ niceDate(task.start_date) }} - {{ niceDate(task.end_date) }}</span>
			<span class="people">
				{{ t("change_task.assigned_user") }}: {{ userName(task.assigned_user) }}
				| {{ t("change_task.qa_user") }}: {{ userName(task.qa_user) }}
			</span>
			<span class="status">{{ task.status.label }}</span>
			<span v-if="task.is_downtime" class="downtime">{{ t("change_task.downtime_scheduled") }}</span>
			<div v-if="task.is_blocked" class="blocked-by">
				{{ t("change_task.blocked_by") }}:
				<RouterLink
					v-for="blocker in task.blocked_by"
					:key="blocker.id"
					:to="`/request_for_change/${rfcId}/change_task/${blocker.id}`"
				>
					{{ blocker.title }}
				</RouterLink>
			</div>
			<ChangeTaskStatus
				:task="task"
				:rfc-id="rfcId"
				:rfc-status="rfcStore.statusValue"
				v-on:changed="loadTasks"
			/>
		</div>

		<WlkButton v-if="canAdd" class="primary" v-on:click="addTask">
			{{ t("change_task.new") }}
		</WlkButton>
	</div>
</template>

<style scoped>
.change-task-list {
	> .change-task-row {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
		padding: 0.5rem 0;
		border-bottom: var(--border-muted) var(--border-style) var(--border-width);

		> .name {
			font-weight: bold;
		}

		> .status {
			font-style: italic;
		}
	}
}
</style>
