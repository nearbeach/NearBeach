<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import AdminSearchList from "@/components/administration/shared/admin_search_list/AdminSearchList.vue";
import {useAdministrationAccess} from "@/composables/useAdministrationAccess.ts";
import {ADMIN_GROUP} from "@/utils/administration.ts";
import type {GroupAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

const {canCreate} = useAdministrationAccess(ADMIN_GROUP);
</script>

<template>
	<AdminSearchList
		endpoint="/api/v1/administration/group/"
		:title="t('search_group.title')"
		back-to="/settings"
		:back-label="t('search_group.back')"
		:new-to="canCreate ? '/settings/group/new/' : undefined"
		:new-label="t('search_group.add')"
		:empty-label="t('search_group.no_results')"
		:item-to="(item: GroupAdminInterface) => `/settings/group/${item.id}/`"
		:item-title="(item: GroupAdminInterface) => item.name"
		:item-subtitle="(item: GroupAdminInterface) => item.parent_group_name ? t('search_group.parent', {name: item.parent_group_name}) : ''"
	/>
</template>
