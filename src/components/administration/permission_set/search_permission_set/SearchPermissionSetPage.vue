<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import AdminSearchList from "@/components/administration/shared/admin_search_list/AdminSearchList.vue";
import {useAdministrationAccess} from "@/composables/useAdministrationAccess.ts";
import {ADMIN_PERMISSION_SET} from "@/utils/administration.ts";
import type {PermissionSetAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

const {canCreate} = useAdministrationAccess(ADMIN_PERMISSION_SET);
</script>

<template>
	<AdminSearchList
		endpoint="/api/v1/administration/permission_set/"
		:title="t('search_permission_set.title')"
		back-to="/settings"
		:back-label="t('search_permission_set.back')"
		:new-to="canCreate ? '/settings/permission_set/new/' : undefined"
		:new-label="t('search_permission_set.add')"
		:empty-label="t('search_permission_set.no_results')"
		:item-to="(item: PermissionSetAdminInterface) => `/settings/permission_set/${item.id}/`"
		:item-title="(item: PermissionSetAdminInterface) => item.name"
	/>
</template>
