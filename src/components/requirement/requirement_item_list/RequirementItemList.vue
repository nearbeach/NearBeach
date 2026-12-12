<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import {watch, onMounted, ref} from "vue";
import {useObjectStore} from "@/stores/object/object.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import {WlkButton} from "whelk-ui";
import {useErrorStore} from "@/stores/error/error.ts";
import type {ResponseInterface} from "@/utils/interfaces/ResponseInterface.ts";
import type {ObjectInterface} from "@/utils/interfaces/stores/ObjectInterface.ts";
import type {StatusInterface} from "@/utils/interfaces/stores/StatusInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();
const objectStore = useObjectStore();

// Define ref
const isLoaded = ref<boolean>(false);
const nextLink = ref<string | null>(null);
const previousLink = ref<string | null>(null);
// Requirement items always carry a full status, never a kanban one
type RequirementItem = ObjectInterface & {status: StatusInterface};
const requirementLinkList = ref<RequirementItem[]>([]);
const searchModel = ref<string>("");
const searchTimeout = ref<number>(0);

// Watch a specific state property
watch(
	() => objectStore.is_loaded,
	async (new_value) => {
		// If object data is now loaded - fetch data
		if (new_value) {
			await loadData(null);
		}
	}
)

// Define onMount
onMounted(async () => {
	// Only load data if the object has loaded in
	if (objectStore.is_loaded) {
		await loadData(null);
	}
});

// Define functions
async function loadData(url: string | null): Promise<void> {
	// State we are loading
	isLoaded.value = false;

	// Set url
	url = url ?? `/api/v1/requirement/${objectStore.id}/requirement_item/?search=${searchModel.value}`

	// Fetch the required data
	const response = await safeFetch(
		url,
		{
			method: "GET",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
		},
	);

	// Switch case the response
	switch (response.status) {
		case 200: {
			// Get the data
			const data: ResponseInterface = await response.json();

			// Fill out the appropriate references
			nextLink.value = data.next;
			previousLink.value = data.previous;
			requirementLinkList.value = data.results as RequirementItem[];

			// Notify user data is now loaded
			isLoaded.value = true;
			break;
		}
		default:
			errorStore.setError(response.statusText);
			errorStore.showErrorModal = true;
			break;
	}
}

function startSearchTimer() {
	// Restart the timeout
	if (searchTimeout.value !== 0) {
		clearTimeout(searchTimeout.value);
	}

	// Set the timeout
	searchTimeout.value = setTimeout(() => {
		loadData(null);
	}, 300);
}
</script>

<template>
	<div class="requirement-items-list">
		<h3>{{ t('requirement_item_list.heading') }}</h3>
		<div class="create-and-filter">
			<WlkButton class="compact"
					   type="link"
			>
				<RouterLink :to="`/requirement/${objectStore.id}/requirement_item/new/`">
					{{ t('requirement_item_list.create_item') }}
				</RouterLink>
			</WlkButton>
			<div class="filter">
				<input :aria-label="t('requirement_item_list.search')"
					   type="text"
					   :placeholder="t('requirement_item_list.search')"
					   v-model="searchModel"
					   v-on:keydown="startSearchTimer"
				/>
			</div>
		</div>
		<div v-if="requirementLinkList.length === 0"
			 class="empty-list"
		>
			{{ t('requirement_item_list.empty') }}
		</div>
		<div v-else
			 class="list"
		>
			<div
				v-for="(item, index) of requirementLinkList"
				:key="index"
				class="link-object"
			>
				<RouterLink :to="`/requirement/${objectStore.id}/requirement_item/${item.id}/`">
					<div><span>{{ t('requirement_item_list.item_id', {id: item.id}) }}:</span> {{ item.status.status }}</div>
					<h4>{{ item.title }}</h4>
				</RouterLink>
			</div>
		</div>
		<div v-if="requirementLinkList.length > 0 && !isLoaded"
			class="pagination"
		>
			<WlkButton class="outline info compact"
					   v-bind:disabled="previousLink === null"
					   v-on:click="loadData(previousLink)"
			>
				{{ t('requirement_item_list.previous') }}
			</WlkButton>

			<WlkButton class="outline info compact"
			           v-bind:disabled="nextLink === null"
					   v-on:click="loadData(nextLink)"
			>
				{{ t('requirement_item_list.next') }}
			</WlkButton>
		</div>
	</div>
</template>

<style scoped>
.requirement-items-list {
	display: flex;
	flex-direction: column;

	> .create-and-filter {
		display: flex;
		flex-direction: row;
		margin-top: 2rem;

		> .filter {
			flex: 1;

			> input {
				height: 1.75rem;
				font-size: 0.75rem;
				line-height: 1rem;
				padding: 0.1rem 0.5rem;
				border: solid;
				border-width: var(--border-width);
				border-color: var(--border-muted);
				border-radius: var(--border-radius);
				margin: 0 0 0 0.25rem;
				width: calc(100% - 1.5rem);

				@media (--small-screen) {
					margin: 0 0 0 1rem;
					width: calc(100% - 2rem);
				}
			}
		}
	}

	> .empty-list {
		margin-top: 2rem;
		height: 7rem;
		display: flex;
		justify-content: center;
		align-items: center;
		font-size: 1.25rem;
		font-weight: 100;
		font-family: "Roboto", sans-serif;
		border: dashed;
		border-radius: var(--border-radius);
		border-width: var(--border-width);
	}

	> .list {
		padding-top: 2rem;
		display: flex;
		flex-direction: column;
		gap: 1rem;
		margin-bottom: 2rem;

		> .link-object {
			display: flex;
			flex-direction: column;
			border: 1px black dashed;

			> a {
				padding: 1rem 0.5rem;
				text-decoration: none;

				> div {
					font-size: 0.75rem;
					font-weight: 100;
					color: var(--text-muted);

					> span {
						font-weight: bold;
					}
				}
			}
		}
	}

	> .pagination {
		display: flex;
		flex-direction: row;
		justify-content: space-between;
		border-top: dashed 1px black;
		padding-top: 1rem;
	}
}

button > a {
	color: inherit;
	text-decoration: none;
}
</style>