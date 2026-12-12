<script setup lang="ts">
import {onMounted, ref} from "vue";
import {useRoute} from "vue-router";
import {WlkButton, WlkCard, WlkCardHeader, WlkModal, WlkModalFooter, WlkModalHeader} from "whelk-ui";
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

// Define route and stores
const route = useRoute();
const errorStore = useErrorStore();

// Define refs
const isDeleting = ref<boolean>(false);
const isSubmitting = ref<boolean>(false);
const notification = ref<NotificationInterface | null>(null);
const saveStatus = ref<string>("");
const showDeleteModal = ref<boolean>(false);

const url = `/api/v1/notification/${route.params.id}/`;
const headers = () => ({
	"Content-Type": "application/json",
	"X-CSRFTOKEN": getCsrfToken(),
});

// Define functions
async function loadNotification(): Promise<void> {
	const response = await safeFetch(url, {method: "GET", headers: headers()});

	switch (response.status) {
		case 200:
			notification.value = await response.json();
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		case 404:
			await router.push({name: "not-found"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

async function updateNotification(payload: NotificationPayloadInterface): Promise<void> {
	isSubmitting.value = true;
	saveStatus.value = "";

	const response = await safeFetch(url, {method: "PATCH", headers: headers(), body: JSON.stringify(payload)});
	isSubmitting.value = false;

	switch (response.status) {
		case 200:
			notification.value = await response.json();
			saveStatus.value = t("notification_page.saved");
			break;
		case 400: {
			const data: Record<string, string[]> = await response.json();
			errorStore.setError(Object.values(data).flat().join(" || "));
			errorStore.showErrorModal = true;
			break;
		}
		case 403:
			await router.push({name: "forbidden"});
			break;
		case 404:
			await router.push({name: "not-found"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

async function deleteNotification(): Promise<void> {
	isDeleting.value = true;

	const response = await safeFetch(url, {method: "DELETE", headers: headers()});
	isDeleting.value = false;

	switch (response.status) {
		case 204:
		case 404:
			// Gone either way
			showDeleteModal.value = false;
			await router.push("/settings/notification/");
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			showDeleteModal.value = false;
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

onMounted(loadNotification);
</script>

<template>
	<WlkCard class="notification-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("notification_page.title") }}</h1>
			<RouterLink to="/settings/notification/">{{ t("notification_page.back") }}</RouterLink>
		</WlkCardHeader>

		<NotificationForm
			v-if="notification !== null"
			:initial="notification"
			:is-submitting="isSubmitting"
			:submit-label="t('notification_page.button_update')"
			:submitting-label="t('notification_page.button_updating')"
			v-on:submit="updateNotification"
		>
			<template v-slot:extra-buttons>
				<WlkButton class="danger delete-button" v-on:click="showDeleteModal = true">
					{{ t("notification_page.button_delete") }}
				</WlkButton>
			</template>
		</NotificationForm>
		<p v-if="saveStatus !== ''" class="save-status" role="status">{{ saveStatus }}</p>

		<WlkModal v-if="showDeleteModal" class="delete-modal">
			<WlkModalHeader>{{ t("notification_page.delete_title") }}</WlkModalHeader>
			<p>{{ t("notification_page.delete_message") }}</p>
			<WlkModalFooter>
				<WlkButton class="cancel-delete" v-on:click="showDeleteModal = false">
					{{ t("notification_page.button_cancel") }}
				</WlkButton>
				<WlkButton class="danger confirm-delete" :is-action-running="isDeleting" v-on:click="deleteNotification">
					<template v-slot:default>{{ t("notification_page.button_delete") }}</template>
					<template v-slot:action-state>{{ t("notification_page.button_deleting") }}</template>
				</WlkButton>
			</WlkModalFooter>
		</WlkModal>
	</WlkCard>
</template>

<style scoped>
.notification-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.save-status {
		font-size: 0.85rem;
		margin-top: 0.5rem;
	}
}
</style>
