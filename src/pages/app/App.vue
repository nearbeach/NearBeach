<script setup lang="ts">
import { computed } from "vue";
import AppStructure from "@/components/structure/AppStructure.vue";
import StructureSkeleton from "@/components/structure/structure_skeleton/StructureSkeleton.vue";
import { usePermissionStore} from "@/stores/permissions/permission.ts";
import ErrorComponent from "@/components/error/ErrorComponent/ErrorComponent.vue";
import ErrorModal from "@/components/error/ErrorModal/ErrorModal.vue";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Store
const permissionStore = usePermissionStore();

// Define computed
const showStructureSkeleton = computed<boolean>(() => {
	return !permissionStore.is_loaded && !permissionStore.hasError;
});

const showErrorComponent = computed(() => {
	return !permissionStore.is_loaded && permissionStore.hasError;
})
</script>

<template>
	<AppStructure v-if="permissionStore.is_loaded" />
	<StructureSkeleton v-if="showStructureSkeleton"/>
	<ErrorComponent
		v-if="showErrorComponent"
		:title="t('app.permission_error_title')"
		:message="permissionStore.getErrorInformation"
	/>
	<ErrorModal/>
</template>
