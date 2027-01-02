<script setup lang="ts">
import {computed, ref, watch} from "vue";
import {
	WlkButton,
	WlkModal,
	WlkModalFooter,
	WlkModalHeader,
	WlkSelect,
	WlkTextArea,
	WlkTextInput,
	type SelectOptionInterface,
} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import {fromLocalInputValue, toLocalInputValue} from "@/composables/plannerDates.ts";
import {usePlannerStore} from "@/stores/planner/planner.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {ObjectLinkInterface} from "@/utils/interfaces/ObjectLinkInterface.ts";
import type {PlannerEventBodyType} from "@/utils/interfaces/PlannerEventInterface.ts";

// The objects time can be booked against
const LINKABLE_TYPES = ["project", "task", "requirement", "requirement_item"];

// Define i18n
const {t} = useI18n();

// Define props - the day a new event should start on
const props = defineProps<{ defaultDay: Date }>();

// Define stores
const errorStore = useErrorStore();
const plannerStore = usePlannerStore();

// Define refs
const allDay = ref<boolean>(false);
const endLocal = ref<string>("");
const notes = ref<string>("");
const objectModel = ref<string>("");
const potentialObjects = ref<ObjectLinkInterface[]>([]);
const startLocal = ref<string>("");
const title = ref<string>("");

// Define computed
const isEdit = computed(() => plannerStore.editingEvent !== null);
const syncStatus = computed(() => plannerStore.editingEvent?.sync_status?.status ?? null);
const modalClass = computed(() => plannerStore.showEventModal ? "open" : "");

const isSaveDisabled = computed(() =>
	title.value.trim() === "" || objectModel.value === "" || startLocal.value === "" || endLocal.value === "",
);

const objectOptions = computed<SelectOptionInterface[]>(() =>
	potentialObjects.value
		.filter((row) => LINKABLE_TYPES.includes(row.object_type))
		.map<SelectOptionInterface>((row) => ({
			label: `${row.object_type} ${row.object_id} - ${row.object_title}`,
			value: `${row.object_type}-${row.object_id}`,
		})),
);

// Define functions
function closeModal() {
	plannerStore.showEventModal = false;
}

async function loadPotentialObjects() {
	const response = await safeFetch("/api/v1/data/potential_object_links/", {
		method: "GET",
		headers: {"Content-Type": "application/json"},
	});

	if (response.status !== 200) {
		errorStore.setError(`${t("planner_event_modal.error_loading")}: ${response.statusText}`);
		errorStore.showErrorModal = true;
		return;
	}
	potentialObjects.value = await response.json();
}

async function save() {
	// "project-2" -> project, 2
	const separator = objectModel.value.lastIndexOf("-");
	const body: PlannerEventBodyType = {
		title: title.value.trim(),
		notes: notes.value,
		all_day: allDay.value,
		start_date: fromLocalInputValue(startLocal.value),
		end_date: fromLocalInputValue(endLocal.value),
		[objectModel.value.slice(0, separator)]: Number(objectModel.value.slice(separator + 1)),
	};

	if (await plannerStore.saveEvent(body)) {
		closeModal();
	}
}

async function remove() {
	if (plannerStore.editingEvent && await plannerStore.deleteEvent(plannerStore.editingEvent.id)) {
		closeModal();
	}
}

// Each time the modal opens start from the event being edited, or an hour on the chosen day
watch(() => plannerStore.showEventModal, async (isOpen) => {
	if (!isOpen) {
		return;
	}

	const event = plannerStore.editingEvent;
	if (event) {
		title.value = event.title;
		notes.value = event.notes;
		allDay.value = event.all_day;
		startLocal.value = toLocalInputValue(event.start_date);
		endLocal.value = toLocalInputValue(event.end_date);
		objectModel.value = event.object_destination ? `${event.object_destination}-${event.object_id}` : "";
	} else {
		const start = new Date(props.defaultDay);
		start.setHours(9, 0, 0, 0);
		const end = new Date(start);
		end.setHours(10);
		title.value = "";
		notes.value = "";
		allDay.value = false;
		startLocal.value = toLocalInputValue(start.toISOString());
		endLocal.value = toLocalInputValue(end.toISOString());
		objectModel.value = "";
	}
	await loadPotentialObjects();
});
</script>

<template>
	<WlkModal :class="modalClass">
		<WlkModalHeader>
			<h3>{{ isEdit ? t('planner_event_modal.edit_heading') : t('planner_event_modal.new_heading') }}</h3>
		</WlkModalHeader>
		<WlkTextInput :label="t('planner_event_modal.title')" v-model="title"/>
		<WlkSelect :label="t('planner_event_modal.object')" v-model="objectModel" :options="objectOptions"/>
		<div class="planner-event-modal--dates">
			<label>
				{{ t('planner_event_modal.start') }}
				<input type="datetime-local" v-model="startLocal"/>
			</label>
			<label>
				{{ t('planner_event_modal.end') }}
				<input type="datetime-local" v-model="endLocal"/>
			</label>
		</div>
		<label class="planner-event-modal--all-day">
			<input type="checkbox" v-model="allDay"/>
			{{ t('planner_event_modal.all_day') }}
		</label>
		<WlkTextArea :label="t('planner_event_modal.notes')" v-model="notes"/>
		<p
			v-if="syncStatus"
			class="planner-event-modal--sync"
			:class="`planner-event-modal--sync-${syncStatus}`"
			:role="syncStatus === 'failed' ? 'alert' : 'status'"
		>
			{{ t(`planner_event_modal.sync_${syncStatus}`) }}
		</p>
		<WlkModalFooter>
			<WlkButton class="danger" @click="closeModal">{{ t('planner_event_modal.close') }}</WlkButton>
			<WlkButton v-if="isEdit" class="danger" @click="remove">{{ t('planner_event_modal.delete') }}</WlkButton>
			<WlkButton class="success" :disabled="isSaveDisabled" @click="save">
				{{ t('planner_event_modal.save') }}
			</WlkButton>
		</WlkModalFooter>
	</WlkModal>
</template>

<style scoped>
.planner-event-modal--dates {
	display: flex;
	gap: 1rem;

	> label {
		display: flex;
		flex-direction: column;
		flex: 1;
	}
}

.planner-event-modal--all-day {
	display: block;
	margin: 0.5rem 0;
}

.planner-event-modal--sync {
	font-size: 0.9rem;
	margin: 0.5rem 0 0;
}

.planner-event-modal--sync-failed {
	color: var(--text-red);
	font-weight: bold;
}

.wlk-modal-footer {
	display: flex;
	justify-content: space-between;
	padding-top: 1rem;
}
</style>
