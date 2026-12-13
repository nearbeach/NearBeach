<script setup lang="ts">
import {computed} from "vue";
import {WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import type {GdprType} from "@/utils/interfaces/GdprInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props
const props = defineProps<{
	type: GdprType,
	label: string,
}>();

// What the user has typed
const confirmation = defineModel<string>({required: true});

const phrase = computed<string>(() => `Deleting ${props.type}`);
const title = computed<string>(() => t("gdpr_confirm_step.title", {type: t(`gdpr_type_step.${props.type}`).toLowerCase()}));
const isConfirmed = computed<boolean>(() => confirmation.value === phrase.value);
</script>

<template>
	<section class="gdpr-confirm-step" :aria-label="title">
		<h2>{{ title }}</h2>
		<p class="chosen-label"><strong>{{ label }}</strong></p>

		<p v-if="type === 'user'" class="user-note" role="note">{{ t("gdpr_confirm_step.user_note") }}</p>
		<p v-if="type === 'organisation'" class="organisation-note" role="note">{{ t("gdpr_confirm_step.organisation_note") }}</p>
		<p class="danger-note" role="alert">{{ t("gdpr_confirm_step.danger") }}</p>

		<p class="instructions">{{ t("gdpr_confirm_step.instructions", {phrase}) }}</p>
		<WlkTextInput class="confirmation" :label="t('gdpr_confirm_step.label', {phrase})" v-model="confirmation"/>
		<p v-if="confirmation !== '' && !isConfirmed" class="not-confirmed" role="status">
			{{ t("gdpr_confirm_step.not_matching", {phrase}) }}
		</p>
	</section>
</template>

<style scoped>
.gdpr-confirm-step {
	.instructions, .not-confirmed, .user-note, .organisation-note {
		font-size: 0.85rem;
	}

	.danger-note {
		font-weight: bold;
		color: var(--wlk-error-colour, inherit);
	}
}
</style>
