<script setup lang="ts">
import NavMenuItem from '../../nav_component/nav_menu/nav_menu_item/NavMenuItem.vue';
import {
	CalendarIcon,
	UserRound,
} from '@lucide/vue';
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n()
</script>

<template>
	<NavMenuItem
		destination="My Profile"
		route-address="/profile/"
		route-address-new=""
		:override-aria-label="t('header.my_profile')"
		:title="t('header.my_profile')"
	>
		<component :is="UserRound" :size="14"/>
	</NavMenuItem>

	<NavMenuItem
		destination="My Planner"
		route-address="/planner/"
		route-address-new=""
		:override-aria-label="t('header.my_planner')"
		:title="t('header.my_planner')"
	>
		<component :is="CalendarIcon" :size="14"/>
	</NavMenuItem>
</template>

<style scoped>
.nav-bar--menu--icon {
	> svg {
		width: 20px;
		height: 20px;

		@media (--small-screen) {
			width: 14px;
			height: 14px;
		}
	}
}
</style>
