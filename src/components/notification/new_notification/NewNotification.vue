<script setup lang="ts">
import {ref} from "vue";
import {WlkCard, WlkCardHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import NotificationForm from "@/components/notification/notification_form/NotificationForm.vue";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {
	NotificationInterface,
	NotificationPayloadInterface,
} from "@/utils/interfaces/NotificationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();

// Define refs
const isSubmitting = ref<boolean>(false);

// Define functions
async function createNotification(payload: NotificationPayloadInterface): Promise<void> {
	isSubmitting.value = true;

	const response = await safeFetch(
		"/api/v1/notification/",
		{
			method: "POST",
			headers: {
				"Content-Type": "application/json",
				"X-CSRFTOKEN": getCsrfToken(),
			},
			body: JSON.stringify(payload),
		},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 201: {
			const data: NotificationInterface = await response.json();
			await router.push(`/settings/notification/${data.id}/`);
			break;
		}
		case 400: {
			// Stay on the page, so the user can fix the form
			const data: Record<string, string[]> = await response.json();
			errorStore.setError(Object.values(data).flat().join(" || "));
			errorStore.showErrorModal = true;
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
</script>

<template>
	<WlkCard class="new-notification">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("new_notification.title") }}</h1>
			<p class="sub-text">{{ t("new_notification.sub_title") }}</p>
		</WlkCardHeader>

		<NotificationForm
			:is-submitting="isSubmitting"
			:submit-label="t('new_notification.button_create')"
			:submitting-label="t('new_notification.button_creating')"
			v-on:submit="createNotification"
		/>
	</WlkCard>
</template>

<style scoped>
.new-notification {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}
}
</style>
