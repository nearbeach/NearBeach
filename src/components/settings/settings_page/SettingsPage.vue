<script setup lang="ts">
import {computed} from "vue";
import {WlkCard, WlkCardHeader} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useUserStore} from "@/stores/user/user.ts";
import {LEVEL_VIEW, READ_FIELDS} from "@/utils/administration.ts";

// Define i18n
const {t} = useI18n();

// Define stores
const permissionStore = usePermissionStore();
const userStore = useUserStore();

// A superuser sees every area, anyone else only those their administration levels reach
const canView = (fields: string[]): boolean => {
	return userStore.is_superuser || permissionStore.hasAdministrationLevel(fields, LEVEL_VIEW);
};

// Each administration area is one card. Add new areas here as they are re-implemented.
const areas = computed(() => [
	{
		key: "user",
		to: "/settings/user/",
		title: t("settings_page.user_title"),
		description: t("settings_page.user_description"),
		isVisible: canView(READ_FIELDS.user),
	},
	{
		key: "group",
		to: "/settings/group/",
		title: t("settings_page.group_title"),
		description: t("settings_page.group_description"),
		isVisible: canView(READ_FIELDS.group),
	},
	{
		key: "permission_set",
		to: "/settings/permission_set/",
		title: t("settings_page.permission_set_title"),
		description: t("settings_page.permission_set_description"),
		isVisible: canView(READ_FIELDS.permission_set),
	},
	{
		key: "notification",
		to: "/settings/notification/",
		title: t("settings_page.notification_title"),
		description: t("settings_page.notification_description"),
		isVisible: userStore.is_superuser,
	},
	{
		key: "object_status",
		to: "/settings/object_status/",
		title: t("settings_page.object_status_title"),
		description: t("settings_page.object_status_description"),
		isVisible: userStore.is_superuser,
	},
	{
		key: "gdpr",
		to: "/settings/gdpr/",
		title: t("settings_page.gdpr_title"),
		description: t("settings_page.gdpr_description"),
		isVisible: userStore.is_superuser,
	},
	{
		key: "diagnostic",
		to: "/settings/diagnostic/",
		title: t("settings_page.diagnostic_title"),
		description: t("settings_page.diagnostic_description"),
		isVisible: userStore.is_superuser,
	},
	{
		key: "scheduled_object",
		to: "/scheduled_object/",
		title: t("settings_page.search_scheduled_objects"),
		description: t("settings_page.search_scheduled_objects"),
		isVisible: canView(READ_FIELDS.permission_set),
	},
	{
		key: "scheduled_object",
		to: "/scheduled_object/new/",
		title: t("settings_page.new_scheduled_object"),
		description: t("settings_page.new_scheduled_object"),
		isVisible: canView(READ_FIELDS.permission_set),
	},
].filter((area) => area.isVisible));
</script>

<template>
	<WlkCard class="settings-page">
		<WlkCardHeader>
			<h1 id="main-title" tabindex="-1">{{ t("settings_page.title") }}</h1>
		</WlkCardHeader>

		<ul v-if="areas.length > 0" class="settings-areas">
			<li v-for="area in areas" :key="area.key" class="settings-area">
				<RouterLink :to="area.to">
					<h2>{{ area.title }}</h2>
				</RouterLink>
				<p>{{ area.description }}</p>
			</li>
		</ul>
		<p v-else class="no-areas">{{ t("settings_page.no_areas") }}</p>
	</WlkCard>
</template>

<style scoped>
.settings-page {
	border-radius: 0;
	margin: 0 auto;
	padding: 0 0.5rem;
	max-width: var(--medium-grid-width);

	@media (--medium-screen) {
		border-radius: var(--border-radius);
		padding: 0.5rem 1rem;
	}

	.settings-areas {
		list-style: none;
		padding: 0;
		display: grid;
		gap: 0.75rem;

		@media (--medium-screen) {
			grid-template-columns: 1fr 1fr;
		}

		> .settings-area {
			padding: 0.75rem;
			border-radius: var(--wlk-border-radius);
			border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
			background-color: var(--wlk-neutral-colour-11);

			> a > h2 {
				font-size: 1.25rem;
				color: var(--document-links);
			}

			> p {
				font-size: 0.85rem;
				margin-top: 0.25rem;
			}
		}
	}
}
</style>
