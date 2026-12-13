<script setup lang="ts">
import { useI18n } from 'petite-vue-i18n';
import { computed } from 'vue';
import type { SprintMemberInterface } from '@/utils/interfaces/SprintInterface.ts';
import {
    endOfDay,
    ganttBar,
    startOfDay,
    toDateInput,
} from '@/utils/sprint_dates.ts';

// Define i18n
const { t } = useI18n();

// Define props and emits
const props = defineProps<{
    editable: boolean;
    endDate: string;
    members: SprintMemberInterface[];
    startDate: string;
}>();
const emit = defineEmits<{
    (
        e: 'update-dates',
        member: SprintMemberInterface,
        startDate: string,
        endDate: string
    ): void;
}>();

// Define computed - only tasks and projects have dates (requirement items sit in the sprint without a bar)
const rows = computed(() =>
    props.members.map((member) => ({
        member,
        bar: ganttBar(
            props.startDate,
            props.endDate,
            member.start_date,
            member.end_date
        ),
        canEditDates: member.object_type !== 'requirement_item',
        isOutside: isOutsideSprint(member),
    }))
);

// Define functions
function isOutsideSprint(member: SprintMemberInterface): boolean {
    const sprintStart = toDateInput(props.startDate);
    const sprintEnd = toDateInput(props.endDate);
    const start = toDateInput(member.start_date);
    const end = toDateInput(member.end_date);

    return (
        (start !== '' && start < sprintStart) || (end !== '' && end > sprintEnd)
    );
}

function changeDate(
    member: SprintMemberInterface,
    field: 'start' | 'end',
    event: Event
): void {
    const value = (event.target as HTMLInputElement).value;
    if (value === '') {
        return;
    }

    // A task with no dates yet takes the sprint's own edge for the date that was not chosen
    const newStart =
        field === 'start'
            ? startOfDay(value)
            : (member.start_date ?? props.startDate);
    const newEnd =
        field === 'end' ? endOfDay(value) : (member.end_date ?? props.endDate);
    if (newEnd < newStart) {
        return;
    }
    emit('update-dates', member, newStart, newEnd);
}
</script>

<template>
    <section class="sprint-gantt" :aria-label="t('sprint_gantt.title')">
        <h2>{{ t('sprint_gantt.title') }}</h2>

        <p v-if="rows.length === 0" class="empty">
            {{ t('sprint_gantt.empty') }}
        </p>

        <div class="scale">
            <span>{{ toDateInput(startDate) }}</span>
            <span>{{ toDateInput(endDate) }}</span>
        </div>

        <div
            v-for="row in rows"
            :key="row.member.sprint_object_assignment_id"
            class="row"
        >
            <div class="label">
                <span class="type">{{
                    t(`sprint_members.type_${row.member.object_type}`)
                }}</span>
                {{ row.member.title }}
            </div>

            <div class="track">
                <div
                    v-if="row.bar !== null"
                    class="bar"
                    :class="{
                        closed: row.member.higher_order_status === 'Closed',
                    }"
                    :style="{
                        left: `${row.bar.left}%`,
                        width: `${row.bar.width}%`,
                    }"
                    :title="`${toDateInput(row.member.start_date)} - ${toDateInput(row.member.end_date)}`"
                ></div>
            </div>

            <p v-if="row.isOutside" class="outside" role="status">
                {{ t('sprint_gantt.outside') }}
            </p>

            <div v-if="row.canEditDates" class="dates">
                <input
                    :aria-label="
                        t('sprint_gantt.start_date_for', {
                            title: row.member.title,
                        })
                    "
                    :disabled="!editable"
                    :max="toDateInput(endDate)"
                    :min="toDateInput(startDate)"
                    :value="toDateInput(row.member.start_date)"
                    type="date"
                    v-on:change="changeDate(row.member, 'start', $event)"
                />
                <input
                    :aria-label="
                        t('sprint_gantt.end_date_for', {
                            title: row.member.title,
                        })
                    "
                    :disabled="!editable"
                    :max="toDateInput(endDate)"
                    :min="toDateInput(startDate)"
                    :value="toDateInput(row.member.end_date)"
                    type="date"
                    v-on:change="changeDate(row.member, 'end', $event)"
                />
            </div>
        </div>
    </section>
</template>

<style scoped>
.sprint-gantt {
    padding: 0 1rem 1rem;

    .scale {
        display: flex;
        justify-content: space-between;
        font-size: 0.8rem;
    }

    .row {
        display: grid;
        grid-template-columns: 1fr 2fr;
        gap: 0.5rem;
        align-items: center;
        padding: 0.25rem 0;

        .type {
            font-size: 0.75rem;
            opacity: 0.7;
            margin-right: 0.25rem;
        }

        .track {
            position: relative;
            height: 1.25rem;
            background: rgb(128 128 128 / 15%);
            border-radius: 4px;

            .bar {
                position: absolute;
                top: 0;
                bottom: 0;
                background: var(--primary-color, #3b82f6);
                border-radius: 4px;

                &.closed {
                    opacity: 0.5;
                }
            }
        }

        .outside {
            grid-column: 2;
            margin: 0;
            font-size: 0.8rem;
            color: var(--warning-color, #b45309);
        }

        .dates {
            grid-column: 2;
            display: flex;
            gap: 0.5rem;
        }
    }
}
</style>
