<script setup lang="ts">
import { WlkButton, WlkCard, WlkCardFooter, WlkCardHeader } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { computed, ref } from 'vue';
import { useRoute } from 'vue-router';
import router from '@/router/router.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import { getCsrfToken } from '@/composables/getCsrfToken.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { formatApiErrors } from '@/utils/format_api_errors.ts';
import { endOfDay, startOfDay } from '@/utils/sprint_dates.ts';

// Define i18n
const { t } = useI18n();

// Define route - a link from a project or requirement can pre-fill the parent: /sprint/new?project=3
const route = useRoute();
const initialDestination =
    route.query.requirement !== undefined ? 'requirement' : 'project';
const initialId = route.query.requirement ?? route.query.project ?? '';

// Define stores
const errorStore = useErrorStore();

// Define refs
const endDate = ref<string>('');
const isSubmitting = ref<boolean>(false);
const parentDestination = ref<'project' | 'requirement'>(initialDestination);
const parentId = ref<string>(String(initialId));
const startDate = ref<string>('');
const title = ref<string>('');

// Define computed
const canCreate = computed(() => {
    return (
        title.value.trim() !== '' &&
        /^\d+$/.test(parentId.value) &&
        startDate.value !== '' &&
        endDate.value !== '' &&
        endDate.value >= startDate.value
    );
});

// Define functions
async function createSprint(): Promise<void> {
    isSubmitting.value = true;

    const response = await safeFetch('/api/v1/sprint/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFTOKEN': getCsrfToken(),
        },
        body: JSON.stringify({
            title: title.value,
            [parentDestination.value]: Number(parentId.value),
            start_date: startOfDay(startDate.value),
            end_date: endOfDay(endDate.value),
        }),
    });
    isSubmitting.value = false;

    switch (response.status) {
        case 201: {
            const data: { id: number } = await response.json();
            await router.push(`/sprint/${data.id}`);
            break;
        }
        case 400: {
            const data: unknown = await response.json();
            errorStore.setError(formatApiErrors(data));
            errorStore.showErrorModal = true;
            break;
        }
        case 403:
            await router.push({ name: 'forbidden' });
            break;
        default:
            errorStore.setError(response.statusText);
            await router.push({ name: 'server-error' });
    }
}
</script>

<template>
    <WlkCard class="new-sprint">
        <WlkCardHeader>
            <h1 id="main-title">{{ t('new_sprint.title') }}</h1>
            <p class="sub-text">{{ t('new_sprint.sub_title') }}</p>
        </WlkCardHeader>

        <div class="fields">
            <label for="new-sprint-title">{{ t('new_sprint.name') }}</label>
            <input
                id="new-sprint-title"
                v-model="title"
                maxlength="100"
                type="text"
            />

            <label for="new-sprint-parent-type">{{
                t('new_sprint.parent_type')
            }}</label>
            <select id="new-sprint-parent-type" v-model="parentDestination">
                <option value="project">{{ t('new_sprint.project') }}</option>
                <option value="requirement">
                    {{ t('new_sprint.requirement') }}
                </option>
            </select>

            <label for="new-sprint-parent-id">{{
                t('new_sprint.parent_id')
            }}</label>
            <input
                id="new-sprint-parent-id"
                v-model="parentId"
                inputmode="numeric"
                type="text"
            />

            <label for="new-sprint-start">{{
                t('new_sprint.start_date')
            }}</label>
            <input id="new-sprint-start" v-model="startDate" type="date" />

            <label for="new-sprint-end">{{ t('new_sprint.end_date') }}</label>
            <input
                id="new-sprint-end"
                v-model="endDate"
                :min="startDate"
                type="date"
            />
        </div>

        <WlkCardFooter>
            <WlkButton
                class="primary"
                :disabled="!canCreate || isSubmitting"
                v-on:click="createSprint"
            >
                {{ t('new_sprint.create') }}
            </WlkButton>
        </WlkCardFooter>
    </WlkCard>
</template>

<style scoped>
.new-sprint {
    max-width: var(--large-grid-width);
    margin: auto;

    :deep(.wlk-card-header) {
        padding: 0 1rem;
    }

    .fields {
        display: grid;
        gap: 0.5rem;
        padding: 0 1rem;
    }
}
</style>
