<script setup lang="ts">
import {onBeforeUnmount, onMounted, ref, watch} from "vue";
import {WlkButton, WlkCard, WlkCardHeader, WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {NotificationInterface} from "@/utils/interfaces/NotificationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();

// Define refs
const hasLoaded = ref<boolean>(false);
const results = ref<NotificationInterface[]>([]);
const searchModel = ref<string>("");

let searchTimer: ReturnType<typeof setTimeout> | undefined;

// Define functions
async function getSearchResults(): Promise<void> {
	const response = await safeFetch(
		`/api/v1/notification/?search=${encodeURIComponent(searchModel.value)}`,
		{method: "GET", headers: {"Content-Type": "application/json"}},
	);

	switch (response.status) {
		case 200: {
			const data: { results: NotificationInterface[] } = await response.json();
			results.value = data.results;
			hasLoaded.value = true;
			break;
		}
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

// Only search for nothing (everything) or 3 characters or more, once the user stops typing
watch(searchModel, (value) => {
	clearTimeout(searchTimer);

	if (value.length === 0 || value.length >= 3) {
		searchTimer = setTimeout(getSearchResults, 500);
	}
});

onMounted(getSearchResults);
onBeforeUnmount(() => clearTimeout(searchTimer));
</script>

<template>
	<WlkCard class="search-notification-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("search_notification.title") }}</h1>
			<RouterLink to="/settings">{{ t("search_notification.back") }}</RouterLink>
		</WlkCardHeader>

		<WlkTextInput
			class="notification-search"
			:label="t('search_notification.search')"
			v-model="searchModel"
		/>

		<ul v-if="results.length > 0" class="notification-results">
			<li v-for="notification in results" :key="notification.id" class="notification-result">
				<RouterLink :to="`/settings/notification/${notification.id}/`">
					<strong>{{ notification.header }}</strong>
				</RouterLink>
				<p>{{ notification.message }}</p>
			</li>
		</ul>
		<p v-else-if="hasLoaded" class="no-results" role="status">{{ t("search_notification.no_results") }}</p>

		<RouterLink to="/settings/notification/new/" class="add-notification">
			<WlkButton class="primary">{{ t("search_notification.add") }}</WlkButton>
		</RouterLink>
	</WlkCard>
</template>

<style scoped>
.search-notification-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.notification-results {
		list-style: none;
		padding: 0;
		margin: 1rem 0;

		> .notification-result {
			padding: 0.5rem;
			border-bottom: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);

			> a {
				color: var(--document-links);
			}

			> p {
				font-size: 0.75rem;
				margin: 0.25rem 0 0;
				overflow: hidden;
				text-overflow: ellipsis;
				white-space: nowrap;
			}
		}
	}

	.add-notification {
		display: inline-block;
		margin-top: 1rem;
	}
}
</style>
