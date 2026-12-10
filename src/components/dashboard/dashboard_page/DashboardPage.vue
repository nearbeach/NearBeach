<script setup lang="ts">
import DragAndDrop from "@/components/dashboard/dashboard_page/drag_and_drop/DragAndDrop.vue";
</script>
<template>
	<div class="dashboard-page">
		<h1 id="main-title">Dashboard</h1>
		<p>TODO - Implement the dashboard functionality</p>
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