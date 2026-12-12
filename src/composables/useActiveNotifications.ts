// composable/useActiveNotifications
import {ref} from "vue";
import {safeFetch} from "@/composables/safeFetch.ts";
import type {ActiveNotificationInterface} from "@/utils/interfaces/NotificationInterface.ts";

/**
 * Notifications to show on a screen. They are a nicety - if they can not be loaded the screen just shows none.
 * The login screen has nobody logged in, so it uses the public endpoint.
 */
export function useActiveNotifications(location: "dashboard" | "login") {
    const notifications = ref<ActiveNotificationInterface[]>([]);

    async function loadNotifications(): Promise<void> {
        const url = location === "login"
            ? "/api/v1/notification/login/"
            : `/api/v1/notification/active/?location=${location}`;

        const response = await safeFetch(url);
        if (response.status !== 200) {
            return;
        }

        try {
            const data: unknown = await response.json();
            notifications.value = Array.isArray(data) ? data : [];
        } catch {
            notifications.value = [];
        }
    }

    return {notifications, loadNotifications};
}
