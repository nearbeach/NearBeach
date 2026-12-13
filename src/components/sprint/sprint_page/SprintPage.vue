<script setup lang="ts">
import { WlkButton, WlkCard, WlkCardHeader } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { computed, onMounted, ref } from 'vue';
import { RouterLink, useRoute } from 'vue-router';
import router from '@/router/router.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import { getCsrfToken } from '@/composables/getCsrfToken.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { SprintGantt } from '@/components/sprint/sprint_gantt';
import { SprintMembers } from '@/components/sprint/sprint_members';
import type {
    SprintInterface,
    SprintMemberInterface,
} from '@/utils/interfaces/SprintInterface.ts';
import { endOfDay, startOfDay, toDateInput } from '@/utils/sprint_dates.ts';
import { formatApiErrors } from '@/utils/format_api_errors.ts';

// Define i18n
const { t } = useI18n();

// Define route and stores
const route = useRoute();
const errorStore = useErrorStore();

// Define refs
const confirmDelete = ref<boolean>(false);
const editEnd = ref<string>('');
const editStart = ref<string>('');
const editTitle = ref<string>('');
const isEditing = ref<boolean>(false);
const sprint = ref<SprintInterface | null>(null);

// Define computed
const isFinished = computed(() => sprint.value?.status === 'Finished');
// Editing needs level 2 on the parent - the server checks again, this only hides what would be refused
const canEdit = computed(
    () => !isFinished.value && (sprint.value?.user_level ?? 0) >= 2
);
const parentLink = computed(() => {
    if (sprint.value?.project) {
        return {
            to: `/project/${sprint.value.project.id}`,
            title: sprint.value.project.title,
        };
    }
    if (sprint.value?.requirement) {
        return {
            to: `/requirement/${sprint.value.requirement.id}`,
            title: sprint.value.requirement.title,
        };
    }
    return null;
});
const progress = computed(() => {
    if (!sprint.value || sprint.value.total_story_points === 0) {
        return 0;
    }
    return Math.round(
        (sprint.value.completed_story_points /
            sprint.value.total_story_points) *
            100
    );
});

// Define functions
function headers(): Record<string, string> {
    return {
        'Content-Type': 'application/json',
        'X-CSRFTOKEN': getCsrfToken(),
    };
}

/** Shared handling for the statuses every call can return. True when the call worked */
async function handle(response: Response, ok: number[]): Promise<boolean> {
    if (ok.includes(response.status)) {
        return true;
    }

    switch (response.status) {
        case 400: {
            const data: unknown = await response.json();
            errorStore.setError(formatApiErrors(data));
            errorStore.showErrorModal = true;
            break;
        }
        case 403:
            await router.push({ name: 'forbidden' });
            break;
        case 404:
            await router.push({ name: 'not-found' });
            break;
        default:
            errorStore.setError(response.statusText);
            await router.push({ name: 'server-error' });
    }
    return false;
}

async function loadSprint(): Promise<void> {
    const response = await safeFetch(`/api/v1/sprint/${route.params.id}/`, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
    });

    if (await handle(response, [200])) {
        sprint.value = await response.json();
    }
}

function startEditing(): void {
    if (sprint.value === null) {
        return;
    }
    editTitle.value = sprint.value.title;
    editStart.value = toDateInput(sprint.value.start_date);
    editEnd.value = toDateInput(sprint.value.end_date);
    isEditing.value = true;
}

async function saveEdit(): Promise<void> {
    const response = await safeFetch(`/api/v1/sprint/${route.params.id}/`, {
        method: 'PATCH',
        headers: headers(),
        body: JSON.stringify({
            title: editTitle.value,
            start_date: startOfDay(editStart.value),
            end_date: endOfDay(editEnd.value),
        }),
    });

    if (await handle(response, [200])) {
        isEditing.value = false;
        await loadSprint();
    }
}

async function changeStatus(action: 'start' | 'finish'): Promise<void> {
    const response = await safeFetch(
        `/api/v1/sprint/${route.params.id}/${action}/`,
        {
            method: 'POST',
            headers: headers(),
        }
    );

    if (await handle(response, [200])) {
        await loadSprint();
    }
}

async function deleteSprint(): Promise<void> {
    // First click asks, second click deletes
    if (!confirmDelete.value) {
        confirmDelete.value = true;
        return;
    }

    const response = await safeFetch(`/api/v1/sprint/${route.params.id}/`, {
        method: 'DELETE',
        headers: headers(),
    });

    if (await handle(response, [204])) {
        await router.push(parentLink.value?.to ?? '/sprint');
    }
}

async function addMember(objectType: string, objectId: number): Promise<void> {
    const response = await safeFetch(
        `/api/v1/sprint/${route.params.id}/member/`,
        {
            method: 'POST',
            headers: headers(),
            body: JSON.stringify({
                object_type: objectType,
                object_id: [objectId],
            }),
        }
    );

    if (await handle(response, [201])) {
        await loadSprint();
    }
}

