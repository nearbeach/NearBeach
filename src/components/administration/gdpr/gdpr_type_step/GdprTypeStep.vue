<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import {GDPR_TYPES} from "@/utils/administration.ts";
import type {GdprType} from "@/utils/interfaces/GdprInterface.ts";

// Define i18n
const {t} = useI18n();

// What kind of thing is being erased - "" until one is chosen
const model = defineModel<GdprType | "">({required: true});
</script>

<template>
	<section class="gdpr-type-step" :aria-label="t('gdpr_type_step.title')">
		<h2>{{ t("gdpr_type_step.title") }}</h2>
		<p class="instructions">{{ t("gdpr_type_step.description") }}</p>
		<p class="warning" role="note">{{ t("gdpr_type_step.warning") }}</p>

		<fieldset>
			<legend>{{ t("gdpr_type_step.legend") }}</legend>
			<label v-for="type in GDPR_TYPES" :key="type" class="gdpr-type-choice">
				<input type="radio" name="gdpr-type" :value="type" v-model="model"/>
				<strong>{{ t(`gdpr_type_step.${type}`) }}</strong>
				<span class="instructions">{{ t(`gdpr_type_step.${type}_description`) }}</span>
			</label>
		</fieldset>
	</section>
</template>

<style scoped>
.gdpr-type-step {
	.instructions {
		font-size: 0.85rem;
	}

	.gdpr-type-choice {
		display: grid;
		grid-template-columns: auto 1fr;
		column-gap: 0.5rem;
		padding: 0.4rem 0;

		> .instructions {
			grid-column: 2;
		}
	}
}
</style>
