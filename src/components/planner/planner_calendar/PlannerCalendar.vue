<script setup lang="ts">
import {computed} from "vue";
import {useI18n} from "petite-vue-i18n";
import type {PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";
import {eventIsOnDay, isSameDay, monthGridDays, weekDays, DAYS_IN_WEEK} from "@/composables/plannerDates.ts";

// Define i18n
const {t, locale} = useI18n();

// Define props and emits
const props = defineProps<{
	anchor: Date;
	events: PlannerEventInterface[];
	mode: "month" | "week";
}>();
const emit = defineEmits<{
	(e: "select-day", day: Date): void;
	(e: "select-event", event: PlannerEventInterface): void;
}>();

// Define computed
const days = computed(() => props.mode === "month" ? monthGridDays(props.anchor) : weekDays(props.anchor));

const weeks = computed(() => {
	const rows: Date[][] = [];
	for (let index = 0; index < days.value.length; index += DAYS_IN_WEEK) {
		rows.push(days.value.slice(index, index + DAYS_IN_WEEK));
	}
	return rows;
});

const weekdayLabels = computed(() => weekDays(new Date()).map((day) =>
	day.toLocaleDateString(locale.value, {weekday: "short"}),
));

// Define functions
function dayLabel(day: Date): string {
	return day.toLocaleDateString(locale.value, {weekday: "long", day: "numeric", month: "long", year: "numeric"});
}

function eventsOn(day: Date): PlannerEventInterface[] {
	return props.events.filter((event) => eventIsOnDay(event, day));
}

function eventTime(event: PlannerEventInterface): string {
	if (event.all_day) {
		return t("planner_page.all_day");
	}
	return new Date(event.start_date).toLocaleTimeString(locale.value, {hour: "2-digit", minute: "2-digit"});
}

function isOutsideMonth(day: Date): boolean {
	return props.mode === "month" && day.getMonth() !== props.anchor.getMonth();
}
</script>

<template>
	<table class="planner-calendar" role="grid" :aria-label="t('planner_page.calendar_label')">
		<thead>
		<tr>
			<th v-for="label in weekdayLabels" :key="label" scope="col">{{ label }}</th>
		</tr>
		</thead>
		<tbody>
		<tr v-for="week in weeks" :key="week[0]?.toISOString()">
			<td
				v-for="day in week"
				:key="day.toISOString()"
				role="gridcell"
				:class="{
					'planner-calendar--today': isSameDay(day, new Date()),
					'planner-calendar--outside': isOutsideMonth(day),
					'planner-calendar--week': mode === 'week',
				}"
			>
				<button
					type="button"
					class="planner-calendar--day"
					:aria-label="t('planner_page.book_on_day', {day: dayLabel(day)})"
					@click="emit('select-day', day)"
				>{{ day.getDate() }}</button>
				<ul class="planner-calendar--events">
					<li v-for="event in eventsOn(day)" :key="event.id">
						<button type="button" class="planner-calendar--event" @click="emit('select-event', event)">
							<span class="planner-calendar--time">{{ eventTime(event) }}</span>
							{{ event.title }}
						</button>
					</li>
				</ul>
			</td>
		</tr>
		</tbody>
	</table>
</template>

<style scoped>
.planner-calendar {
	width: 100%;
	table-layout: fixed;
	border-collapse: collapse;

	th, td {
		border: 1px solid var(--wlk-border-color, #ccc);
		padding: 0.25rem;
		vertical-align: top;
	}

	td {
		height: 6.5rem;
	}

	td.planner-calendar--week {
		height: 20rem;
	}
}

.planner-calendar--outside {
	opacity: 0.55;
}

.planner-calendar--today .planner-calendar--day {
	font-weight: bold;
	text-decoration: underline;
}

.planner-calendar--day,
.planner-calendar--event {
	background: none;
	border: none;
	cursor: pointer;
	color: inherit;
	font: inherit;
	text-align: left;
}

.planner-calendar--event {
	display: block;
	width: 100%;
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-size: 0.8rem;
	border-radius: 3px;
	padding: 0.1rem 0.25rem;
	background-color: var(--wlk-primary-color, #1d6fd8);
	color: #fff;
}

.planner-calendar--events {
	list-style: none;
	margin: 0.25rem 0 0;
	padding: 0;
	display: flex;
	flex-direction: column;
	gap: 0.15rem;
}

.planner-calendar--time {
	opacity: 0.85;
	margin-right: 0.25rem;
}
</style>
