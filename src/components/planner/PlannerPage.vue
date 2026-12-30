<script setup lang="ts">
import {computed, onMounted, ref, watch} from "vue";
import {WlkButton, WlkSelect} from "whelk-ui";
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

// Define data
const selectOptions = [
	{
		value: 'month',
		label: t('planner_page.month'),
	},
	{
		value: 'week',
		label: t('planner_page.week'),
	},
]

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
		<div class="content">
			<h1 id="main-title">{{ t('planner_page.title') }}</h1>

			<div class="planner-page--toolbar">
				<div class="navigation">
					<WlkButton class="compact info"
							   :aria-label="t('planner_page.previous')"
							   @click="plannerStore.step(-1)"
					>
						‹
					</WlkButton>
					<WlkButton class="compact info"
							   @click="today"
					>
						{{ t('planner_page.today') }}
					</WlkButton>
					<WlkButton class="compact info"
							   :aria-label="t('planner_page.next')"
							   @click="plannerStore.step(1)"
					>
						›
					</WlkButton>
					<WlkButton class="compact primary"
							   :aria-label="t('planner_page.planner_page.book_today')"
							   @click="selectDay(new Date)"
					>
						New Event
					</WlkButton>
				</div>
				<div class="heading">
					<h2 aria-live="polite">{{ heading }}</h2>
					<WlkSelect class="compact"
							   label="Calender Format"
							   v-model="plannerStore.mode"
							   :options="selectOptions"
					/>
				</div>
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
	</div>
</template>

<style scoped>
.planner-page {
	display: flex;
	justify-content: center;

	> .content {
		max-width: 1280px;

		> h1 {
			padding: 0 0.25rem;
		}

		> .planner-page--toolbar {
			display: flex;
			flex-direction: column;
			gap: 0.5rem;
			margin: 0.5rem 0;
			padding: 0 0.25rem;

			> .navigation {
				display: flex;
				flex-direction: row;

				> button {
					padding: 0.25rem 0.75rem;
					margin: 0 0.25rem 0 0;
				}
			}

			> .heading {
				display: flex;
				flex-direction: row;
				justify-content: space-between;
				align-items: flex-end;

				> h2 {
					flex: 1;
					font-size: 1.25rem;
				}

			}
		}
	}
}


</style>
