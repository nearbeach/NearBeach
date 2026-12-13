<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import { WlkButton, WlkRichText } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { useRequestForChangeStore } from '@/stores/request_for_change/request_for_change.ts';
import { usePermissionStore } from '@/stores/permissions/permission.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { RfcStatus } from '@/utils/rfc.ts';

// Define props - field is the request for change field the rich text edits
const props = defineProps<{
    field:
        | 'risk_and_impact_analysis'
        | 'implementation_plan'
        | 'backout_plan'
        | 'test_plan';
}>();

// Define i18n
const { t } = useI18n();

// Define stores
const errorStore = useErrorStore();
const permissionStore = usePermissionStore();
const rfcStore = useRequestForChangeStore();

// Define refs
const model = ref<string>(rfcStore.rfc?.[props.field] ?? '');
const buttonState = ref<'normal' | 'updating' | 'updated' | 'error'>('normal');

// Keep the editor in step with the loaded request for change
watch(
    () => rfcStore.rfc?.[props.field],
    (value) => {
        model.value = value ?? '';
    }
);

// Define computed
const canEdit = computed(() => {
    return (
        rfcStore.statusValue === RfcStatus.DRAFT &&
        permissionStore.currentObjectPermissions.currentObject > 1
    );
});

const buttonLabel = computed(() => {
    return t(`request_for_change.save_${buttonState.value}`);
});

// Define functions
async function save(): Promise<void> {
    buttonState.value = 'updating';

    const result = await rfcStore.patch({ [props.field]: model.value });
    switch (result.status) {
        case 200:
            buttonState.value = 'updated';
            break;
        case 403:
            buttonState.value = 'error';
            errorStore.setError(t('general_detail_component.error_forbidden'));
            errorStore.showErrorModal = true;
            break;
        default:
            buttonState.value = 'error';
            errorStore.setError(JSON.stringify(result.data ?? result.status));
            errorStore.showErrorModal = true;
    }

    setTimeout(() => {
        buttonState.value = 'normal';
    }, 2000);
}
</script>

<template>
    <div class="rfc-plan">
        <WlkRichText
            v-model="model"
            :label="t(`request_for_change.${props.field}`)"
            :placeholderText="
                t(`request_for_change.${props.field}_placeholder`)
            "
            :readOnly="!canEdit"
        />
        <WlkButton
            v-if="canEdit"
            class="primary"
            :disabled="buttonState !== 'normal'"
            v-on:click="save"
        >
            {{ buttonLabel }}
        </WlkButton>
    </div>
</template>
