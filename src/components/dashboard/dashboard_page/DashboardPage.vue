<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();
</script>
<template>
	<div class="dashboard-page">
		<h1 id="main-title">{{ t('dashboard_page.title') }}</h1>
		<p>{{ t('dashboard_page.todo') }}</p>
	</div>
</template>