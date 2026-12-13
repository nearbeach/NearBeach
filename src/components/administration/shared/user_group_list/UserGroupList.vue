<script setup lang="ts">
import {onMounted, ref, watch} from "vue";
import {WlkButton} from "whelk-ui";
import {useI18n} from "petite-vue-i18n";
import ConfirmDeleteModal from "@/components/administration/shared/confirm_delete_modal/ConfirmDeleteModal.vue";
import {flattenApiErrors} from "@/composables/flattenApiErrors.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {safeFetch} from "@/composables/safeFetch.ts";
import router from "@/router/router.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {PagedInterface, UserGroupAdminInterface} from "@/utils/interfaces/AdministrationInterface.ts";

// Define i18n
const {t} = useI18n();

// Define props
const props = defineProps<{
	// Which rows to list - exactly one of them, e.g. {group: 2}
	filter: { user?: number, group?: number, permission_set?: number },
	// Which columns to show - the one being filtered on is already known
	showUser?: boolean,
	showGroup?: boolean,
	showPermissionSet?: boolean,
	canEdit: boolean,
	canDelete: boolean,
	// Change it to load the rows again, e.g. after adding people
	refreshKey?: number,
}>();

// Define stores
const errorStore = useErrorStore();

// Define refs
const deleteId = ref<number | null>(null);
const isDeleting = ref<boolean>(false);
const nextPage = ref<string | null>(null);
const rows = ref<UserGroupAdminInterface[]>([]);

const headers = () => ({
	"Content-Type": "application/json",
	"X-CSRFTOKEN": getCsrfToken(),
});

// Define functions
function filterQuery(): string {
	return Object.entries(props.filter).map(([key, value]) => `${key}=${value}`).join("&");
}

async function load(url: string, append: boolean): Promise<void> {
	const response = await safeFetch(url, {method: "GET", headers: headers()});

	switch (response.status) {
		case 200: {
			const data: PagedInterface<UserGroupAdminInterface> = await response.json();
			rows.value = append ? [...rows.value, ...data.results] : data.results;
			nextPage.value = data.next;
			break;
		}
		case 403:
			await router.push({name: "forbidden"});
			break;
		default:
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

function loadRows(): Promise<void> {
	return load(`/api/v1/administration/user_group/?${filterQuery()}`, false);
}

function showMore(): Promise<void> {
	const next = new URL(nextPage.value ?? "", window.location.origin);
	return load(`${next.pathname}${next.search}`, true);
}

async function setGroupLeader(row: UserGroupAdminInterface, event: Event): Promise<void> {
	const checkbox = event.target as HTMLInputElement;
	const wanted = checkbox.checked;

	const response = await safeFetch(
		`/api/v1/administration/user_group/${row.id}/`,
		{method: "PATCH", headers: headers(), body: JSON.stringify({group_leader: wanted})},
	);

	switch (response.status) {
		case 200:
			row.group_leader = wanted;
			break;
		case 400:
		case 403: {
			// Put the box back the way it was and say why
			checkbox.checked = row.group_leader;
			errorStore.setError(flattenApiErrors(await response.json()));
			errorStore.showErrorModal = true;
			break;
		}
		default:
			checkbox.checked = row.group_leader;
			errorStore.setError(response.statusText);
			await router.push({name: "server-error"});
	}
}

async function removeRow(): Promise<void> {
	isDeleting.value = true;
	const response = await safeFetch(
		`/api/v1/administration/user_group/${deleteId.value}/`,
		{method: "DELETE", headers: headers()},
	);
	isDeleting.value = false;
	deleteId.value = null;

	switch (response.status) {
		case 204:
		case 404:
			await loadRows();
			break;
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

watch(() => props.refreshKey, loadRows);
onMounted(loadRows);
</script>

<template>
	<div class="user-group-list">
		<table v-if="rows.length > 0">
			<thead>
				<tr>
					<th v-if="showUser">{{ t("user_group_list.user") }}</th>
					<th v-if="showGroup">{{ t("user_group_list.group") }}</th>
					<th v-if="showPermissionSet">{{ t("user_group_list.permission_set") }}</th>
					<th>{{ t("user_group_list.group_leader") }}</th>
					<th v-if="canDelete"><span class="hidden-visually">{{ t("user_group_list.actions") }}</span></th>
				</tr>
			</thead>
			<tbody>
				<tr v-for="row in rows" :key="row.id" class="user-group-row">
					<td v-if="showUser">
						<RouterLink :to="`/settings/user/${row.user}/`">
							{{ `${row.first_name} ${row.last_name}`.trim() || row.username }}
						</RouterLink>
					</td>
					<td v-if="showGroup">
						<RouterLink :to="`/settings/group/${row.group}/`">{{ row.group_name }}</RouterLink>
					</td>
					<td v-if="showPermissionSet">
						<RouterLink :to="`/settings/permission_set/${row.permission_set}/`">
							{{ row.permission_set_name }}
						</RouterLink>
					</td>
					<td>
						<input
							type="checkbox"
							class="group-leader"
							:checked="row.group_leader"
							:disabled="!canEdit"
							:aria-label="t('user_group_list.group_leader')"
							v-on:change="setGroupLeader(row, $event)"
						/>
					</td>
					<td v-if="canDelete">
						<WlkButton class="remove-row" v-on:click="deleteId = row.id">
							{{ t("user_group_list.remove") }}
						</WlkButton>
					</td>
				</tr>
			</tbody>
		</table>
		<p v-else class="no-rows" role="status">{{ t("user_group_list.empty") }}</p>

		<WlkButton v-if="nextPage !== null" class="show-more" v-on:click="showMore">
			{{ t("admin_search_list.show_more") }}
		</WlkButton>

		<ConfirmDeleteModal
			v-if="deleteId !== null"
			:title="t('user_group_list.remove_title')"
			:message="t('user_group_list.remove_message')"
			:is-deleting="isDeleting"
			v-on:cancel="deleteId = null"
			v-on:confirm="removeRow"
		/>
	</div>
</template>

<style scoped>
.user-group-list {
	overflow-x: auto;

	table {
		width: 100%;
		border-collapse: collapse;
	}

	th, td {
		text-align: left;
		padding: 0.4rem 0.5rem;
		border-bottom: var(--wlk-border-width) var(--wlk-border-style) var(--wlk-neutral-colour-8);
	}

	a {
		color: var(--document-links);
	}
}
</style>
