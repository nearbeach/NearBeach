<script setup lang="ts">
import {computed, onMounted, ref} from "vue";
import {WlkButton, WlkCard, WlkTabs, type TabHeaderInterface} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {GeneralDetailComponent} from "@/components/object_components/general_detail";
import {AuditComponent} from "@/components/object_components/audit";
import {ChangeTaskBlocks} from "@/components/change_task/change_task_blocks";
import {ChangeTaskDetails} from "@/components/change_task/change_task_details";
import {ChangeTaskStatus} from "@/components/change_task/change_task_status";
import router from "@/router/router.ts";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {RfcStatus} from "@/utils/rfc.ts";

// Define i18n
const {t} = useI18n();

// Define props - the ids come from the route (/request_for_change/:parentId/change_task/:id)
const props = defineProps<{ parentId: string, id: string }>();

// Define stores
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();
const taskStore = useChangeTaskStore();

// Define variables
const tabList: TabHeaderInterface[] = [
	{label: t("change_task.blocks_tab"), for: "blocks"},
	{label: t("change_task.activity"), for: "activity"},
];

// Define refs
const confirmingDelete = ref<boolean>(false);

// Define computed
const canDelete = computed(() => {
	return rfcStore.statusValue === RfcStatus.DRAFT && permissionStore.currentObjectPermissions.currentObject > 3;
});

// Define functions
async function reload(): Promise<void> {
	await taskStore.load(parseInt(props.parentId), parseInt(props.id));
}

async function deleteTask(): Promise<void> {
	if (!confirmingDelete.value) {
		confirmingDelete.value = true;
		return;
	}

	const result = await taskStore.remove();
	switch (result.status) {
		case 204:
			await router.push(`/request_for_change/${props.parentId}`);
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			confirmingDelete.value = false;
			errorStore.setError(Object.values(result.data ?? {}).flat().join(" ") || result.status);
			errorStore.showErrorModal = true;
	}
}

onMounted(async () => {
	// The request for change decides what can still be edited, so it is read first
	const rfcStatus = await rfcStore.load(parseInt(props.parentId));
	const status = rfcStatus === 200 ? await taskStore.load(parseInt(props.parentId), parseInt(props.id)) : rfcStatus;

	switch (status) {
		case 200:
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		case 404:
			await router.push({name: "not-found"});
			break;
		default:
			errorStore.setError(status);
			await router.push({name: "server-error"});
	}
});
</script>

<template>
	<div class="change-task-page">
		<GeneralDetailComponent/>

		<WlkCard v-if="taskStore.is_loaded" class="status-card">
			<h3>{{ t("change_task.status") }}</h3>
			<p class="current-status">{{ taskStore.task?.status.label }}</p>
			<ChangeTaskStatus
				v-if="taskStore.task !== null"
				:task="taskStore.task"
				:rfc-id="parseInt(props.parentId)"
				:rfc-status="rfcStore.statusValue"
				v-on:changed="reload"
			/>
			<p v-if="taskStore.task?.is_blocked" class="blocked">{{ t("change_task.is_blocked") }}</p>
		</WlkCard>

		<ChangeTaskDetails v-if="taskStore.is_loaded"/>

		<WlkCard v-if="taskStore.is_loaded" class="extra-information">
			<WlkTabs :tabList="tabList">
				<template #blocks>
					<ChangeTaskBlocks/>
				</template>
				<template #activity>
					<AuditComponent/>
				</template>
			</WlkTabs>
		</WlkCard>

		<WlkButton v-if="canDelete" class="danger" v-on:click="deleteTask">
			{{ confirmingDelete ? t("change_task.confirm_delete") : t("change_task.delete") }}
		</WlkButton>
	</div>
</template>

<style scoped>
.change-task-page {
	max-width: var(--large-grid-width);
	margin: 0 auto;

	@media (--medium-screen) {
		padding: 0 0.5rem;
	}

	> .wlk-card, .wlk-card-component {
		margin-bottom: 1rem;
	}

	> .status-card {
		padding: 0.5rem;

		> .current-status {
			font-weight: bold;
		}
	}
}
</style>
