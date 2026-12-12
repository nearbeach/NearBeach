// composables/loadObjectData
import {useObjectStore} from "@/stores/object/object.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import router from "@/router/router.ts";
import {useRoute} from "vue-router";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import type {ObjectInterface} from "@/utils/interfaces/stores/ObjectInterface.ts";

// EXPORT FUNCTION
export async function loadObjectData() : Promise<void> {
    // Define route
    const route = useRoute();

    // Define object store
    const errorStore = useErrorStore();
    const objectStore = useObjectStore();
    const permissionStore = usePermissionStore();

    // Define data
    const parentDestination: Record<string, string> = {
        "change_task": "request_for_change",
        "kanban_card": "kanban_board",
        "requirement_item": "requirement",
    }

    // Clear the source
    objectStore.$reset();

    // Get the object id
    const id: string | string[] | undefined = route.params.id;
    const parent_id: string | string[] | number = route.params.parentId ?? 0;
    const destination: unknown = route.meta.destination;
    if (typeof (id) !== 'string' || isNaN(parseInt(id))) {
        errorStore.setError("Invalid id");
        await router.push({name: "bad-request"});
        return;
    }
    if (parseInt(id) !== parseFloat(id)) {
        errorStore.setError("Invalid id - not set as an integer");
        await router.push({name: "bad-request"});
        // id is not an int
        return;
    }
    if (typeof (destination) !== 'string') {
        errorStore.setError("Invalid destination");
        await router.push({name: "bad-request"});
        return;
    }

    // Check to see if we are a child object
    const parent_destination: string = parentDestination[destination] ?? "";
    const url = parent_destination === ""
        ? `/api/v1/${destination}/${id}/`
        : `/api/v1/${parent_destination}/${parent_id}/${destination}/${id}/`;

    try {
        // Get data
        const response = await safeFetch(
            url,
            {
                method: "GET",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFTOKEN": getCsrfToken(),
                },
            },
        );

        switch (response.status) {
            case 200: {
                const data: ObjectInterface = await response.json();
                data.destination = destination;
                data.is_loaded = true;
                data.parent_destination = parent_destination;
                data.parent_id = isNaN(parseInt(parent_id.toString())) ? 0 : parseInt(parent_id.toString());

                // Patch
                objectStore.$patch(data);

                // Calculate permissions
                const group_list = data.group_list ?? data.parent_group_list ?? [];
                const current_group_ids = new Set(group_list.map(x => x.id));
                permissionStore.SetCurrentObjectPermissions(
                    parent_destination === "" ? destination : parent_destination,
                    current_group_ids
                );

                break;
            }
            case 403: {
                await router.push({name: "forbidden"});
                break;
            }
            case 404: {
                // Object does not exist
                await router.push({name: "not-found"});
                break;
            }
            default: {
                errorStore.setError(response.statusText);
                await router.push({name: "server-error"});
                break;
            }
        }
    } catch (error) {
        errorStore.setError(error);
        await router.push({name: "server-error"});
    }
}