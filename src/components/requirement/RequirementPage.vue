<script setup lang="ts">
import {GeneralDetailComponent} from '@/components/object_components/general_detail';
import {AccessComponent} from "@/components/object_components/access";
import {PublicLinks} from "@/components/object_components/public_links";
import {StakeholderComponent} from "@/components/object_components/stakeholder";
import {DocumentComponent} from "@/components/object_components/document";
import {AuditComponent} from "@/components/object_components/audit";
import {NotesComponent} from "@/components/object_components/notes";
import {LinkObjects} from "@/components/object_components/link_objects";
import type {TabHeaderInterface} from "whelk-ui";
import {WlkCard, WlkTabs} from "whelk-ui";
import {onMounted} from "vue";
import {useObjectMetaDataStore} from "@/stores/object_meta_data/object_meta_data.ts";
import {useI18n} from "petite-vue-i18n";
import RequirementItemList from "@/components/requirement/requirement_item_list/RequirementItemList.vue";
import {RequirementProperties} from "@/components/requirement/requirement_properties";

// Define i18n
const {t} = useI18n()

// Define variables
const tabList: TabHeaderInterface[] = [
	{label: t("requirement_page.requirement_item_list"), for: "requirement_item_list"},
	{label: t("requirement_page.linked_objects"), for: "link_objects"},
	{label: t("requirement_page.documentation"), for: "documentation"},
	{label: t("requirement_page.notes"), for: "notes"},
	{label: t("requirement_page.misc"), for: "misc"},
	{label: t("requirement_page.activity"), for: "activity"},
]

// Define stores
const objectMetaDataStore = useObjectMetaDataStore();

onMounted(() => {
	objectMetaDataStore.updateObjectStatus("requirement");
	objectMetaDataStore.updateObjectTypes("requirement");
});
</script>

<template>
	<div class="requirement-information">
		<div class="container">
			<GeneralDetailComponent/>
			<RequirementProperties/>
			<WlkCard class="extra-information">
				<WlkTabs :tabList="tabList">
					<template #requirement_item_list>
						<RequirementItemList/>
					</template>
					<template #link_objects>
						<LinkObjects/>
					</template>
					<template #documentation>
						<DocumentComponent/>
					</template>
					<template #notes>
						<NotesComponent/>
					</template>
					<template #misc>
						<PublicLinks/>
					</template>
					<template #activity>
						<AuditComponent/>
					</template>
				</WlkTabs>
			</WlkCard>
		</div>
		<div class="properties">
			<RequirementProperties/>
			<AccessComponent/>
			<StakeholderComponent/>
		</div>
	</div>
</template>

<!--suppress CssUnusedSymbol -->
<style scoped>
.requirement-information {
	max-width: calc(var(--x-large-card-width));
	display: flex;
	justify-content: center;
	flex-direction: column;

	@media (--medium-screen) {
		margin: 0 0.5rem;
	}

	@media (--large-screen) {
		flex-direction: row;
	}

	> .container {
		@media (--large-screen) {
			width: 100%;
			max-width: var(--large-grid-width);
			margin-right: 0.25rem;
		}

		> .requirement-properties {
			@media (--large-screen) {
				display: none;
			}
		}

		> .extra-information {
			> div {
				padding: 0 0.5rem;

				@media (--medium-screen) {
					padding: 0.5rem 1rem;
				}

				@media (--large-screen) {
					padding: 0.5rem 1rem;
				}
			}
		}

		> .wlk-card, .wlk-card-component {
			margin-bottom: 1rem;
		}
	}

	> .properties {
		@media (--large-screen) {
			width: 320px;
			min-width: 320px;
			max-width: 320px;
			margin-left: 0.25rem;
		}

		> .requirement-properties {
			display: none;

			@media (--large-screen) {
				display: block;
			}
		}

		> .card {
			margin-bottom: 1rem;

			@media (--large-screen) {
				margin-bottom: 0.5rem;
			}
		}
	}
}
</style>
