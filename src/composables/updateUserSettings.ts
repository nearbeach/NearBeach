// composable/updateUserSettings
import {safeFetch} from "@/composables/safeFetch.ts";

import {useObjectStore} from "@/stores/object/object.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import router from "@/router/router.ts";

export async function updateUserSettings() {
    // Define object store
    const errorStore = useErrorStore();
    const objectStore = useObjectStore();

    // Send data
    const response = await safeFetch(
        `/api/v1/user/setting/`,
        {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFTOKEN": getCsrfToken(),
            },
            body: JSON.stringify(objectStore.user_setting),
        },
    )

    switch(response.status) {
        case 200:
            // Nothing to do
            break;
        case 400: {
            const data: {website: string[]} = await response.json();

			// Set error modal
			errorStore.setError(data.website.join(" || "));
			errorStore.showErrorModal = true;
			break;
        }
        default:
            errorStore.setError(response.statusText);
            await router.push({name: "server-error"});
            break;
    }
}