async function removeMember(member: SprintMemberInterface): Promise<void> {
    const response = await safeFetch(
        `/api/v1/sprint/${route.params.id}/member/${member.sprint_object_assignment_id}/`,
        { method: 'DELETE', headers: headers() }
    );

    if (await handle(response, [204])) {
        await loadSprint();
    }
}

/** Moving a bar changes the task or project itself - the sprint only holds a link to it */
async function updateDates(
    member: SprintMemberInterface,
    startDate: string,
    endDate: string
): Promise<void> {
    const response = await safeFetch(
        `/api/v1/${member.object_type}/${member.object_id}/`,
        {
            method: 'PATCH',
            headers: headers(),
            body: JSON.stringify({ start_date: startDate, end_date: endDate }),
        }
    );

    if (await handle(response, [200])) {
        await loadSprint();
    }
}

onMounted(loadSprint);
</script>

<template>
    <div v-if="sprint !== null" class="sprint-page">
        <WlkCard>
            <WlkCardHeader>
                <h1 id="main-title">{{ sprint.title }}</h1>
                <p class="sub-text">
                    <span class="status">{{
                        t(`sprint_status.${sprint.status}`)
                    }}</span>
                    <template v-if="parentLink !== null">
                        <RouterLink :to="parentLink.to">{{
                            parentLink.title
                        }}</RouterLink>
                    </template>
                </p>
            </WlkCardHeader>

            <div class="summary">
                <span
                    >{{ toDateInput(sprint.start_date) }} -
                    {{ toDateInput(sprint.end_date) }}</span
                >
                <span>
                    {{
                        t('sprint_page.points', {
                            completed: sprint.completed_story_points,
                            total: sprint.total_story_points,
                        })
                    }}
                </span>
                <progress
                    :aria-label="t('sprint_page.progress')"
                    max="100"
                    :value="progress"
                ></progress>
            </div>

            <div v-if="canEdit" class="actions">
                <WlkButton
                    v-if="sprint.status === 'Draft'"
                    class="primary"
                    v-on:click="changeStatus('start')"
                >
                    {{ t('sprint_page.start') }}
                </WlkButton>
                <WlkButton
                    v-if="sprint.status === 'Current'"
                    class="primary"
                    v-on:click="changeStatus('finish')"
                >
                    {{ t('sprint_page.finish') }}
                </WlkButton>
                <WlkButton v-on:click="startEditing">{{
                    t('sprint_page.edit')
                }}</WlkButton>
                <WlkButton v-on:click="deleteSprint">
                    {{
                        confirmDelete
                            ? t('sprint_page.confirm_delete')
                            : t('sprint_page.delete')
                    }}
                </WlkButton>
            </div>

            <form v-if="isEditing" class="edit" v-on:submit.prevent="saveEdit">
                <label for="edit-sprint-title">{{
                    t('new_sprint.name')
                }}</label>
                <input
                    id="edit-sprint-title"
                    v-model="editTitle"
                    maxlength="100"
                    type="text"
                />
                <label for="edit-sprint-start">{{
                    t('new_sprint.start_date')
                }}</label>
                <input id="edit-sprint-start" v-model="editStart" type="date" />
                <label for="edit-sprint-end">{{
                    t('new_sprint.end_date')
                }}</label>
                <input
                    id="edit-sprint-end"
                    v-model="editEnd"
                    :min="editStart"
                    type="date"
                />
                <WlkButton
                    class="primary"
                    type="submit"
                    v-on:click="saveEdit"
                    >{{ t('sprint_page.save') }}</WlkButton
                >
                <WlkButton v-on:click="isEditing = false">{{
                    t('sprint_page.cancel')
                }}</WlkButton>
            </form>
        </WlkCard>

        <WlkCard>
            <SprintGantt
                :editable="canEdit"
                :end-date="sprint.end_date"
                :members="sprint.members"
                :start-date="sprint.start_date"
                v-on:update-dates="updateDates"
            />
        </WlkCard>

        <WlkCard>
            <SprintMembers
                :can-add="canEdit"
                :members="sprint.members"
                :sprint-id="sprint.id"
                v-on:add="addMember"
                v-on:remove="removeMember"
            />
        </WlkCard>
    </div>
</template>

<style scoped>
.sprint-page {
    max-width: var(--x-large-grid-width);
    margin: auto;
    display: grid;
    gap: 1rem;

    :deep(.wlk-card-header) {
        padding: 0 1rem;
    }

    .status {
        margin-right: 0.75rem;
        font-weight: bold;
    }

    .summary,
    .actions,
    .edit {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
        padding: 0.5rem 1rem;
    }
}
</style>
