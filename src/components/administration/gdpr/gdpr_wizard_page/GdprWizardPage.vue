<script setup lang="ts">
import {computed, ref, watch} from "vue";
import {WlkButton, WlkCard, WlkCardFooter, WlkCardHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import GdprConfirmStep from "@/components/administration/gdpr/gdpr_confirm_step/GdprConfirmStep.vue";
import GdprReviewStep from "@/components/administration/gdpr/gdpr_review_step/GdprReviewStep.vue";
import GdprSearchStep from "@/components/administration/gdpr/gdpr_search_step/GdprSearchStep.vue";
import GdprWizardSteps from "@/components/administration/gdpr/gdpr_steps/GdprWizardSteps.vue";
import GdprTypeStep from "@/components/administration/gdpr/gdpr_type_step/GdprTypeStep.vue";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {
	GdprObjectKind,
	GdprPreviewInterface,
	GdprResultInterface,
	GdprSearchResultInterface,
	GdprType,
} from "@/utils/interfaces/GdprInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();

const TYPE_STEP = 0;
const SEARCH_STEP = 1;
const REVIEW_STEP = 2;
const DONE_STEP = 4;

const emptyChoice = (): Record<GdprObjectKind, number[]> => ({
	project: [], requirement: [], requirement_item: [], task: [],
});

// Define refs
const chosen = ref<Record<GdprObjectKind, number[]>>(emptyChoice());
const confirmation = ref<string>("");
const isBusy = ref<boolean>(false);
const preview = ref<GdprPreviewInterface | null>(null);
const result = ref<GdprResultInterface | null>(null);
const selected = ref<GdprSearchResultInterface | null>(null);
const step = ref<number>(TYPE_STEP);
const type = ref<GdprType | "">("");

// Define computed
const canGoNext = computed<boolean>(() => {
	if (step.value === TYPE_STEP) {
		return type.value !== "";
	}

	return step.value === SEARCH_STEP ? selected.value !== null : step.value === REVIEW_STEP;
});

const isConfirmed = computed<boolean>(() => confirmation.value === `Deleting ${type.value}`);

// Picking a different kind of thing, or a different one, starts the later steps again
watch(type, () => {
	selected.value = null;
});
watch(selected, () => {
	preview.value = null;
	chosen.value = emptyChoice();
	confirmation.value = "";
});

// Define functions
const headers = () => ({"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()});

async function loadPreview(): Promise<boolean> {
	if (selected.value === null || type.value === "") {
		return false;
	}

	isBusy.value = true;
	const response = await safeFetch(
		`/api/v1/administration/gdpr/preview/?type=${type.value}&id=${selected.value.value}`,
		{method: "GET", headers: headers()},
	);
	isBusy.value = false;

	switch (response.status) {
		case 200: {
			const data: GdprPreviewInterface = await response.json();
			preview.value = data;
			// Everything offered starts ticked - the review is about taking things out
			chosen.value = {
				project: data.user_action_required.project.map((item) => item.id),
				requirement: data.user_action_required.requirement.map((item) => item.id),
				requirement_item: data.user_action_required.requirement_item.map((item) => item.id),
				task: data.user_action_required.task.map((item) => item.id),
			};
			return true;
		}
		case 400:
		case 404:
			// Nothing to erase there - say so and stay on the search
			errorStore.setError(flattenApiErrors(await response.json()));
			errorStore.showErrorModal = true;
			return false;
		case 403:
			await router.push({name: "forbidden"});
			return false;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
			return false;
	}
}

async function next(): Promise<void> {
	if (step.value === SEARCH_STEP && !(await loadPreview())) {
		return;
	}

	step.value += 1;
}

function previous(): void {
	step.value -= 1;
}

function startAgain(): void {
	type.value = "";
	selected.value = null;
	result.value = null;
	step.value = TYPE_STEP;
}

async function submit(): Promise<void> {
	if (selected.value === null || type.value === "") {
		return;
	}

	isBusy.value = true;
	const response = await safeFetch(
		"/api/v1/administration/gdpr/erase/",
		{
			method: "POST",
			headers: headers(),
			body: JSON.stringify({
				type: type.value,
				id: selected.value.value,
				confirmation: confirmation.value,
				...chosen.value,
			}),
		},
	);
	isBusy.value = false;

	switch (response.status) {
		case 200:
			result.value = await response.json();
			step.value = DONE_STEP;
			break;
		case 400:
			errorStore.setError(flattenApiErrors(await response.json()));
			errorStore.showErrorModal = true;
			break;
		case 404:
			// Gone already - back to choose again
			errorStore.setError(t("gdpr_wizard.already_gone"));
			errorStore.showErrorModal = true;
			selected.value = null;
			step.value = SEARCH_STEP;
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}
</script>

<template>
	<WlkCard class="gdpr-wizard-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("gdpr_wizard.title") }}</h1>
			<RouterLink to="/settings">{{ t("gdpr_wizard.back") }}</RouterLink>
		</WlkCardHeader>

		<GdprWizardSteps :current-step="step"/>
		<p class="screen-note instructions">{{ t("gdpr_wizard.screen_note") }}</p>

		<GdprTypeStep v-if="step === 0" v-model="type"/>
		<GdprSearchStep v-else-if="step === 1 && type !== ''" v-model="selected" :type="type"/>
		<GdprReviewStep v-else-if="step === 2 && preview !== null" v-model:chosen="chosen" :preview="preview"/>
		<GdprConfirmStep
			v-else-if="step === 3 && type !== '' && selected !== null"
			v-model="confirmation"
			:type="type"
			:label="selected.label"
		/>
		<section v-else-if="step === 4 && result !== null" class="gdpr-done" :aria-label="t('gdpr_wizard.done_title')">
			<h2>{{ t("gdpr_wizard.done_title") }}</h2>
			<p class="done-overwritten">{{ t("gdpr_wizard.done_overwritten", {count: result.overwritten}) }}</p>
			<p class="done-files">{{ t("gdpr_wizard.done_files", {count: result.files_deleted}) }}</p>
			<p v-if="result.files_failed > 0" class="done-files-failed" role="alert">
				{{ t("gdpr_wizard.done_files_failed", {count: result.files_failed}) }}
			</p>
			<WlkButton class="start-again" v-on:click="startAgain">{{ t("gdpr_wizard.start_again") }}</WlkButton>
		</section>

		<WlkCardFooter v-if="step < 4">
			<WlkButton v-if="step > 0" class="previous-step" :disabled="isBusy" v-on:click="previous">
				{{ t("gdpr_wizard.previous") }}
			</WlkButton>
			<WlkButton
				v-if="step < 3"
				class="primary next-step"
				:is-action-running="isBusy"
				:disabled="!canGoNext"
				v-on:click="next"
			>
				<template v-slot:default>{{ t("gdpr_wizard.next") }}</template>
				<template v-slot:action-state>{{ t("gdpr_wizard.loading") }}</template>
			</WlkButton>
			<WlkButton
				v-else
				class="danger submit-erase"
				:is-action-running="isBusy"
				:disabled="!isConfirmed"
				v-on:click="submit"
			>
				<template v-slot:default>{{ t("gdpr_wizard.submit") }}</template>
				<template v-slot:action-state>{{ t("gdpr_wizard.erasing") }}</template>
			</WlkButton>
		</WlkCardFooter>
	</WlkCard>
</template>

<style scoped>
.gdpr-wizard-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--large-grid-width, var(--medium-grid-width));

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.instructions {
		font-size: 0.85rem;
	}
}
</style>
