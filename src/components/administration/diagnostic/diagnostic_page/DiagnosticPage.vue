<script setup lang="ts">
import {onMounted, ref} from "vue";
import {WlkCard, WlkCardHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import DiagnosticEmailTest from "@/components/administration/diagnostic/diagnostic_email_test/DiagnosticEmailTest.vue";
import DiagnosticUploadTest from "@/components/administration/diagnostic/diagnostic_upload_test/DiagnosticUploadTest.vue";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {DiagnosticConfigurationInterface} from "@/utils/interfaces/DiagnosticInterface.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const errorStore = useErrorStore();

// Define refs
const configuration = ref<DiagnosticConfigurationInterface | null>(null);

// Define functions
async function loadConfiguration(): Promise<void> {
	const response = await safeFetch("/api/v1/administration/diagnostic/", {method: "GET"});

	switch (response.status) {
		case 200:
			configuration.value = await response.json();
			break;
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

onMounted(loadConfiguration);
</script>

<template>
	<WlkCard class="diagnostic-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("diagnostic_page.title") }}</h1>
			<RouterLink to="/settings">{{ t("diagnostic_page.back") }}</RouterLink>
		</WlkCardHeader>

		<template v-if="configuration !== null">
			<p v-if="configuration.debug" class="debug-warning" role="alert">{{ t("diagnostic_page.debug_warning") }}</p>
			<p class="instructions">{{ t("diagnostic_page.instructions") }}</p>

			<section class="storage-configuration" :aria-label="t('diagnostic_page.storage')">
				<h2>{{ t("diagnostic_page.storage") }}</h2>
				<p class="active-storage">
					{{ t("diagnostic_page.active_storage", {storage: t(`diagnostic_page.storage_${configuration.storage.active}`)}) }}
				</p>

				<h3>{{ t("diagnostic_page.azure") }}</h3>
				<p class="instructions">{{ t("diagnostic_page.azure_instructions") }}</p>
				<table class="azure-table">
					<thead>
						<tr><th>{{ t("diagnostic_page.field") }}</th><th>{{ t("diagnostic_page.filled_in") }}</th></tr>
					</thead>
					<tbody>
						<tr v-for="(filled, field) in configuration.storage.azure" :key="field">
							<td>{{ field }}</td>
							<td :class="filled ? 'is-filled' : 'is-empty'">{{ filled ? t("diagnostic_page.yes") : t("diagnostic_page.no") }}</td>
						</tr>
					</tbody>
				</table>

				<h3>{{ t("diagnostic_page.s3") }}</h3>
				<p class="instructions">{{ t("diagnostic_page.s3_instructions") }}</p>
				<table class="s3-table">
					<thead>
						<tr><th>{{ t("diagnostic_page.field") }}</th><th>{{ t("diagnostic_page.filled_in") }}</th></tr>
					</thead>
					<tbody>
						<tr v-for="(filled, field) in configuration.storage.s3" :key="field">
							<td>{{ field }}</td>
							<td :class="filled ? 'is-filled' : 'is-empty'">{{ filled ? t("diagnostic_page.yes") : t("diagnostic_page.no") }}</td>
						</tr>
					</tbody>
				</table>
			</section>

			<section class="email-configuration" :aria-label="t('diagnostic_page.email')">
				<h2>{{ t("diagnostic_page.email") }}</h2>
				<p class="email-backend">{{ t("diagnostic_page.email_backend", {backend: configuration.email.backend}) }}</p>
				<table class="email-table">
					<thead>
						<tr><th>{{ t("diagnostic_page.field") }}</th><th>{{ t("diagnostic_page.filled_in") }}</th></tr>
					</thead>
					<tbody>
						<tr v-for="(filled, field) in configuration.email.settings" :key="field">
							<td>{{ field }}</td>
							<td :class="filled ? 'is-filled' : 'is-empty'">{{ filled ? t("diagnostic_page.yes") : t("diagnostic_page.no") }}</td>
						</tr>
					</tbody>
				</table>
			</section>

			<section class="hosts-configuration" :aria-label="t('diagnostic_page.hosts')">
				<h2>{{ t("diagnostic_page.hosts") }}</h2>
				<h3>ALLOWED_HOSTS</h3>
				<ul class="allowed-hosts">
					<li v-for="host in configuration.hosts.allowed_hosts" :key="host">{{ host }}</li>
				</ul>
				<p v-if="configuration.hosts.allowed_hosts.length === 0" class="none-set">{{ t("diagnostic_page.none_set") }}</p>
				<h3>CSRF_TRUSTED_ORIGINS</h3>
				<ul class="csrf-origins">
					<li v-for="origin in configuration.hosts.csrf_trusted_origins" :key="origin">{{ origin }}</li>
				</ul>
				<p v-if="configuration.hosts.csrf_trusted_origins.length === 0" class="none-set">{{ t("diagnostic_page.none_set") }}</p>
			</section>

			<DiagnosticUploadTest/>
			<DiagnosticEmailTest/>
		</template>
	</WlkCard>
</template>

<style scoped>
.diagnostic-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	section {
		margin-top: 1.5rem;
	}

	table {
		width: 100%;
		border-collapse: collapse;
	}

	th, td {
		text-align: left;
		padding: 0.3rem 0.5rem;
		border-bottom: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
		overflow-wrap: anywhere;
	}

	.instructions {
		font-size: 0.85rem;
	}

	.debug-warning, .is-empty {
		color: var(--wlk-error-colour, inherit);
	}
}
</style>
