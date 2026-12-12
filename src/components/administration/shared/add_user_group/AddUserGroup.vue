<script setup lang="ts">
import {computed, onBeforeUnmount, onMounted, ref, watch} from "vue";
import {WlkButton, WlkTextInput} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {
	GroupAdminInterface,
	PagedInterface,
	PermissionSetAdminInterface,
	UserAdminInterface,
	UserGroupAdminInterface,
} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props and emits
const props = defineProps<{
	// The one thing already decided by the page this sits on - the others are picked here
	preset: { user?: number, group?: number, permission_set?: number },
}>();
const emit = defineEmits<{
	added: [],
}>();

// Define stores
const errorStore = useErrorStore();

// Define refs
const groups = ref<GroupAdminInterface[]>([]);
const isGroupLeader = ref<boolean>(false);
const isSubmitting = ref<boolean>(false);
const permissionSets = ref<PermissionSetAdminInterface[]>([]);
const selectedGroups = ref<number[]>([]);
const selectedPermissionSets = ref<number[]>([]);
const selectedUsers = ref<number[]>([]);
const statusMessage = ref<string>("");
const userSearch = ref<string>("");
const users = ref<UserAdminInterface[]>([]);

let searchTimer: ReturnType<typeof setTimeout> | undefined;

const headers = () => ({
	"Content-Type": "application/json",
	"X-CSRFTOKEN": getCsrfToken(),
});

// Define computed
const needsUsers = computed<boolean>(() => props.preset.user === undefined);
const needsGroups = computed<boolean>(() => props.preset.group === undefined);
const needsPermissionSets = computed<boolean>(() => props.preset.permission_set === undefined);

const isReady = computed<boolean>(() => {
	const users = props.preset.user !== undefined || selectedUsers.value.length > 0;
	const groups = props.preset.group !== undefined || selectedGroups.value.length > 0;
	const permissionSets = props.preset.permission_set !== undefined || selectedPermissionSets.value.length > 0;

	return users && groups && permissionSets;
});

// Define functions
async function loadList<T>(url: string): Promise<T[]> {
	const response = await safeFetch(url, {method: "GET", headers: headers()});

	if (response.status === 200) {
		const data: PagedInterface<T> = await response.json();
		return data.results;
	}

	if (response.status === 403) {
		await router.push({name: "forbidden"});
	} else {
		errorStore.setError(response.statusText);
		await router.push({name: "server-error"});
	}

	return [];
}

async function searchUsers(): Promise<void> {
	users.value = await loadList<UserAdminInterface>(
		`/api/v1/administration/user/?is_active=true&search=${encodeURIComponent(userSearch.value)}`,
	);
}

async function addPeople(): Promise<void> {
	isSubmitting.value = true;
	statusMessage.value = "";

	const body = {
		user_list: props.preset.user !== undefined ? [props.preset.user] : selectedUsers.value,
		group_list: props.preset.group !== undefined ? [props.preset.group] : selectedGroups.value,
		permission_set_list: props.preset.permission_set !== undefined
			? [props.preset.permission_set]
			: selectedPermissionSets.value,
		group_leader: isGroupLeader.value,
	};
	const response = await safeFetch(
		"/api/v1/administration/user_group/",
		{method: "POST", headers: headers(), body: JSON.stringify(body)},
	);
	isSubmitting.value = false;

	switch (response.status) {
		case 201: {
			const created: UserGroupAdminInterface[] = await response.json();
			statusMessage.value = t("add_user_group.added", {count: created.length});
			selectedGroups.value = [];
			selectedPermissionSets.value = [];
			selectedUsers.value = [];
			isGroupLeader.value = false;
			emit("added");
			break;
		}
		case 400:
		case 403:
			errorStore.setError(flattenApiErrors(await response.json()));
			errorStore.showErrorModal = true;
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

// Search once the user stops typing - nothing or 3+ characters
watch(userSearch, (value) => {
	clearTimeout(searchTimer);

	if (value.length === 0 || value.length >= 3) {
		searchTimer = setTimeout(searchUsers, 500);
	}
});

onMounted(async () => {
	if (needsUsers.value) {
		await searchUsers();
	}
	if (needsGroups.value) {
		groups.value = await loadList<GroupAdminInterface>("/api/v1/administration/group/");
	}
	if (needsPermissionSets.value) {
		permissionSets.value = await loadList<PermissionSetAdminInterface>("/api/v1/administration/permission_set/");
	}
});
onBeforeUnmount(() => clearTimeout(searchTimer));
</script>

<template>
	<section class="add-user-group" :aria-label="t('add_user_group.title')">
		<h2>{{ t("add_user_group.title") }}</h2>
		<p class="instructions">{{ t("add_user_group.instructions") }}</p>

		<fieldset v-if="needsUsers" class="choose-users">
			<legend>{{ t("add_user_group.users") }}</legend>
			<WlkTextInput :label="t('add_user_group.search_users')" v-model="userSearch"/>
			<label v-for="user in users" :key="user.id" class="choice">
				<input type="checkbox" :value="user.id" v-model="selectedUsers"/>
				{{ `${user.first_name} ${user.last_name}`.trim() || user.username }} ({{ user.username }})
			</label>
			<p class="selected-count" role="status">{{ t("add_user_group.selected", {count: selectedUsers.length}) }}</p>
		</fieldset>

		<fieldset v-if="needsGroups" class="choose-groups">
			<legend>{{ t("add_user_group.groups") }}</legend>
			<label v-for="group in groups" :key="group.id" class="choice">
				<input type="checkbox" :value="group.id" v-model="selectedGroups"/>
				{{ group.name }}
			</label>
		</fieldset>

		<fieldset v-if="needsPermissionSets" class="choose-permission-sets">
			<legend>{{ t("add_user_group.permission_sets") }}</legend>
			<label v-for="permissionSet in permissionSets" :key="permissionSet.id" class="choice">
				<input type="checkbox" :value="permissionSet.id" v-model="selectedPermissionSets"/>
				{{ permissionSet.name }}
			</label>
		</fieldset>

		<label class="choice group-leader-choice">
			<input type="checkbox" v-model="isGroupLeader"/>
			{{ t("add_user_group.group_leader") }}
		</label>

		<WlkButton
			class="primary add-button"
			:is-action-running="isSubmitting"
			:disabled="!isReady"
			v-on:click="addPeople"
		>
			<template v-slot:default>{{ t("add_user_group.add") }}</template>
			<template v-slot:action-state>{{ t("add_user_group.adding") }}</template>
		</WlkButton>
		<p v-if="statusMessage !== ''" class="add-status" role="status">{{ statusMessage }}</p>
	</section>
</template>

<style scoped>
.add-user-group {
	margin-top: 1.5rem;

	fieldset {
		border: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
		border-radius: var(--wlk-border-radius);
		margin: 0.75rem 0;
		padding: 0.5rem 0.75rem;
	}

	.choice {
		display: block;
		padding: 0.15rem 0;
	}

	.instructions, .selected-count {
		font-size: 0.85rem;
	}
}
</style>
