<script setup lang="ts">
import {onMounted, ref} from "vue";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import {addDays, startOfDay} from "@/composables/plannerDates.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";

// Define i18n
const {t, locale} = useI18n();

// Define store
const errorStore = useErrorStore();

// Define refs
const events = ref<PlannerEventInterface[]>([]);
const isLoaded = ref<boolean>(false);

// Define functions
function eventTime(event: PlannerEventInterface): string {
	if (event.all_day) {
		return t("planner_page.all_day");
	}
	const options: Intl.DateTimeFormatOptions = {hour: "2-digit", minute: "2-digit"};
	return `${new Date(event.start_date).toLocaleTimeString(locale.value, options)} - ${new Date(event.end_date).toLocaleTimeString(locale.value, options)}`;
}

// Requirement items have no page of their own yet, so they show as plain text
function objectLink(event: PlannerEventInterface): string | null {
	if (event.object_destination === null || event.object_destination === "requirement_item") {
		return null;
	}
	return `/${event.object_destination}/${event.object_id}`;
}

async function loadToday() {
	// "Today" is the user's day, not the server's
	const start = startOfDay(new Date());
	const end = addDays(start, 1);
	const response = await safeFetch(
		`/api/v1/planner_event/?start=${encodeURIComponent(start.toISOString())}&end=${encodeURIComponent(end.toISOString())}`,
		{method: "GET", headers: {"Content-Type": "application/json"}},
	);

	if (response.status === 200) {
		events.value = await response.json();
	} else {
		errorStore.setError(response.statusText);
		errorStore.showErrorModal = true;
	}
	isLoaded.value = true;
}

onMounted(loadToday);
</script>

<template>
	<section class="todays-planner" aria-labelledby="todays-planner-title">
		<h2 id="todays-planner-title">{{ t('todays_planner.title') }}</h2>
		<p v-if="isLoaded && events.length === 0">{{ t('todays_planner.empty') }}</p>
		<ul v-else>
			<li v-for="event in events" :key="event.id">
				<span class="todays-planner--time">{{ eventTime(event) }}</span>
				<strong>{{ event.title }}</strong>
				<router-link v-if="objectLink(event)" :to="objectLink(event) as string">
					{{ event.object_title }}
				</router-link>
				<span v-else>{{ event.object_title }}</span>
			</li>
		</ul>
		<router-link to="/planner">{{ t('todays_planner.open_planner') }}</router-link>
	</section>
</template>

<style scoped>
.todays-planner ul {
	list-style: none;
	padding: 0;
}

.todays-planner li {
	display: flex;
	gap: 0.75rem;
	padding: 0.25rem 0;
}

.todays-planner--time {
	min-width: 9rem;
}
</style>
