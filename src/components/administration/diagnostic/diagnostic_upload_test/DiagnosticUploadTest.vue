<script setup lang="ts">
import {ref} from "vue";
import {WlkButton} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import type {UploadResultInterface} from "@/utils/interfaces/DiagnosticInterface.ts";

// Define i18n
const {t} = useI18n();

type UploadState = "not_started" | "running" | "finished" | "failed";

// Define refs
const failureMessage = ref<string>("");
const result = ref<UploadResultInterface | null>(null);
const state = ref<UploadState>("not_started");

// Define functions
async function runTest(): Promise<void> {
	state.value = "running";
	result.value = null;

	const response = await safeFetch(
		"/api/v1/administration/diagnostic/upload_test/",
		{method: "POST", headers: {"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()}},
	);

	switch (response.status) {
		case 200:
			result.value = await response.json();
			state.value = "finished";
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			// The test itself could not run - there is no result to show
			failureMessage.value = response.statusText;
			state.value = "failed";
	}
}
</script>

<template>
	<section class="diagnostic-upload-test" :aria-label="t('diagnostic_upload_test.title')">
		<h2>{{ t("diagnostic_upload_test.title") }}</h2>
		<p class="instructions">{{ t("diagnostic_upload_test.instructions") }}</p>

		<WlkButton
			class="run-upload-test"
			:is-action-running="state === 'running'"
			v-on:click="runTest"
		>
			<template v-slot:default>
				{{ state === "not_started" ? t("diagnostic_upload_test.run") : t("diagnostic_upload_test.run_again") }}
			</template>
			<template v-slot:action-state>{{ t("diagnostic_upload_test.running") }}</template>
		</WlkButton>

		<div v-if="result !== null" class="upload-result" role="status">
			<p :class="result.ok ? 'upload-passed' : 'upload-failed'">
				{{ result.ok ? t("diagnostic_upload_test.passed") : t("diagnostic_upload_test.not_passed") }}
			</p>
			<ul class="upload-steps">
				<li v-for="step in result.steps" :key="step.name" :class="['upload-step', step.ok ? 'step-ok' : 'step-failed']">
					<strong>{{ t(`diagnostic_upload_test.step_${step.name}`) }}:</strong>
					{{ step.ok ? t("diagnostic_upload_test.ok") : t("diagnostic_upload_test.failed") }}
					<span v-if="step.detail !== ''" class="step-detail">{{ step.detail }}</span>
				</li>
			</ul>
		</div>
		<p v-if="state === 'failed'" class="upload-error" role="alert">
			{{ t("diagnostic_upload_test.could_not_run") }} {{ failureMessage }}
		</p>
	</section>
</template>

<style scoped>
.diagnostic-upload-test {
	margin-top: 1.5rem;

	.instructions, .step-detail {
		font-size: 0.85rem;
	}

	.step-detail {
		display: block;
		margin-left: 1rem;
		overflow-wrap: anywhere;
	}

	.upload-steps {
		list-style: none;
		padding: 0;
	}

	.upload-failed, .upload-error, .step-failed {
		color: var(--wlk-error-colour, inherit);
	}
}
</style>
