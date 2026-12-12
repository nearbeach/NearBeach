<script setup lang="ts">
import {useI18n} from "petite-vue-i18n";
import {GDPR_OBJECT_KINDS} from "@/utils/administration.ts";
import type {
	GdprObjectInterface,
	GdprObjectKind,
	GdprPreviewInterface,
} from "@/utils/interfaces/GdprInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props
defineProps<{
	preview: GdprPreviewInterface,
}>();

// The objects ticked to have the person's name and email overwritten, by kind
const chosen = defineModel<Record<GdprObjectKind, number[]>>("chosen", {required: true});

// Where an object's own page is - a requirement item's is under its requirement
function objectUrl(kind: GdprObjectKind, item: GdprObjectInterface): string {
	return kind === "requirement_item"
		? `/requirement/${item.parent_id}/requirement_item/${item.id}/`
		: `/${kind}/${item.id}/`;
}

function toggleAll(kind: GdprObjectKind, items: GdprObjectInterface[], checked: boolean): void {
	chosen.value = {...chosen.value, [kind]: checked ? items.map((item) => item.id) : []};
}
</script>

<template>
	<section class="gdpr-review-step" :aria-label="t('gdpr_review_step.title')">
		<h2>{{ t("gdpr_review_step.title") }}</h2>

		<section class="action-required" :aria-label="t('gdpr_review_step.action_required')">
			<h3>{{ t("gdpr_review_step.action_required") }}</h3>
			<p class="instructions">{{ t("gdpr_review_step.action_required_instructions") }}</p>

			<template v-for="kind in GDPR_OBJECT_KINDS" :key="kind">
				<fieldset v-if="preview.user_action_required[kind].length > 0" :class="`action-${kind}`">
					<legend>{{ t(`gdpr_review_step.kind_${kind}`) }}</legend>
					<label class="toggle-all">
						<input
							type="checkbox"
							:checked="chosen[kind].length === preview.user_action_required[kind].length"
							v-on:change="toggleAll(kind, preview.user_action_required[kind], ($event.target as HTMLInputElement).checked)"
						/>
						{{ t("gdpr_review_step.select_all") }}
					</label>
					<label v-for="item in preview.user_action_required[kind]" :key="item.id" class="action-item">
						<input type="checkbox" :value="item.id" v-model="chosen[kind]"/>
						<a :href="objectUrl(kind, item)" target="_blank" rel="noopener noreferrer">{{ item.title }}</a>
						<span class="item-status">{{ item.status }}</span>
					</label>
				</fieldset>
			</template>
			<p v-if="GDPR_OBJECT_KINDS.every((kind) => preview.user_action_required[kind].length === 0)" class="nothing-to-review">
				{{ t("gdpr_review_step.nothing_to_review") }}
			</p>
		</section>

		<section class="to-be-deleted" :aria-label="t('gdpr_review_step.to_be_deleted')">
			<h3>{{ t("gdpr_review_step.to_be_deleted") }}</h3>
			<p class="instructions">{{ t(`gdpr_review_step.to_be_deleted_${preview.type}`) }}</p>

			<template v-for="kind in GDPR_OBJECT_KINDS" :key="kind">
				<div v-if="preview.data_to_be_deleted[kind].length > 0" :class="`deleted-${kind}`">
					<h4>{{ t(`gdpr_review_step.kind_${kind}`) }}</h4>
					<ul>
						<li v-for="item in preview.data_to_be_deleted[kind]" :key="item.id">
							<a :href="objectUrl(kind, item)" target="_blank" rel="noopener noreferrer">{{ item.title }}</a>
							<span class="item-status">{{ item.status }}</span>
						</li>
					</ul>
				</div>
			</template>
		</section>

		<section v-if="preview.will_also_delete.length > 0" class="will-also-delete" :aria-label="t('gdpr_review_step.will_also_delete')">
			<h3>{{ t("gdpr_review_step.will_also_delete") }}</h3>
			<table>
				<tbody>
					<tr v-for="row in preview.will_also_delete" :key="row.label">
						<td>{{ row.label }}</td>
						<td class="count">{{ row.count }}</td>
					</tr>
				</tbody>
			</table>
		</section>

		<p v-if="preview.type === 'user'" class="repointed-note" role="note">
			{{ t("gdpr_review_step.repointed", {count: preview.repointed ?? 0}) }}
		</p>
	</section>
</template>

<style scoped>
.gdpr-review-step {
	.instructions {
		font-size: 0.85rem;
	}

	section {
		margin-top: 1rem;
	}

	fieldset {
		margin: 0.5rem 0;
	}

	.action-item {
		display: flex;
		gap: 0.5rem;
		align-items: baseline;
		padding: 0.2rem 0;
		overflow-wrap: anywhere;
	}

	.item-status {
		font-size: 0.8rem;
		font-weight: lighter;
		margin-left: 0.5rem;
	}

	a {
		color: var(--document-links);
	}

	table {
		width: 100%;
		border-collapse: collapse;

		td {
			padding: 0.25rem 0.5rem;
			border-bottom: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
		}

		.count {
			text-align: right;
			font-weight: bold;
		}
	}
}
</style>
