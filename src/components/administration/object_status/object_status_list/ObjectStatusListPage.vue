<script setup lang="ts">
import {WlkCard, WlkCardHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {OBJECT_STATUS_DESTINATIONS} from "@/utils/administration.ts";

// Define i18n
const {t} = useI18n();

const destinations = Object.keys(OBJECT_STATUS_DESTINATIONS);
</script>

<template>
	<WlkCard class="object-status-list-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("object_status_list.title") }}</h1>
			<RouterLink to="/settings">{{ t("object_status_list.back") }}</RouterLink>
		</WlkCardHeader>

		<p class="instructions">{{ t("object_status_list.instructions") }}</p>

		<ul class="object-status-destinations">
			<li v-for="destination in destinations" :key="destination" class="object-status-destination">
				<RouterLink :to="`/settings/object_status/${destination}/`">
					<h2>{{ t(`object_status_list.${destination}`) }}</h2>
				</RouterLink>
			</li>
		</ul>
	</WlkCard>
</template>

<style scoped>
.object-status-list-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.instructions {
		font-size: 0.85rem;
	}

	.object-status-destinations {
		list-style: none;
		padding: 0;
		display: grid;
		gap: 0.75rem;

		@media (--medium-screen) {
			grid-template-columns: 1fr 1fr;
		}

		> .object-status-destination {
			padding: 0.75rem;
			border-radius: var(--wlk-border-radius);
			border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
			background-color: var(--wlk-neutral-colour-11);

			h2 {
				font-size: 1.25rem;
				color: var(--document-links);
			}
		}
	}
}
</style>
