<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import AdminSearchList from "@/components/administration/shared/admin_search_list/AdminSearchList.vue";
import {useAdministrationAccess} from "@/composables/useAdministrationAccess.ts";
import {ADMIN_USER} from "@/utils/administration.ts";
import type {UserAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

const {canCreate} = useAdministrationAccess(ADMIN_USER);

function fullName(user: UserAdminInterface): string {
	return `${user.first_name} ${user.last_name}`.trim() || user.username;
}

function subtitle(user: UserAdminInterface): string {
	const parts = [user.username, user.email];
	if (!user.is_active) {
		parts.push(t("search_user.inactive"));
	}
	if (user.is_superuser) {
		parts.push(t("search_user.superuser"));
	}

	return parts.filter((part) => part !== "").join(" · ");
}
</script>

<template>
	<AdminSearchList
		endpoint="/api/v1/administration/user/"
		:title="t('search_user.title')"
		back-to="/settings"
		:back-label="t('search_user.back')"
		:new-to="canCreate ? '/settings/user/new/' : undefined"
		:new-label="t('search_user.add')"
		:empty-label="t('search_user.no_results')"
		:item-to="(item: UserAdminInterface) => `/settings/user/${item.id}/`"
		:item-title="fullName"
		:item-subtitle="subtitle"
	/>
</template>
