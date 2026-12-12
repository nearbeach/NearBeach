<script setup lang="ts">
import { computed, ref } from 'vue';
import {
    WlkModalHeader,
    WlkModal,
    WlkModalFooter,
    WlkButton,
    WlkTextInput,
    WlkTextArea,
    WlkSelect,
    type SelectOptionInterface,
    required,
    maxLength,
    minLength,
} from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { useKanbanCardStore } from '@/stores/kanban_card/kanban_card.ts';
import { useObjectStore } from '@/stores/object/object.ts';
import { useErrorStore } from '@/stores/error/error.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import { getCsrfToken } from '@/composables/getCsrfToken.ts';
import type { KanbanCardInterface } from '@/utils/interfaces/KanbanCardInterface.ts';

// Define i18n
const { t } = useI18n();

// Define model
const model = defineModel<boolean>();

// Define stores
const errorStore = useErrorStore();
const kanbanCardStore = useKanbanCardStore();
const objectStore = useObjectStore();

// Define refs
const isTitleValid = ref<boolean>(true);
const isSaving = ref<boolean>(false);

// Define computed
const kanbanColumnOptions = computed<SelectOptionInterface[]>(() => {
    return (
        objectStore.kanban_column?.map<SelectOptionInterface>((column) => {
            return { label: column.name, value: column.id };
        }) ?? []
    );
});

const kanbanLevelOptions = computed<SelectOptionInterface[]>(() => {
    return (
        objectStore.kanban_level?.map<SelectOptionInterface>((level) => {
            return { label: level.name, value: level.id };
        }) ?? []
    );
});

const priorityOptions = computed<SelectOptionInterface[]>(() => {
    return [
        { label: t('object_priority.highest'), value: '0' },
        { label: t('object_priority.high'), value: '1' },
        { label: t('object_priority.normal'), value: '2' },
        { label: t('object_priority.low'), value: '3' },
        { label: t('object_priority.lowest'), value: '4' },
    ];
});

const priorityModel = computed<string>({
    get: () => String(kanbanCardStore.priority.value),
    set: (value) => {
        const label =
            priorityOptions.value.find((row) => row.value === value)?.label ??
            '';
        kanbanCardStore.priority = {
            value: String(value),
            label: String(label),
        };
    },
});

const modalClass = computed(() => {
    return model.value ? 'open' : '';
});

// Define functions
function closeModal() {
    model.value = false;
}

async function saveCard() {
    if (!isTitleValid.value || isSaving.value) {
        return;
    }
    isSaving.value = true;

    const response = await safeFetch(
        `/api/v1/kanban_board/${objectStore.id}/kanban_card/${kanbanCardStore.id}/`,
        {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFTOKEN': getCsrfToken(),
            },
            body: JSON.stringify({
                title: kanbanCardStore.title,
                description: kanbanCardStore.description,
                priority: parseInt(kanbanCardStore.priority.value),
                kanban_column: kanbanCardStore.kanban_column,
                kanban_level: kanbanCardStore.kanban_level,
            }),
        }
    );
    isSaving.value = false;

    switch (response.status) {
        case 200: {
            const data: KanbanCardInterface = await response.json();
            objectStore.updateKanbanCard(data);
            closeModal();
            break;
        }
        case 400: {
            // Keep the modal open so the user can correct the card
            const data: Record<string, string[]> = await response.json();
            errorStore.setError(Object.values(data).flat().join(' || '));
            errorStore.showErrorModal = true;
            break;
        }
        case 403:
            closeModal();
            errorStore.setError(t('general_detail_component.error_forbidden'));
            errorStore.showErrorModal = true;
            break;
        default:
            closeModal();
            errorStore.setError(response.statusText);
            errorStore.showErrorModal = true;
            break;
    }
}
</script>

<template>
    <WlkModal :class="modalClass">
        <WlkModalHeader>
            <div class="modal-header-row">
                <h3>{{ t('kanban_card.edit_title') }}</h3>
            </div>
        </WlkModalHeader>
        <WlkTextInput
            :label="t('kanban_card.title_label')"
            :placeholder="t('kanban_card.title_placeholder')"
            v-model="kanbanCardStore.title"
            :validationRules="[required(), maxLength(255), minLength(5)]"
            v-on:change="
                (event: { isValid: boolean }) => (isTitleValid = event.isValid)
            "
        />
        <WlkTextArea
            :label="t('kanban_card.description_label')"
            v-model="kanbanCardStore.description"
        />
        <WlkSelect
            :label="t('kanban_card.priority_label')"
            v-model="priorityModel"
            :options="priorityOptions"
        />
        <div class="location">
            <WlkSelect
                :label="t('kanban_card.column_label')"
                v-model="kanbanCardStore.kanban_column"
                :options="kanbanColumnOptions"
            />
            <WlkSelect
                :label="t('kanban_card.level_label')"
                v-model="kanbanCardStore.kanban_level"
                :options="kanbanLevelOptions"
            />
        </div>
        <WlkModalFooter class="wlk-modal-footer">
            <WlkButton class="danger compact" @click="closeModal">{{
                t('kanban_card.close')
            }}</WlkButton>
            <WlkButton
                class="success compact"
                :disabled="!isTitleValid || isSaving"
                @click="saveCard"
                >{{ t('kanban_card.save') }}</WlkButton
            >
        </WlkModalFooter>
    </WlkModal>
</template>

<style scoped>
.location {
    display: flex;
    flex-direction: row;

    > div {
        width: 100%;

        &:first-child {
            margin-right: 0.5rem;
        }

        &:last-child {
            margin-left: 0.5rem;
        }
    }
}

.wlk-modal-footer {
    display: flex;
    justify-content: space-between;
    padding-top: 1rem;
}
</style>
