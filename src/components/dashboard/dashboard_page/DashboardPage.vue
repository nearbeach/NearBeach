<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import {TodaysPlanner} from "@/components/dashboard/todays_planner";

// Define i18n
const {t} = useI18n();
</script>
<template>
	<div class="dashboard-page">
		<h1 id="main-title">{{ t('dashboard_page.title') }}</h1>
		<TodaysPlanner/>
	</div>
</template>