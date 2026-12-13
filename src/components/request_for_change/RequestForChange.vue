<script setup lang="ts">
import { onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { GeneralDetailComponent } from '@/components/object_components/general_detail';
import { AccessComponent } from '@/components/object_components/access';
import { PublicLinks } from '@/components/object_components/public_links';
import { DocumentComponent } from '@/components/object_components/document';
import { AuditComponent } from '@/components/object_components/audit';
import { NotesComponent } from '@/components/object_components/notes';
import { LinkObjects } from '@/components/object_components/link_objects';
import { ChangeTaskList } from '@/components/change_task/change_task_list';
import { RfcDetails } from '@/components/request_for_change/rfc_details';
import { RfcPlan } from '@/components/request_for_change/rfc_plan';
import { RfcStatusComponent } from '@/components/request_for_change/rfc_status';
import type { TabHeaderInterface } from 'whelk-ui';
import { WlkCard, WlkTabs } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import router from '@/router/router.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { useRequestForChangeStore } from '@/stores/request_for_change/request_for_change.ts';

// Define i18n
const { t } = useI18n();

// Define route and stores
const errorStore = useErrorStore();
const rfcStore = useRequestForChangeStore();
const route = useRoute();

// Define variables
const tabList: TabHeaderInterface[] = [
	{label: t("request_for_change.run_sheet"), for: "run_sheet"},
    { label: t('request_for_change.plans'), for: 'plans' },
    { label: t('request_for_change.linked_objects'), for: 'link_objects' },
    { label: t('request_for_change.documentation'), for: 'documentation' },
    { label: t('request_for_change.notes'), for: 'notes' },
    { label: t('request_for_change.misc'), for: 'misc' },
    { label: t('request_for_change.activity'), for: 'activity' },
];

// The general details, access and the rest load the shared object store themselves - this loads what is specific
onMounted(async () => {
    const status = await rfcStore.load(parseInt(`${route.params.id}`));
    switch (status) {
        case 200:
            break;
        case 403:
            await router.push({ name: 'forbidden' });
            break;
        case 404:
            await router.push({ name: 'not-found' });
            break;
        default:
            errorStore.setError(status);
            await router.push({ name: 'server-error' });
    }
});
</script>

<template>
    <div class="request-for-change-information">
        <div class="container">
            <GeneralDetailComponent />
            <RfcStatusComponent class="status-small" />
            <RfcDetails v-if="rfcStore.is_loaded" />
            <WlkCard class="extra-information">
                <WlkTabs :tabList="tabList">
                    <template #run_sheet>
                        <ChangeTaskList v-if="rfcStore.is_loaded" />
                    </template>
                    <template #plans>
                        <template v-if="rfcStore.is_loaded">
                            <RfcPlan field="risk_and_impact_analysis" />
                            <RfcPlan field="implementation_plan" />
                            <RfcPlan field="backout_plan" />
                            <RfcPlan field="test_plan" />
                        </template>
                    </template>
                    <template #link_objects>
                        <LinkObjects />
                    </template>
                    <template #documentation>
                        <DocumentComponent />
                    </template>
                    <template #notes>
                        <NotesComponent />
                    </template>
                    <template #misc>
                        <PublicLinks />
                    </template>
                    <template #activity>
                        <AuditComponent />
                    </template>
                </WlkTabs>
            </WlkCard>
        </div>
        <div class="properties">
            <RfcStatusComponent class="status-large" />
            <AccessComponent />
        </div>
    </div>
</template>

<!--suppress CssUnusedSymbol -->
<style scoped>
.request-for-change-information {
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
        /* The tab strip is wider than the column - let it scroll instead of widening the page */
        min-width: 0;

        @media (--large-screen) {
            width: 100%;
            max-width: var(--large-grid-width);
            margin-right: 0.25rem;
        }

        > .status-small {
            @media (--large-screen) {
                display: none;
            }
        }

        > .extra-information > div {
            padding: 0 0.5rem;

            @media (--medium-screen) {
                padding: 0.5rem 1rem;
            }
        }

        > .wlk-card,
        .wlk-card-component {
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

        > .status-large {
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
