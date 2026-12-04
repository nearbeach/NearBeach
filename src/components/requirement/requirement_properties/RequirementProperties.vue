<script setup lang="ts">
import {WlkCard} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {ObjectStatus} from "@/components/object_components/object_status";
import {ObjectType} from "@/components/object_components/object_type";

// Define i18n
const {t} = useI18n();
</script>

<template>
	<WlkCard class="requirement-properties">
		<h3>{{ t("properties_component.properties") }}</h3>

		<ObjectStatus class="status"/>
		<ObjectType class="type"/>
	</WlkCard>
</template>

<style scoped>
.requirement-properties {
	display: grid;
	grid-template-columns: minmax(0, 1fr);
	grid-column-gap: 0.5rem;
	padding: 0 0.5rem;
	margin-bottom: 0.5rem;

	@media (--small-screen) {
		grid-template-columns: 1fr 1fr;
		grid-template-rows: 2.5rem 1fr;

		> h3 {
			grid-column-start: 1;
			grid-column-end: 3;
		}

		> .status {
			grid-column-start: 1;
			grid-column-end: 2;
		}

		> .type {
			grid-column-start: 2;
			grid-column-end: 3;
		}
	}

}
</style>