<script setup lang="ts">
import {
    maxLength,
    required,
    WlkCheckBox,
    WlkDate,
    WlkDatetime,
    WlkNumberInput,
    WlkSelect,
    WlkSwitch,
    WlkTextArea,
    WlkTextInput,
    type SelectOptionInterface,
} from 'whelk-ui';
import { computed, onMounted, ref, watch } from 'vue';
import { useI18n } from 'petite-vue-i18n';
import { usePermissionStore } from '@/stores/permissions/permission.ts';
import { safeFetch } from '@/composables/safeFetch.ts';
import type {
    ScheduledObjectInterface,
    ScheduledObjectPayloadInterface,
    ScheduledObjectType,
} from '@/utils/interfaces/ScheduledObjectInterface.ts';

const props = defineProps<{
    initial?: ScheduledObjectInterface | null;
    isSubmitting?: boolean;
    showActive?: boolean;
}>();

const emit = defineEmits<{
    (e: 'submit', payload: ScheduledObjectPayloadInterface): void;
}>();

// Define i18n and stores
const { t } = useI18n();
const permissionStore = usePermissionStore();

// Define data
const DAYS = [
    'monday',
    'tuesday',
    'wednesday',
    'thursday',
    'friday',
    'saturday',
    'sunday',
];
const FREQUENCIES: Record<string, string> = {
    'Set Day of the Week': 'set_day_of_the_week',
    Weekly: 'weekly',
    Fortnightly: 'fortnightly',
    Monthly: 'monthly',
    'Start of the Month': 'start_of_the_month',
    'End of the Month': 'end_of_the_month',
    'X Days before End of the Month': 'x_days_before_end_of_the_month',
};

// Define refs
const initial = props.initial ?? null;
const description = ref<string>(initial?.description ?? '');
const endCondition = ref<string>(
    initial?.end_date
        ? 'end-date'
        : initial && initial.number_of_repeats >= 0
          ? 'number-of-repeats'
          : 'never'
);
const frequency = ref<string>(initial?.frequency ?? 'Weekly');
const isActive = ref<boolean>(initial?.is_active ?? true);
const kanbanBoard = ref<string>(
    initial?.kanban_card_setup
        ? String(initial.kanban_card_setup.kanban_board)
        : ''
);
const kanbanColumn = ref<string>(
    initial?.kanban_card_setup
        ? String(initial.kanban_card_setup.kanban_column)
        : ''
);
const kanbanLevel = ref<string>(
    initial?.kanban_card_setup
        ? String(initial.kanban_card_setup.kanban_level)
        : ''
);
const numberOfRepeats = ref<number>(
    initial && initial.number_of_repeats >= 0 ? initial.number_of_repeats : 1
);
const objectEndDate = ref<string | null>(initial?.object_end_date ?? null);
const objectStartDate = ref<string | null>(initial?.object_start_date ?? null);
const objectType = ref<string>(initial?.object_type ?? 'task');
const scheduleEndDate = ref<string | null>(initial?.end_date ?? null);
const scheduleStartDate = ref<string | null>(initial?.start_date ?? null);
const selectedDay = ref<string>(
    initial?.frequency_attribute?.day_of_the_week ?? 'monday'
);
const selectedDays = ref<string[]>(
    initial?.frequency_attribute?.days_of_the_week ?? []
);
const selectedGroups = ref<number[]>(initial?.group_list ?? []);
const daysBefore = ref<number>(initial?.frequency_attribute?.days_before ?? 1);
const title = ref<string>(initial?.title ?? '');

const boardOptions = ref<SelectOptionInterface[]>([]);
const columnOptions = ref<SelectOptionInterface[]>([]);
const levelOptions = ref<SelectOptionInterface[]>([]);

