<script setup lang="ts">
import { WlkButton, WlkCard, WlkCardHeader } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { onMounted, ref } from 'vue';
import { RouterLink } from 'vue-router';
import router from '@/router/router.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import type { SprintListItemInterface } from '@/utils/interfaces/SprintInterface.ts';

// Define i18n
const { t } = useI18n();

// Define stores
const errorStore = useErrorStore();

// Define refs
const includeClosed = ref<boolean>(false);
const isLoading = ref<boolean>(false);
const nextUrl = ref<string | null>(null);
const search = ref<string>('');
const sprintList = ref<SprintListItemInterface[]>([]);

// Define functions
async function loadSprints(url: string | null = null): Promise<void> {
    isLoading.value = true;

    const query = new URLSearchParams();
    if (search.value !== '') {
        query.set('search', search.value);
    }
    if (includeClosed.value) {
        query.set('include_closed', 'true');
    }

    const response = await safeFetch(
        url ?? `/api/v1/sprint/?${query.toString()}`,
        {
            method: 'GET',
            headers: { 'Content-Type': 'application/json' },
        }
    );
    isLoading.value = false;

    switch (response.status) {
        case 200: {
            const data: {
                next: string | null;
                results: SprintListItemInterface[];
            } = await response.json();
            // A "load more" adds to the list - a new search replaces it
            sprintList.value =
                url === null
                    ? data.results
                    : [...sprintList.value, ...data.results];
            nextUrl.value = data.next;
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

onMounted(() => loadSprints());
</script>

<template>
    <WlkCard class="sprint-list-page">
        <WlkCardHeader>
            <h1 id="main-title">{{ t('sprint_list.title') }}</h1>
        </WlkCardHeader>

        <form class="filters" v-on:submit.prevent="loadSprints()">
            <label for="sprint-search">{{ t('sprint_list.search') }}</label>
            <input id="sprint-search" v-model="search" type="search" />

            <label class="include-closed">
                <input
                    v-model="includeClosed"
                    type="checkbox"
                    v-on:change="loadSprints()"
                />
                {{ t('sprint_list.include_finished') }}
            </label>

            <WlkButton
                class="primary"
                type="submit"
                v-on:click="loadSprints()"
                >{{ t('sprint_list.search_button') }}</WlkButton
            >
        </form>

        <p v-if="!isLoading && sprintList.length === 0" class="empty">
            {{ t('sprint_list.empty') }}
        </p>

        <ul class="sprints">
            <li v-for="sprint in sprintList" :key="sprint.id">
                <RouterLink :to="`/sprint/${sprint.id}`">
                    <strong>{{ sprint.title }}</strong>
                </RouterLink>
                <span class="status">{{
                    t(`sprint_status.${sprint.status}`)
                }}</span>
                <span class="parent">{{ sprint.parent_title }}</span>
                <span class="points">
                    {{
                        t('sprint_list.points', {
                            completed: sprint.completed_story_points,
                            total: sprint.total_story_points,
                        })
                    }}
                </span>
            </li>
        </ul>

        <WlkButton v-if="nextUrl !== null" v-on:click="loadSprints(nextUrl)">{{
            t('sprint_list.load_more')
        }}</WlkButton>
    </WlkCard>
</template>

<style scoped>
.sprint-list-page {
    max-width: var(--x-large-grid-width);
    margin: auto;

    :deep(.wlk-card-header) {
        padding: 0 1rem;
    }

    .filters {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
        padding: 0 1rem;
    }

    .sprints {
        list-style: none;
        padding: 1rem;

        > li {
            display: grid;
            grid-template-columns: 2fr 1fr 2fr 1fr;
            gap: 0.5rem;
            padding: 0.5rem 0;
            border-bottom: 1px solid var(--border-color, #ccc);
        }
    }

    .empty {
        padding: 0 1rem;
    }
}
</style>
