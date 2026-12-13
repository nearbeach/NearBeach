// composables/loadRfcUserOptions
import {safeFetch} from "@/composables/safeFetch.ts";
import type {GroupAndUserInterface} from "@/utils/interfaces/GroupAndUsersInterface.ts";

export interface UserOption {
    value: number,
    label: string,
}

/**
 * The people who can lead or work on a request for change - the members of its groups.
 * Returns an empty list when the request fails.
 */
export async function loadRfcUserOptions(rfcId: number | string): Promise<UserOption[]> {
    const response = await safeFetch(`/api/v1/request_for_change/${rfcId}/groups/`);
    if (response.status !== 200) {
        return [];
    }

    const data: GroupAndUserInterface = await response.json();
    return data.potential_user_list.map((user) => ({
        value: user.id,
        label: `${user.first_name} ${user.last_name}`.trim() || user.username,
    }));
}
