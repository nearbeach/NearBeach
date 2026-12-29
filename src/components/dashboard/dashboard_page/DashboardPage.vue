<script setup lang="ts">
import {onMounted} from "vue";
import {useI18n} from "petite-vue-i18n";
import NotificationBanner from "@/components/notification/notification_banner/NotificationBanner.vue";
import {useActiveNotifications} from "@/composables/useActiveNotifications.ts";
import {TodaysPlanner} from "@/components/dashboard/todays_planner";

// Define i18n
const {t} = useI18n();

// Notifications the administrators want everyone to see
const {notifications, loadNotifications} = useActiveNotifications("dashboard");

onMounted(loadNotifications);
</script>
<template>
	<div class="dashboard-page">
		<h1 id="main-title">{{ t('dashboard_page.title') }}</h1>
		<NotificationBanner :notifications="notifications"/>
		<TodaysPlanner/>
	</div>
</template>