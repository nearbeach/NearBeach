<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import {
    maxLength,
    WlkButton,
    WlkCard,
    WlkCardHeader,
    WlkDatetime,
    WlkRenderErrorMessage,
    WlkSelect,
    WlkTextInput,
} from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { useRequestForChangeStore } from '@/stores/request_for_change/request_for_change.ts';
import { useObjectStore } from '@/stores/object/object.ts';
import { usePermissionStore } from '@/stores/permissions/permission.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { RfcStatus } from '@/utils/rfc.ts';

// Define i18n
const { t } = useI18n();

// Define stores
const errorStore = useErrorStore();
const objectStore = useObjectStore();
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();

// Define refs - selects need a string/number, so "" is "not set yet"
const typeModel = ref<string | number>('');
const priorityModel = ref<string | number>('');
const riskModel = ref<string | number>('');
const impactModel = ref<string | number>('');
const leadModel = ref<string | number>('');
const versionModel = ref<string>('');
const startModel = ref<string | null>(null);
const endModel = ref<string | null>(null);
const releaseModel = ref<string | null>(null);
const buttonState = ref<'normal' | 'updating' | 'updated' | 'error'>('normal');
const errorMessage = ref<string>('');

// Define options - the values match NearBeach/utils/enums/request_for_change_enums.py
const typeOptions = computed(() => [
    { value: 4, label: t('request_for_change.type_emergency') },
    { value: 3, label: t('request_for_change.type_high') },
    { value: 2, label: t('request_for_change.type_medium') },
    { value: 1, label: t('request_for_change.type_low') },
]);
const priorityOptions = computed(() => [
    { value: 4, label: t('request_for_change.priority_critical') },
    { value: 3, label: t('request_for_change.priority_high') },
    { value: 2, label: t('request_for_change.priority_medium') },
    { value: 1, label: t('request_for_change.priority_low') },
]);
const riskOptions = computed(() => [
    { value: 5, label: t('request_for_change.risk_very_high') },
    { value: 4, label: t('request_for_change.risk_high') },
    { value: 3, label: t('request_for_change.risk_moderate') },
    { value: 2, label: t('request_for_change.risk_low') },
    { value: 1, label: t('request_for_change.risk_none') },
]);
const impactOptions = computed(() => [
    { value: 3, label: t('request_for_change.impact_high') },
    { value: 2, label: t('request_for_change.impact_medium') },
    { value: 1, label: t('request_for_change.impact_low') },
]);

// Everyone who can work on the request for change can lead it
const leadOptions = computed(() => {
    return objectStore.potential_user_list.map((user) => ({
        value: user.id,
        label: `${user.first_name} ${user.last_name}`.trim() || user.username,
    }));
});

// Define computed
const hasEditPermission = computed(
    () => permissionStore.currentObjectPermissions.currentObject > 1
);
const isDraft = computed(() => rfcStore.statusValue === RfcStatus.DRAFT);
// The lead can still be handed over after the request for change was submitted
const canEditFields = computed(() => hasEditPermission.value && isDraft.value);
const buttonLabel = computed(() =>
    t(`request_for_change.save_${buttonState.value}`)
);

// Define functions
function fillModels(): void {
    const rfc = rfcStore.rfc;
    if (rfc === null) {
        return;
    }

    typeModel.value = rfc.type?.value ?? '';
    priorityModel.value = rfc.priority.value;
    riskModel.value = rfc.risk.value;
    impactModel.value = rfc.impact.value;
    leadModel.value = rfc.lead?.id ?? '';
    versionModel.value = rfc.version_number;
    startModel.value = rfc.implementation_start_date;
    endModel.value = rfc.implementation_end_date;
    releaseModel.value = rfc.implementation_release_date;
}

function toNumberOrNull(value: string | number): number | null {
    return value === '' ? null : Number(value);
}

async function save(): Promise<void> {
    buttonState.value = 'updating';
    errorMessage.value = '';

    const body = canEditFields.value
        ? {
              type: toNumberOrNull(typeModel.value),
              priority: toNumberOrNull(priorityModel.value),
              risk: toNumberOrNull(riskModel.value),
              impact: toNumberOrNull(impactModel.value),
              lead: toNumberOrNull(leadModel.value),
              version_number: versionModel.value,
              implementation_start_date:
                  startModel.value === '' ? null : startModel.value,
              implementation_end_date:
                  endModel.value === '' ? null : endModel.value,
              implementation_release_date:
                  releaseModel.value === '' ? null : releaseModel.value,
          }
        : { lead: toNumberOrNull(leadModel.value) };

    const result = await rfcStore.patch(body);
    switch (result.status) {
        case 200:
            buttonState.value = 'updated';
            break;
        case 400:
            buttonState.value = 'error';
            errorMessage.value = Object.entries(result.data ?? {})
                .map(
                    ([field, messages]) =>
                        `${field}: ${[messages].flat().join(' ')}`
                )
                .join(' | ');
            break;
        case 403:
            buttonState.value = 'error';
            errorStore.setError(t('general_detail_component.error_forbidden'));
            errorStore.showErrorModal = true;
            break;
        default:
            buttonState.value = 'error';
            errorStore.setError(result.status);
            errorStore.showErrorModal = true;
    }

    setTimeout(() => {
        buttonState.value = 'normal';
    }, 2000);
}

// Fill the form once the request for change is loaded - and after every refresh
watch(() => rfcStore.rfc, fillModels, { immediate: true });
</script>

<template>
    <WlkCard class="rfc-details">
        <WlkCardHeader>
            <h2>{{ t('request_for_change.details_title') }}</h2>
            <p class="sub-text">
                {{ t('request_for_change.details_sub_text') }}
            </p>
        </WlkCardHeader>

        <div class="grid">
            <WlkSelect
                v-model="typeModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.type')"
                :options="typeOptions"
            />
            <WlkTextInput
                v-model="versionModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.version_number')"
                :validationRules="[maxLength(25)]"
            />
            <WlkSelect
                v-model="leadModel"
                :disabled="!hasEditPermission"
                :label="t('request_for_change.lead')"
                :options="leadOptions"
            />
            <WlkSelect
                v-model="priorityModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.priority')"
                :options="priorityOptions"
            />
            <WlkSelect
                v-model="riskModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.risk')"
                :options="riskOptions"
            />
            <WlkSelect
                v-model="impactModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.impact')"
                :options="impactOptions"
            />
            <WlkDatetime
                v-model="startModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.implementation_start_date')"
            />
            <WlkDatetime
                v-model="endModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.implementation_end_date')"
            />
            <WlkDatetime
                v-model="releaseModel"
                :disabled="!canEditFields"
                :label="t('request_for_change.implementation_release_date')"
            />
        </div>

        <WlkRenderErrorMessage v-if="errorMessage !== ''">{{
            errorMessage
        }}</WlkRenderErrorMessage>

        <WlkButton
            v-if="hasEditPermission"
            class="primary"
            :disabled="buttonState !== 'normal'"
            v-on:click="save"
        >
            {{ buttonLabel }}
        </WlkButton>
    </WlkCard>
</template>

<style scoped>
.rfc-details {
    padding: 0 0.5rem;

    @media (--medium-screen) {
        padding: 0.5rem 1rem;
    }

    > .grid {
        display: grid;
        grid-template-columns: minmax(0, 1fr);
        grid-column-gap: 1rem;

        @media (--medium-screen) {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
    }
}
</style>
