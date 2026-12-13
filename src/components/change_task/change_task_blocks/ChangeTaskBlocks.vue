<script setup lang="ts">
import {computed, onMounted, ref, watch} from "vue";
import {TrashIcon} from "@lucide/vue";
import {WlkButton, WlkRenderErrorMessage, WlkSelect} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {RfcStatus} from "@/utils/rfc.ts";
import type {ChangeTaskInterface} from "@/utils/interfaces/ChangeTaskInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();
const taskStore = useChangeTaskStore();

// Define refs
const errorMessage = ref<string>("");
const newBlockerModel = ref<string | number>("");
const otherTasks = ref<ChangeTaskInterface[]>([]);

// Define computed
const canEdit = computed(() => {
	return rfcStore.statusValue === RfcStatus.DRAFT && permissionStore.currentObjectPermissions.currentObject > 1;
});

// Any other change task of the request for change that does not block this one yet
const blockerOptions = computed(() => {
	const already = new Set((taskStore.task?.blocked_by ?? []).map((row) => row.id));
	return otherTasks.value
		.filter((row) => row.id !== taskStore.task?.id && !already.has(row.id))
		.map((row) => ({value: row.id, label: row.title}));
});

// Define functions
async function loadOtherTasks(): Promise<void> {
	const response = await safeFetch(`/api/v1/request_for_change/${taskStore.parent_id}/change_task/`);
	if (response.status === 200) {
		otherTasks.value = await response.json();
	}
}

async function addBlock(): Promise<void> {
	if (newBlockerModel.value === "") {
		return;
	}
	errorMessage.value = "";

	const result = await taskStore.addBlock(Number(newBlockerModel.value));
	if (result.status === 201) {
		newBlockerModel.value = "";
	} else {
		errorMessage.value = Object.values(result.data ?? {}).flat().join(" ") || t("change_task.block_error");
	}
}

async function removeBlock(blockerId: number): Promise<void> {
	errorMessage.value = "";

	const result = await taskStore.removeBlock(blockerId);
	if (result.status !== 204) {
		errorMessage.value = t("change_task.block_error");
	}
}

onMounted(loadOtherTasks);
watch(() => taskStore.task?.id, loadOtherTasks);
</script>

<template>
	<div class="change-task-blocks">
		<h3>{{ t("change_task.blocked_by") }}</h3>
		<p class="sub-text">{{ t("change_task.blocks_sub_text") }}</p>

		<p v-if="(taskStore.task?.blocked_by ?? []).length === 0" class="empty">{{ t("change_task.not_blocked") }}</p>
		<ul v-else>
			<li v-for="blocker in taskStore.task?.blocked_by" :key="blocker.id">
				<RouterLink :to="`/request_for_change/${taskStore.parent_id}/change_task/${blocker.id}`">
					{{ blocker.title }}
				</RouterLink>
				<span class="status">{{ blocker.status.label }}</span>
				<button
					v-if="canEdit"
					type="button"
					class="remove"
					:aria-label="t('change_task.remove_block')"
					v-on:click="removeBlock(blocker.id)"
				>
					<TrashIcon/>
				</button>
			</li>
		</ul>

		<template v-if="canEdit && blockerOptions.length > 0">
			<WlkSelect
				v-model="newBlockerModel"
				:label="t('change_task.add_block')"
				:options="blockerOptions"
			/>
			<WlkButton :disabled="newBlockerModel === ''" v-on:click="addBlock">
				{{ t("change_task.add_block_button") }}
			</WlkButton>
		</template>

		<WlkRenderErrorMessage v-if="errorMessage !== ''">{{ errorMessage }}</WlkRenderErrorMessage>
	</div>
</template>

<style scoped>
.change-task-blocks {
	> ul {
		list-style: none;
		margin: 0 0 0.5rem 0;
		padding: 0;

		> li {
			display: flex;
			gap: 0.5rem;
			align-items: center;
			padding: 0.25rem 0;

			> .status {
				font-style: italic;
			}

			> .remove {
				margin-left: auto;
				background: none;
				border: none;
				cursor: pointer;
				color: inherit;
			}
		}
	}
}
</style>
