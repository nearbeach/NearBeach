<script setup lang="ts">
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();
</script>
<template>
	<div class="dashboard-page">
		<h1 id="main-title">{{ t('dashboard_page.title') }}</h1>
		<p>{{ t('dashboard_page.todo') }}</p>
	</div>

	<DragAndDrop>
		<div class="card" data-id="1">Hello World</div>
		<div class="card" data-id="2">Bonjorno</div>
		<div class="card" data-id="3">LOOK OUT</div>
		<div class="card" data-id="4">WHere am I?</div>
	</DragAndDrop>
</template>

<style scoped>
.card {
	margin: 0.5rem;
	background-color: hotpink;
	padding: 1rem;
}
</style>