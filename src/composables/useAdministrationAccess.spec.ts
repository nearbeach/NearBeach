import { beforeEach, describe, expect, test } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import { useAdministrationAccess } from "@/composables/useAdministrationAccess.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";

const FIELD = "administration_create_group";

describe("useAdministrationAccess", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("a user with no level can do nothing", () => {
    const { canEdit, canCreate, canDelete } = useAdministrationAccess(FIELD);

    expect([canEdit.value, canCreate.value, canDelete.value]).toEqual([false, false, false]);
  });

  test.each([
    [1, [false, false, false]],
    [2, [true, false, false]],
    [3, [true, true, false]],
    [4, [true, true, true]],
  ])("level %i allows %j (edit, create, delete)", (level, expected) => {
    usePermissionStore().maximumPermissions.administration_create_group = level;
    const { canEdit, canCreate, canDelete } = useAdministrationAccess(FIELD);

    expect([canEdit.value, canCreate.value, canDelete.value]).toEqual(expected);
  });

  test("a superuser can do everything without any level", () => {
    useUserStore().is_superuser = true;
    const { canEdit, canCreate, canDelete } = useAdministrationAccess(FIELD);

    expect([canEdit.value, canCreate.value, canDelete.value]).toEqual([true, true, true]);
  });

  test("it follows the levels as they change", () => {
    const permissionStore = usePermissionStore();
    const { canEdit } = useAdministrationAccess(FIELD);
    expect(canEdit.value).toBe(false);

    permissionStore.maximumPermissions.administration_create_group = 2;

    expect(canEdit.value).toBe(true);
  });

  test("another field's level does not count", () => {
    usePermissionStore().maximumPermissions.administration_create_user = 4;

    expect(useAdministrationAccess(FIELD).canEdit.value).toBe(false);
  });
});
