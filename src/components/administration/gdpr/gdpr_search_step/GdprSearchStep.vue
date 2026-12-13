<script setup lang="ts">
import {computed, onBeforeUnmount, onMounted, ref, watch} from "vue";
import {WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {GdprSearchResultInterface, GdprType} from "@/utils/interfaces/GdprInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props
const props = defineProps<{
	type: GdprType,
}>();

// The one that has been picked
const model = defineModel<GdprSearchResultInterface | null>({required: true});

// Define stores
const errorStore = useErrorStore();

// Define refs
const hasLoaded = ref<boolean>(false);
const results = ref<GdprSearchResultInterface[]>([]);
const searchModel = ref<string>("");

const title = computed<string>(() => t("gdpr_search_step.title", {type: t(`gdpr_type_step.${props.type}`).toLowerCase()}));

let searchTimer: ReturnType<typeof setTimeout> | undefined;

// Define functions
async function search(): Promise<void> {
	const response = await safeFetch(
		`/api/v1/administration/gdpr/search/?type=${props.type}&search=${encodeURIComponent(searchModel.value)}`,
		{method: "GET"},
	);

	switch (response.status) {
		case 200:
			results.value = await response.json();
			hasLoaded.value = true;
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

// Only search for nothing (the first few) or 3 characters or more, once the user stops typing
watch(searchModel, (value) => {
	clearTimeout(searchTimer);

	if (value.length === 0 || value.length >= 3) {
		searchTimer = setTimeout(search, 500);
	}
});

onMounted(search);
onBeforeUnmount(() => clearTimeout(searchTimer));
</script>

<template>
	<section class="gdpr-search-step" :aria-label="title">
		<h2>{{ title }}</h2>
		<p class="instructions">{{ t("gdpr_search_step.instructions") }}</p>

		<WlkTextInput class="gdpr-search" :label="t('gdpr_search_step.search')" v-model="searchModel"/>

		<fieldset v-if="results.length > 0">
			<legend>{{ t("gdpr_search_step.results") }}</legend>
			<label v-for="result in results" :key="result.value" class="gdpr-result">
				<input
					type="radio"
					name="gdpr-result"
					:value="result.value"
					:checked="model?.value === result.value"
					v-on:change="model = result"
				/>
				{{ result.label }}
			</label>
		</fieldset>
		<p v-else-if="hasLoaded" class="no-results" role="status">{{ t("gdpr_search_step.no_results") }}</p>
	</section>
</template>

<style scoped>
.gdpr-search-step {
	.instructions {
		font-size: 0.85rem;
	}

	.gdpr-result {
		display: block;
		padding: 0.25rem 0;
		overflow-wrap: anywhere;
	}
}
</style>
