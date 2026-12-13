<script setup lang="ts">
import {ref} from "vue";
import {WlkButton} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";

// Define i18n
const {t} = useI18n();

type EmailState = "not_started" | "sending" | "sent" | "failed";

// Define refs
const failureMessage = ref<string>("");
const sentTo = ref<string>("");
const state = ref<EmailState>("not_started");

// Define functions
async function sendEmail(): Promise<void> {
	state.value = "sending";

	const response = await safeFetch(
		"/api/v1/administration/diagnostic/email_test/",
		{method: "POST", headers: {"Content-Type": "application/json", "X-CSRFTOKEN": getCsrfToken()}},
	);

	switch (response.status) {
		case 200: {
			const data: { detail: string } = await response.json();
			sentTo.value = data.detail;
			state.value = "sent";
			break;
		}
		case 403:
			await router.push({name: "forbidden"});
			break;
		case 400:
		case 502:
			// The point of the test - say what went wrong, right here
			failureMessage.value = flattenApiErrors(await response.json());
			state.value = "failed";
			break;
		default:
			failureMessage.value = response.statusText;
			state.value = "failed";
	}
}
</script>

<template>
	<section class="diagnostic-email-test" :aria-label="t('diagnostic_email_test.title')">
		<h2>{{ t("diagnostic_email_test.title") }}</h2>
		<p class="instructions">{{ t("diagnostic_email_test.instructions") }}</p>
		<ul class="instructions">
			<li>{{ t("diagnostic_email_test.issue_spam") }}</li>
			<li>{{ t("diagnostic_email_test.issue_server") }}</li>
			<li>{{ t("diagnostic_email_test.issue_credentials") }}</li>
		</ul>

		<WlkButton
			class="send-email"
			:is-action-running="state === 'sending'"
			v-on:click="sendEmail"
		>
			<template v-slot:default>
				{{ state === "not_started" ? t("diagnostic_email_test.send") : t("diagnostic_email_test.send_again") }}
			</template>
			<template v-slot:action-state>{{ t("diagnostic_email_test.sending") }}</template>
		</WlkButton>

		<p v-if="state === 'sent'" class="email-sent" role="status">
			{{ t("diagnostic_email_test.sent", {address: sentTo}) }}
		</p>
		<p v-if="state === 'failed'" class="email-failed" role="alert">
			{{ t("diagnostic_email_test.failed") }} {{ failureMessage }}
		</p>
	</section>
</template>

<style scoped>
.diagnostic-email-test {
	margin-top: 1.5rem;

	.instructions {
		font-size: 0.85rem;
	}

	.email-failed {
		color: var(--wlk-error-colour, inherit);
	}
}
</style>