// Define computed
const dayOptions = computed<SelectOptionInterface[]>(() =>
    DAYS.map((day) => ({
        value: day,
        label: t(`scheduled_object.day_${day}`),
        optGroup: '',
    }))
);
const endConditionOptions = computed<SelectOptionInterface[]>(() => [
    { value: 'never', label: t('scheduled_object.end_never'), optGroup: '' },
    { value: 'end-date', label: t('scheduled_object.end_date'), optGroup: '' },
    {
        value: 'number-of-repeats',
        label: t('scheduled_object.end_repeats'),
        optGroup: '',
    },
]);
const frequencyOptions = computed<SelectOptionInterface[]>(() =>
    Object.entries(FREQUENCIES).map(([value, key]) => ({
        value,
        label: t(`scheduled_object.frequency_${key}`),
        optGroup: '',
    }))
);
const objectTypeOptions = computed<SelectOptionInterface[]>(() =>
    (['task', 'project', 'kanban_card'] as ScheduledObjectType[]).map(
        (value) => ({
            value,
            label: t(`scheduled_object.type_${value}`),
            optGroup: '',
        })
    )
);
const isKanbanCard = computed<boolean>(
    () => objectType.value === 'kanban_card'
);
const isValid = computed<boolean>(() => {
    if (title.value.trim() === '' || title.value.length > 255) return false;
    if (selectedGroups.value.length === 0) return false;
    if (
        !objectStartDate.value ||
        !objectEndDate.value ||
        !scheduleStartDate.value
    )
        return false;
    if (
        isKanbanCard.value &&
        (!kanbanBoard.value || !kanbanColumn.value || !kanbanLevel.value)
    )
        return false;
    if (
        frequency.value === 'Set Day of the Week' &&
        selectedDays.value.length === 0
    )
        return false;
    if (endCondition.value === 'end-date' && !scheduleEndDate.value)
        return false;
    return true;
});

// Define functions
async function loadList(url: string): Promise<SelectOptionInterface[]> {
    const response = await safeFetch(url, {
        method: 'GET',
        headers: { 'Content-Type': 'application/json' },
    });
    if (response.status !== 200) return [];

    const data = await response.json();
    const rows: { id: number; title?: string; name?: string }[] = Array.isArray(
        data
    )
        ? data
        : (data.results ?? []);
    return rows.map((row) => ({
        value: String(row.id),
        label: row.title ?? row.name ?? String(row.id),
        optGroup: '',
    }));
}

async function loadBoardOptions(): Promise<void> {
    boardOptions.value = await loadList('/api/v1/kanban_board/');
}

async function loadBoardProperties(boardId: string): Promise<void> {
    columnOptions.value = await loadList(
        `/api/v1/kanban_board/${boardId}/kanban_column/`
    );
    levelOptions.value = await loadList(
        `/api/v1/kanban_board/${boardId}/kanban_level/`
    );
}

function toggleGroup(groupId: number, checked: boolean): void {
    selectedGroups.value = checked
        ? [...new Set([...selectedGroups.value, groupId])]
        : selectedGroups.value.filter((id) => id !== groupId);
}

function toggleDay(day: string, checked: boolean): void {
    selectedDays.value = checked
        ? DAYS.filter(
              (item) => item === day || selectedDays.value.includes(item)
          )
        : selectedDays.value.filter((item) => item !== day);
}

function frequencyAttribute(): ScheduledObjectPayloadInterface['frequency_attribute'] {
    switch (frequency.value) {
        case 'Set Day of the Week':
            return { days_of_the_week: selectedDays.value };
        case 'Weekly':
        case 'Fortnightly':
            return { day_of_the_week: selectedDay.value };
        case 'X Days before End of the Month':
            return { days_before: daysBefore.value };
        default:
            return {};
    }
}

function submit(): void {
    if (!isValid.value) return;

    emit('submit', {
        title: title.value,
        description: description.value,
        object_type: objectType.value as ScheduledObjectType,
        object_start_date: new Date(
            objectStartDate.value as string
        ).toISOString(),
        object_end_date: new Date(objectEndDate.value as string).toISOString(),
        kanban_card_setup: isKanbanCard.value
            ? {
                  kanban_board: Number(kanbanBoard.value),
                  kanban_column: Number(kanbanColumn.value),
                  kanban_level: Number(kanbanLevel.value),
              }
            : null,
        group_list: selectedGroups.value,
        frequency: frequency.value,
        frequency_attribute: frequencyAttribute(),
        start_date: (scheduleStartDate.value as string).slice(0, 10),
        end_date:
            endCondition.value === 'end-date'
                ? (scheduleEndDate.value as string).slice(0, 10)
                : null,
        number_of_repeats:
            endCondition.value === 'number-of-repeats'
                ? numberOfRepeats.value
                : -1,
        is_active: isActive.value,
    });
}

// Define watch and mounted
watch(objectType, (value) => {
    if (value === 'kanban_card' && boardOptions.value.length === 0)
        void loadBoardOptions();
});

watch(kanbanBoard, (value, oldValue) => {
    if (oldValue !== '' && value !== oldValue) {
        kanbanColumn.value = '';
        kanbanLevel.value = '';
    }
    if (value !== '') void loadBoardProperties(value);
});

