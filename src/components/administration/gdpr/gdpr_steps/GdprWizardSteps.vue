<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";

// Define i18n
const {t} = useI18n();

// Define props
defineProps<{
	// 0 to 3 - 4 once it is done
	currentStep: number,
}>();

const steps = ["type", "search", "review", "confirm"] as const;
</script>

<template>
	<nav class="gdpr-wizard-steps" :aria-label="t('gdpr_steps.aria_label')">
		<ol>
			<li
				v-for="(step, index) in steps"
				:key="step"
				:class="['gdpr-step', {'is-current': index === currentStep, 'is-done': index < currentStep}]"
				:aria-current="index === currentStep ? 'step' : undefined"
			>
				<span class="step-number">{{ index + 1 }}</span>
				<span class="step-title">{{ t(`gdpr_steps.${step}`) }}</span>
			</li>
		</ol>
	</nav>
</template>

<style scoped>
.gdpr-wizard-steps {
	margin: 1rem 0;

	> ol {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
		list-style: none;
		padding: 0;

		> .gdpr-step {
			display: flex;
			align-items: center;
			gap: 0.4rem;
			padding: 0.25rem 0.6rem;
			border-radius: var(--wlk-border-radius);
			border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
			font-size: 0.85rem;

			&.is-current {
				font-weight: bold;
				background-color: var(--wlk-neutral-colour-10);
			}

			&.is-done {
				opacity: 0.7;
			}

			> .step-number {
				font-weight: bold;
			}
		}
	}
}
</style>
