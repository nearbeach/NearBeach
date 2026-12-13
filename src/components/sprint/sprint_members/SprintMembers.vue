<script setup lang="ts">
import { WlkButton } from 'whelk-ui';
import { useI18n } from 'petite-vue-i18n';
import { computed, ref } from 'vue';
import { safeFetch } from '@/composables/safeFetch.ts';
import type {
    PotentialSprintMemberInterface,
    SprintMemberInterface,
} from '@/utils/interfaces/SprintInterface.ts';

// Define i18n
const { t } = useI18n();

// Define props and emits
const props = defineProps<{
    canAdd: boolean;
    members: SprintMemberInterface[];
    sprintId: number;
}>();
const emit = defineEmits<{
    (e: 'add', objectType: string, objectId: number): void;
    (e: 'remove', member: SprintMemberInterface): void;
}>();

// Define refs
const hasSearched = ref<boolean>(false);
const objectType = ref<'requirement_item' | 'project' | 'task'>('task');
const potentialList = ref<PotentialSprintMemberInterface[]>([]);
const search = ref<string>('');

// Define computed - anything added since the search no longer needs offering
const offered = computed(() =>
    potentialList.value.filter(
        (item) =>
            !props.members.some(
                (member) =>
                    member.object_type === item.object_type &&
                    member.object_id === item.object_id
            )
    )
);

// Define functions
async function searchObjects(): Promise<void> {
    const query = new URLSearchParams({
        object_type: objectType.value,
        search: search.value,
    });
    const response = await safeFetch(
        `/api/v1/sprint/${props.sprintId}/potential_member/?${query.toString()}`,
        {
            method: 'GET',
            headers: { 'Content-Type': 'application/json' },
        }
    );

    hasSearched.value = true;
    potentialList.value = response.status === 200 ? await response.json() : [];
}
</script>

<template>
    <section class="sprint-members">
        <h2>{{ t('sprint_members.title') }}</h2>

        <p v-if="members.length === 0" class="empty">
            {{ t('sprint_members.empty') }}
        </p>

        <ul class="member-list">
            <li
                v-for="member in members"
                :key="member.sprint_object_assignment_id"
            >
                <span class="type">{{
                    t(`sprint_members.type_${member.object_type}`)
                }}</span>
                <span class="title">{{ member.title }}</span>
                <span class="status">{{ member.status }}</span>
                <span class="points">{{
                    t('sprint_members.points', { points: member.story_point })
                }}</span>
                <WlkButton v-if="canAdd" v-on:click="emit('remove', member)">{{
                    t('sprint_members.remove')
                }}</WlkButton>
            </li>
        </ul>

        <form
            v-if="canAdd"
            class="add-member"
            v-on:submit.prevent="searchObjects"
        >
            <h3>{{ t('sprint_members.add_title') }}</h3>

            <label for="sprint-member-type">{{
                t('sprint_members.object_type')
            }}</label>
            <select id="sprint-member-type" v-model="objectType">
                <option value="task">
                    {{ t('sprint_members.type_task') }}
                </option>
                <option value="requirement_item">
                    {{ t('sprint_members.type_requirement_item') }}
                </option>
                <option value="project">
                    {{ t('sprint_members.type_project') }}
                </option>
            </select>

            <label for="sprint-member-search">{{
                t('sprint_members.search')
            }}</label>
            <input id="sprint-member-search" v-model="search" type="search" />

            <WlkButton type="submit" v-on:click="searchObjects">{{
                t('sprint_members.search_button')
            }}</WlkButton>

            <p v-if="hasSearched && offered.length === 0" class="empty">
                {{ t('sprint_members.no_results') }}
            </p>
            <ul class="potential-list">
                <li
                    v-for="item in offered"
                    :key="`${item.object_type}-${item.object_id}`"
                >
                    <span class="title">{{ item.title }}</span>
                    <span class="status">{{ item.status }}</span>
                    <WlkButton
                        v-on:click="
                            emit('add', item.object_type, item.object_id)
                        "
                        >{{ t('sprint_members.add') }}</WlkButton
                    >
                </li>
            </ul>
        </form>
    </section>
</template>

<style scoped>
.sprint-members {
    padding: 0 1rem 1rem;

    ul {
        list-style: none;
        padding: 0;
    }

    li {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        align-items: center;
        padding: 0.25rem 0;
    }

    .add-member {
        display: grid;
        gap: 0.5rem;
    }
}
</style>
