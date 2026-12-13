<script setup lang="ts" generic="T extends { id: number }">
import {onBeforeUnmount, onMounted, ref, shallowRef, watch} from "vue";
import {WlkButton, WlkCard, WlkCardHeader, WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {PagedInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props
const props = defineProps<{
	// The list endpoint, e.g. /api/v1/administration/group/
	endpoint: string,
	title: string,
	backTo: string,
	backLabel: string,
	// Where the "add" button goes - leave out for someone who can not create
	newTo?: string,
	newLabel?: string,
	emptyLabel: string,
	itemTo: (item: T) => string,
	itemTitle: (item: T) => string,
	itemSubtitle?: (item: T) => string,
}>();

// Define stores
const errorStore = useErrorStore();

// Define refs
const hasLoaded = ref<boolean>(false);
const nextPage = ref<string | null>(null);
// Shallow: the items are only read, and a generic item can not be unwrapped by ref()
const results = shallowRef<T[]>([]);
const searchModel = ref<string>("");

let searchTimer: ReturnType<typeof setTimeout> | undefined;

// Define functions
async function load(url: string, append: boolean): Promise<void> {
	const response = await safeFetch(url, {method: "GET", headers: {"Content-Type": "application/json"}});

	switch (response.status) {
		case 200: {
			const data: PagedInterface<T> = await response.json();
			results.value = append ? [...results.value, ...data.results] : data.results;
			nextPage.value = data.next;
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

function getSearchResults(): Promise<void> {
	return load(`${props.endpoint}?search=${encodeURIComponent(searchModel.value)}`, false);
}

function showMore(): Promise<void> {
	// The API hands back an absolute url - only the path and query are needed
	const next = new URL(nextPage.value ?? "", window.location.origin);
	return load(`${next.pathname}${next.search}`, true);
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
	<WlkCard class="admin-search-list">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ title }}</h1>
			<RouterLink :to="backTo">{{ backLabel }}</RouterLink>
		</WlkCardHeader>

		<WlkTextInput
			class="admin-search"
			:label="t('admin_search_list.search')"
			v-model="searchModel"
		/>

		<ul v-if="results.length > 0" class="admin-results">
			<li v-for="item in results" :key="item.id" class="admin-result">
				<RouterLink :to="itemTo(item)">
					<strong>{{ itemTitle(item) }}</strong>
				</RouterLink>
				<p v-if="itemSubtitle && itemSubtitle(item) !== ''">{{ itemSubtitle(item) }}</p>
			</li>
		</ul>
		<p v-else-if="hasLoaded" class="no-results" role="status">{{ emptyLabel }}</p>

		<WlkButton v-if="nextPage !== null" class="show-more" v-on:click="showMore">
			{{ t("admin_search_list.show_more") }}
		</WlkButton>

		<RouterLink v-if="newTo" :to="newTo" class="add-item">
			<WlkButton class="primary">{{ newLabel }}</WlkButton>
		</RouterLink>
	</WlkCard>
</template>

<style scoped>
.admin-search-list {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.admin-results {
		list-style: none;
		padding: 0;
		margin: 1rem 0;

		> .admin-result {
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

	.add-item {
		display: inline-block;
		margin-top: 1rem;
	}
}
</style>