onMounted(async () => {
    if (isKanbanCard.value) {
        await loadBoardOptions();
        if (kanbanBoard.value !== '')
            await loadBoardProperties(kanbanBoard.value);
    }
});

defineExpose({ submit, isValid });
</script>

<template>
    <form class="scheduled-object-form" v-on:submit.prevent="submit">
        <section>
            <h2>{{ t('scheduled_object.section_object') }}</h2>
            <WlkTextInput
                v-model="title"
                :label="t('scheduled_object.title')"
                :validationRules="[required(), maxLength(255)]"
            />
            <WlkTextArea
                v-model="description"
                :label="t('scheduled_object.description')"
            />
            <WlkSelect
                v-model="objectType"
                :label="t('scheduled_object.object_type')"
                :options="objectTypeOptions"
            />

            <template v-if="isKanbanCard">
                <WlkSelect
                    v-model="kanbanBoard"
                    :label="t('scheduled_object.kanban_board')"
                    :options="boardOptions"
                />
                <WlkSelect
                    v-model="kanbanColumn"
                    :label="t('scheduled_object.kanban_column')"
                    :options="columnOptions"
                />
                <WlkSelect
                    v-model="kanbanLevel"
                    :label="t('scheduled_object.kanban_level')"
                    :options="levelOptions"
                />
            </template>

            <WlkDatetime
                v-model="objectStartDate"
                :label="t('scheduled_object.object_start_date')"
            />
            <WlkDatetime
                v-model="objectEndDate"
                :label="t('scheduled_object.object_end_date')"
            />
            <p class="hint">{{ t('scheduled_object.object_dates_hint') }}</p>

            <fieldset class="groups">
                <legend>{{ t('scheduled_object.groups') }}</legend>
                <WlkCheckBox
                    v-for="group in permissionStore.getUserGroups"
                    :id="`group-${group.value}`"
                    :key="String(group.value)"
                    :label="String(group.label)"
                    :modelValue="selectedGroups.includes(Number(group.value))"
                    v-on:update:modelValue="
                        (checked: boolean) =>
                            toggleGroup(Number(group.value), checked)
                    "
                />
            </fieldset>
        </section>

        <section>
            <h2>{{ t('scheduled_object.section_schedule') }}</h2>
            <WlkSelect
                v-model="frequency"
                :label="t('scheduled_object.frequency')"
                :options="frequencyOptions"
            />

            <fieldset v-if="frequency === 'Set Day of the Week'" class="days">
                <legend>{{ t('scheduled_object.days') }}</legend>
                <WlkCheckBox
                    v-for="day in DAYS"
                    :id="`day-${day}`"
                    :key="day"
                    :label="t(`scheduled_object.day_${day}`)"
                    :modelValue="selectedDays.includes(day)"
                    v-on:update:modelValue="
                        (checked: boolean) => toggleDay(day, checked)
                    "
                />
            </fieldset>
            <WlkSelect
                v-else-if="
                    frequency === 'Weekly' || frequency === 'Fortnightly'
                "
                v-model="selectedDay"
                :label="t('scheduled_object.day')"
                :options="dayOptions"
            />
            <WlkNumberInput
                v-else-if="frequency === 'X Days before End of the Month'"
                v-model="daysBefore"
                :label="t('scheduled_object.days_before')"
            />

            <WlkDate
                v-model="scheduleStartDate"
                :label="t('scheduled_object.start_date')"
            />
            <WlkSelect
                v-model="endCondition"
                :label="t('scheduled_object.end_condition')"
                :options="endConditionOptions"
            />
            <WlkDate
                v-if="endCondition === 'end-date'"
                v-model="scheduleEndDate"
                :label="t('scheduled_object.end_date')"
            />
            <WlkNumberInput
                v-if="endCondition === 'number-of-repeats'"
                v-model="numberOfRepeats"
                :label="t('scheduled_object.number_of_repeats')"
            />
            <WlkSwitch
                v-if="showActive"
                v-model="isActive"
                :label="t('scheduled_object.is_active')"
            />
        </section>

        <slot :is-valid="isValid" :submit="submit" />
    </form>
</template>

<style scoped>
.scheduled-object-form {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 0.5rem;

    @media (--large-screen) {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        column-gap: 2rem;
    }

    fieldset {
        border: 0;
        padding: 0;
        margin: 0.5rem 0;
    }

    .hint {
        font-size: 0.85rem;
    }
}
</style>
