<script setup lang="ts">
import {computed, onMounted, ref, watch} from "vue";
import {WlkButton} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {PlannerCalendar} from "@/components/planner/planner_calendar";
import {PlannerEventModal} from "@/components/planner/planner_event_modal";
import {usePlannerStore} from "@/stores/planner/planner.ts";
import type {PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";

// Define i18n
const {t, locale} = useI18n();

// Define store
const plannerStore = usePlannerStore();

// Define refs
const defaultDay = ref<Date>(new Date());

// Define computed
const heading = computed(() =>
	plannerStore.anchor.toLocaleDateString(locale.value, {month: "long", year: "numeric"}),
);

// Define functions
function selectDay(day: Date) {
	defaultDay.value = day;
	plannerStore.openEventModal(null);
}

function selectEvent(event: PlannerEventInterface) {
	plannerStore.openEventModal(event);
}

function today() {
	plannerStore.anchor = new Date();
}

// Reload whenever the visible period changes
watch(() => [plannerStore.anchor, plannerStore.mode], () => plannerStore.loadEvents());
onMounted(() => plannerStore.loadEvents());
</script>

<template>
	<div class="planner-page">
		<h1 id="main-title">{{ t('planner_page.title') }}</h1>

		<div class="planner-page--toolbar">
			<WlkButton class="compact" :aria-label="t('planner_page.previous')" @click="plannerStore.step(-1)">‹</WlkButton>
			<WlkButton class="compact" @click="today">{{ t('planner_page.today') }}</WlkButton>
			<WlkButton class="compact" :aria-label="t('planner_page.next')" @click="plannerStore.step(1)">›</WlkButton>
			<h2 class="planner-page--heading" aria-live="polite">{{ heading }}</h2>
			<WlkButton
				class="compact"
				:aria-pressed="plannerStore.mode === 'month'"
				@click="plannerStore.mode = 'month'"
			>{{ t('planner_page.month') }}</WlkButton>
			<WlkButton
				class="compact"
				:aria-pressed="plannerStore.mode === 'week'"
				@click="plannerStore.mode = 'week'"
			>{{ t('planner_page.week') }}</WlkButton>
		</div>

		<PlannerCalendar
			:anchor="plannerStore.anchor"
			:events="plannerStore.events"
			:mode="plannerStore.mode"
			@select-day="selectDay"
			@select-event="selectEvent"
		/>

		<teleport to="body">
			<PlannerEventModal :default-day="defaultDay"/>
		</teleport>
	</div>
</template>

<style scoped>
.planner-page--toolbar {
	display: flex;
	align-items: center;
	gap: 0.5rem;
	margin: 1rem 0;
}

.planner-page--heading {
	flex: 1;
	margin: 0 0.5rem;
	font-size: 1.25rem;
}
</style>
