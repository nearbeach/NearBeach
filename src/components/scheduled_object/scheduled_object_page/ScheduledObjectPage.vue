<script setup lang="ts">
import {
    WlkButton,
    WlkCard,
    WlkCardFooter,
    WlkCardHeader,
    WlkTabs,
    type TabHeaderInterface,
} from 'whelk-ui';
import { computed, onMounted, ref } from 'vue';
import { useRoute } from 'vue-router';
import { useI18n } from 'petite-vue-i18n';
import router from '@/router/router.ts';
import { getCsrfToken } from '@/composables/getCsrfToken.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { useObjectStore } from '@/stores/object/object.ts';
import { usePermissionStore } from '@/stores/permissions/permission.ts';
import { AuditComponent } from '@/components/object_components/audit';
import { ScheduledObjectForm } from '@/components/scheduled_object/scheduled_object_form';
import type {
    ScheduledObjectInterface,
    ScheduledObjectPayloadInterface,
} from '@/utils/interfaces/ScheduledObjectInterface.ts';

const { t } = useI18n();
const errorStore = useErrorStore();
const objectStore = useObjectStore();
const permissionStore = usePermissionStore();
const route = useRoute();

const isDeleting = ref<boolean>(false);
const isSaving = ref<boolean>(false);
const savedMessage = ref<string>('');
const scheduledObject = ref<ScheduledObjectInterface | null>(null);

const canEdit = computed<boolean>(
    () => permissionStore.maximumPermissions.scheduled_object >= 2
);
const canDelete = computed<boolean>(
    () => permissionStore.maximumPermissions.scheduled_object >= 4
);
const tabList = computed<TabHeaderInterface[]>(() => [
    { label: t('scheduled_object.activity'), for: 'activity' },
]);

const url = `/api/v1/scheduled_object/${route.params.id}/`;
const headers = () => ({
    'Content-Type': 'application/json',
    'X-CSRFTOKEN': getCsrfToken(),
});

async function handleFailure(response: Response): Promise<void> {
    switch (response.status) {
        case 403:
            await router.push({ name: 'forbidden' });
            break;
        case 404:
            await router.push({ name: 'not-found' });
            break;
        case 400:
            errorStore.setError(JSON.stringify(await response.json()));
            errorStore.showErrorModal = true;
            break;
        default:
            errorStore.setError(response.statusText);
            await router.push({ name: 'server-error' });
    }
}

async function loadScheduledObject(): Promise<void> {
    const response = await safeFetch(url, {
        method: 'GET',
        headers: headers(),
    });
    if (response.status !== 200) {
        await handleFailure(response);
        return;
    }

    scheduledObject.value = await response.json();

    // The activity tab reads the object store
    objectStore.$patch({
        destination: 'scheduled_object',
        id: Number(route.params.id),
        is_loaded: true,
        parent_destination: '',
        parent_id: 0,
    });
}

async function save(payload: ScheduledObjectPayloadInterface): Promise<void> {
    isSaving.value = true;
    savedMessage.value = '';

    const response = await safeFetch(url, {
        method: 'PATCH',
        headers: headers(),
        body: JSON.stringify(payload),
    });
    isSaving.value = false;

    if (response.status !== 200) {
        await handleFailure(response);
        return;
    }

    scheduledObject.value = await response.json();
    savedMessage.value = t('scheduled_object.saved');
}

async function remove(): Promise<void> {
    isDeleting.value = true;
    const response = await safeFetch(url, {
        method: 'DELETE',
        headers: headers(),
    });
    isDeleting.value = false;

    if (response.status !== 204) {
        await handleFailure(response);
        return;
    }
    await router.push('/scheduled_object');
}

onMounted(loadScheduledObject);
</script>

<template>
    <WlkCard v-if="scheduledObject" class="scheduled-object-page">
        <WlkCardHeader>
            <h1 id="main-title">{{ scheduledObject.title }}</h1>
            <p class="sub-text">
                {{
                    t('scheduled_object.run_summary', {
                        count: scheduledObject.run_count,
                    })
                }}
                <span v-if="scheduledObject.last_run">
                    {{
                        t('scheduled_object.last_run', {
                            date: scheduledObject.last_run,
                        })
                    }}
                </span>
            </p>
        </WlkCardHeader>

        <ScheduledObjectForm
            :key="scheduledObject.date_modified"
            :initial="scheduledObject"
            :is-submitting="isSaving"
            :show-active="true"
            v-on:submit="save"
        >
            <template #default="{ isValid, submit }">
                <WlkCardFooter class="form-footer">
                    <p v-if="savedMessage" role="status">{{ savedMessage }}</p>
                    <WlkButton
                        v-if="canEdit"
                        class="primary"
                        type="button"
                        :is-action-running="isSaving"
                        :disabled="!isValid"
                        v-on:click="submit"
                    >
                        <template v-slot:default>{{
                            t('scheduled_object.save')
                        }}</template>
                        <template v-slot:action-state>{{
                            t('scheduled_object.saving')
                        }}</template>
                    </WlkButton>
                    <WlkButton
                        v-if="canDelete"
                        class="danger"
                        type="button"
                        :is-action-running="isDeleting"
                        v-on:click="remove"
                    >
                        <template v-slot:default>{{
                            t('scheduled_object.delete')
                        }}</template>
                        <template v-slot:action-state>{{
                            t('scheduled_object.deleting')
                        }}</template>
                    </WlkButton>
                </WlkCardFooter>
            </template>
        </ScheduledObjectForm>

        <WlkTabs :tabList="tabList">
            <template #activity>
                <AuditComponent />
            </template>
        </WlkTabs>
    </WlkCard>
</template>

<style scoped>
.scheduled-object-page {
    border-radius: 0;
    margin: 0 auto;
    padding: 0 0.5rem;
    max-width: var(--large-grid-width);

    @media (--medium-screen) {
        border-radius: var(--border-radius);
        padding: 0.5rem 1rem;
    }

    .form-footer {
        grid-column: 1 / -1;
    }
}
</style>
