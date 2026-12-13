<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import type {ActiveNotificationInterface} from "@/utils/interfaces/NotificationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props
defineProps<{
	notifications: ActiveNotificationInterface[],
}>();
</script>

<template>
	<section
		v-if="notifications.length > 0"
		class="notification-banner"
		:aria-label="t('notification_banner.aria_label')"
	>
		<div
			v-for="notification in notifications"
			:key="notification.id"
			class="notification-item"
			role="status"
		>
			<h2>{{ notification.header }}</h2>
			<p>{{ notification.message }}</p>
		</div>
	</section>
</template>

<style scoped>
.notification-banner {
	display: flex;
	flex-direction: column;
	gap: 0.5rem;
	margin: 0.5rem 0;

	> .notification-item {
		padding: 0.5rem 1rem;
		border-radius: var(--wlk-border-radius);
		border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
		background-color: var(--wlk-neutral-colour-11);
		color: var(--wlk-text);

		> h2 {
			font-size: 1.1rem;
			margin: 0;
		}

		> p {
			margin: 0.25rem 0 0;
			white-space: pre-line;
		}
	}
}
</style>
