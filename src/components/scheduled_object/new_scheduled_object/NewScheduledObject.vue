<script setup lang="ts">
import { WlkButton, WlkCard, WlkCardFooter, WlkCardHeader } from 'whelk-ui';
import { onMounted, ref } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import router from '@/router/router.ts';
import { getCsrfToken } from '@/composables/getCsrfToken.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { usePermissionStore } from '@/stores/permissions/permission.ts';
import { ScheduledObjectForm } from '@/components/scheduled_object/scheduled_object_form';
import type { ScheduledObjectPayloadInterface } from '@/utils/interfaces/ScheduledObjectInterface.ts';

const { t } = useI18n();
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();

const isSubmitting = ref<boolean>(false);

async function createScheduledObject(
    payload: ScheduledObjectPayloadInterface
): Promise<void> {
    isSubmitting.value = true;

    const response = await safeFetch('/api/v1/scheduled_object/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFTOKEN': getCsrfToken(),
        },
        body: JSON.stringify(payload),
    });
    isSubmitting.value = false;

    switch (response.status) {
        case 201: {
            const data: { id: number } = await response.json();
            await router.push(`/scheduled_object/${data.id}`);
            break;
        }
        case 400: {
            // Stay on the page - the user can fix the form
            const data = await response.json();
            errorStore.setError(
                typeof data === 'string' ? data : JSON.stringify(data)
            );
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

onMounted(async () => {
    if (permissionStore.maximumPermissions.scheduled_object < 3) {
        await router.push({ name: 'forbidden' });
    }
});
</script>

<template>
    <WlkCard class="new-scheduled-object">
        <WlkCardHeader>
            <h1 id="main-title">{{ t('scheduled_object.new_title') }}</h1>
            <p class="sub-text">{{ t('new_object.sub_title') }}</p>
        </WlkCardHeader>

        <ScheduledObjectForm
            :is-submitting="isSubmitting"
            v-on:submit="createScheduledObject"
        >
            <template #default="{ isValid, submit }">
                <WlkCardFooter class="form-footer">
                    <WlkButton
                        class="primary"
                        type="button"
                        :is-action-running="isSubmitting"
                        :disabled="!isValid"
                        v-on:click="submit"
                    >
                        <template v-slot:default>{{
                            t('new_object.button_create')
                        }}</template>
                        <template v-slot:action-state>{{
                            t('new_object.button_submitting')
                        }}</template>
                    </WlkButton>
                </WlkCardFooter>
            </template>
        </ScheduledObjectForm>
    </WlkCard>
</template>

<style scoped>
.new-scheduled-object {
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
