<script setup lang="ts">
import { computed, ref } from 'vue';
import { WlkButton, WlkCard, WlkRenderErrorMessage } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import {
    useRequestForChangeStore,
    type RfcActionResult,
} from '@/stores/request_for_change/request_for_change.ts';
import { usePermissionStore } from '@/stores/permissions/permission.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { RFC_TRANSITIONS, RfcStatus } from '@/utils/rfc.ts';

// Define i18n
const { t } = useI18n();

// Define stores
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();

// Define refs
const isBusy = ref<boolean>(false);
const errorLines = ref<string[]>([]);

// Define computed
const canEdit = computed(
    () => permissionStore.currentObjectPermissions.currentObject > 1
);
const isDraft = computed(() => rfcStore.statusValue === RfcStatus.DRAFT);
const isWaiting = computed(
    () => rfcStore.statusValue === RfcStatus.WAITING_FOR_APPROVAL
);
const nextStatuses = computed(() =>
    canEdit.value ? (RFC_TRANSITIONS[rfcStore.statusValue] ?? []) : []
);

// Define functions
function statusButtonLabel(status: RfcStatus): string {
    return t(`request_for_change.move_to_${status}`);
}

async function run(action: () => Promise<RfcActionResult>): Promise<void> {
    isBusy.value = true;
    errorLines.value = [];

    const result = await action();
    switch (result.status) {
        case 200:
            break;
        case 400:
            // One line per field that is missing (submit) or the reason the move is not allowed
            errorLines.value = Object.entries(result.data ?? {}).map(
                ([field, messages]) => {
                    const text = [messages].flat().join(' ');
                    return field === 'status'
                        ? text
                        : `${t(`request_for_change.${field}`)}: ${text}`;
                }
            );
            break;
        case 403:
            errorLines.value = [t('request_for_change.error_forbidden')];
            break;
        default:
            errorStore.setError(result.status);
            errorStore.showErrorModal = true;
    }

    isBusy.value = false;
}
</script>

<template>
    <WlkCard class="rfc-status">
        <h3>{{ t('request_for_change.status') }}</h3>
        <p class="current-status">{{ rfcStore.rfc?.status.label }}</p>

        <div class="actions">
            <WlkButton
                v-if="isDraft && canEdit"
                class="primary"
                :disabled="isBusy"
                v-on:click="run(() => rfcStore.submit())"
            >
                {{ t('request_for_change.submit_for_approval') }}
            </WlkButton>

            <template v-if="isWaiting && rfcStore.canApprove">
                <WlkButton
                    class="primary"
                    :disabled="isBusy"
                    v-on:click="run(() => rfcStore.approve())"
                >
                    {{ t('request_for_change.approve') }}
                </WlkButton>
                <WlkButton
                    class="danger"
                    :disabled="isBusy"
                    v-on:click="run(() => rfcStore.reject())"
                >
                    {{ t('request_for_change.reject') }}
                </WlkButton>
            </template>

            <WlkButton
                v-for="status in nextStatuses"
                :key="status"
                :disabled="isBusy"
                v-on:click="run(() => rfcStore.changeStatus(status))"
            >
                {{ statusButtonLabel(status) }}
            </WlkButton>
        </div>

        <WlkRenderErrorMessage v-if="errorLines.length > 0">
            <span v-for="line in errorLines" :key="line">{{ line }}<br /></span>
        </WlkRenderErrorMessage>

        <div v-if="rfcStore.approvals.length > 0" class="approvals">
            <h4>{{ t('request_for_change.approvals') }}</h4>
            <ul>
                <li
                    v-for="approval in rfcStore.approvals"
                    :key="approval.group_approval_id"
                >
                    <span class="group">{{ approval.group.name }}</span>
                    <span class="approval">{{ approval.approval.label }}</span>
                </li>
            </ul>
        </div>
    </WlkCard>
</template>

<style scoped>
.rfc-status {
    padding: 0.5rem;

    > .current-status {
        font-weight: bold;
        margin: 0 0 0.5rem 0;
    }

    > .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-bottom: 0.5rem;
    }

    > .approvals > ul {
        list-style: none;
        margin: 0;
        padding: 0;

        > li {
            display: flex;
            justify-content: space-between;
            padding: 0.25rem 0;
        }
    }
}
</style>
