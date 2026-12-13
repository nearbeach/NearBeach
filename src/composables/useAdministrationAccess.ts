// composable/useAdministrationAccess
import {computed} from "vue";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useUserStore} from "@/stores/user/user.ts";
import {LEVEL_CREATE, LEVEL_DELETE, LEVEL_EDIT} from "@/utils/administration.ts";

/**
 * What the user may do with one administration area. Hiding buttons is cosmetic - the API checks every request.
 * Superusers can do everything.
 */
export function useAdministrationAccess(field: string) {
    const permissionStore = usePermissionStore();
    const userStore = useUserStore();

    const has = (level: number) => userStore.is_superuser || permissionStore.hasAdministrationLevel([field], level);

    return {
        canEdit: computed(() => has(LEVEL_EDIT)),
        canCreate: computed(() => has(LEVEL_CREATE)),
        canDelete: computed(() => has(LEVEL_DELETE)),
    };
}
