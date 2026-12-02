<script setup lang="ts">
import {WlkCard} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();
</script>

<template>
	<WlkCard class="requirement-properties">
		<h3>{{ t("properties_component.properties") }}</h3>

		<p>IMPLEMENT OTHER PROPERTIES FIELDS FOR THE REQUIREMENT ITEM!!!</p>
	</WlkCard>
</template>

<style scoped>
.requirement-properties {
	display: grid;
	grid-template-columns: minmax(0, 1fr);
	grid-column-gap: 0.5rem;
	padding: 0 0.5rem;
	margin-bottom: 0.5rem;
}
</style>