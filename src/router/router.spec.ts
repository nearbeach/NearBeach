import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import router, { routes } from "@/router/router.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useObjectMetaDataStore } from "@/stores/object_meta_data/object_meta_data.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { useDocumentationStore } from "@/stores/documentation/documentation.ts";
import { useObjectStore } from "@/stores/object/object.ts";

const initialData = {
  permissions: [
    {
      group_id: 1,
      group_name: "Everyone",
      project: 2,
      administration_create_user: 1,
    },
  ],
  all_groups: [{ id: 1, name: "Everyone", parent_group: null }],
  object_status: { project: [] },
  object_types: { requirement: [] },
  tags: [{ id: 1, name: "tag" }],
  id: 11,
  username: "luke",
  first_name: "Luke",
  last_name: "Skywalker",
  email: "luke@example.com",
  profile_picture: "pic.png",
  profile_picture_path: "/media/pic.png",
  theme: "dark",
};

function mockInitialData(ok = true, status = 200, overrides: Record<string, unknown> = {}) {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    ok,
    status,
    statusText: `Response status: ${status}`,
    json: () => Promise.resolve({ ...initialData, ...overrides }),
  } as Response);
}

describe("router", () => {
  beforeEach(async () => {
    setActivePinia(createPinia());
    // Start every test from a known page that skips the fetch
    await router.push({ name: "not-found" });
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("defines the main object routes", () => {
    const paths = routes.map((route) => route.path);

    expect(paths).toEqual(
      expect.arrayContaining(["/", "/project", "/task", "/requirement", "/kanban_board", "/request_for_change"]),
    );
    expect(paths[paths.length - 1]).toBe("/:catchAll(.*)*");
  });

  test("the first navigation loads the initial data into the stores", async () => {
    const fetchSpy = mockInitialData();

    await router.push("/project");

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/user/initial_data/");
    expect(usePermissionStore().is_loaded).toBe(true);
    expect(usePermissionStore().maximumPermissions.project).toBe(2);
    expect(useObjectMetaDataStore().all_groups).toEqual(initialData.all_groups);
    expect(useObjectMetaDataStore().tags).toEqual(initialData.tags);
    expect(useUserStore().username).toBe("luke");
    expect(useUserStore().email).toBe("luke@example.com");
    expect(router.currentRoute.value.path).toBe("/project");
  });

  test("the saved theme from the initial data is stored and applied to the page", async () => {
    mockInitialData();

    await router.push("/project");

    expect(useUserStore().theme).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    document.documentElement.classList.remove("dark");
  });

  test("/profile is open to every signed-in user - it has no permission destination", async () => {
    mockInitialData();
    const route = routes.find((r) => r.path === "/profile");

    await router.push("/profile");

    expect(route?.meta).not.toHaveProperty("destination");
    expect(router.currentRoute.value.name).toBe("profile");
  });

  test("the initial data is not fetched again once loaded", async () => {
    const fetchSpy = mockInitialData();

    await router.push("/project");
    await router.push("/project/new");

    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("a failed fetch redirects to the server error page", async () => {
    mockInitialData(false, 500);

    await router.push("/project");

    expect(router.currentRoute.value.name).toBe("server-error");
    expect(useErrorStore().message).toBe("Response status: 500");
    expect(usePermissionStore().is_loaded).toBe(false);
  });

  test("error pages do not fetch initial data", async () => {
    const fetchSpy = mockInitialData();

    await router.push({ name: "forbidden" });
    await router.push({ name: "server-error" });

    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("an individual project loads the project page", async () => {
    mockInitialData();

    await router.push("/project/5");

    expect(router.currentRoute.value.name).toBe("Project");
    expect(router.currentRoute.value.params.id).toBe("5");
  });

  test("a destination the user has no permission for goes to forbidden", async () => {
    mockInitialData();

    await router.push("/task");

    expect(router.currentRoute.value.name).toBe("forbidden");
  });

  test("a destination the user can access is allowed", async () => {
    mockInitialData();

    await router.push("/project/new");

    expect(router.currentRoute.value.name).toBe("NewProject");
  });

  test("the initial data records whether the user is a superuser", async () => {
    mockInitialData(true, 200, { is_superuser: true });

    await router.push("/settings");

    expect(useUserStore().is_superuser).toBe(true);
  });

  test("a superuser can open the notification pages", async () => {
    mockInitialData(true, 200, { is_superuser: true });

    await router.push("/settings/notification/new");
    expect(router.currentRoute.value.name).toBe("NewNotification");

    await router.push("/settings/notification/3");
    expect(router.currentRoute.value.name).toBe("Notification");

    await router.push("/settings/notification");
    expect(router.currentRoute.value.name).toBe("SearchNotification");
  });

  test("a superuser can open the GDPR wizard, anyone else is forbidden", async () => {
    mockInitialData(true, 200, { is_superuser: true });
    await router.push("/settings/gdpr");
    expect(router.currentRoute.value.name).toBe("GdprWizard");

    setActivePinia(createPinia());
    await router.push({ name: "not-found" });
    mockInitialData(true, 200, { is_superuser: false });
    await router.push("/settings/gdpr");
    expect(router.currentRoute.value.name).toBe("forbidden");
  });

  test("a superuser can open the object status pages, anyone else is forbidden", async () => {
    mockInitialData(true, 200, { is_superuser: true });
    await router.push("/settings/object_status");
    expect(router.currentRoute.value.name).toBe("ObjectStatusList");
    await router.push("/settings/object_status/project");
    expect(router.currentRoute.value.name).toBe("ObjectStatus");

    setActivePinia(createPinia());
    await router.push({ name: "not-found" });
    mockInitialData(true, 200, { is_superuser: false });
    await router.push("/settings/object_status/project");
    expect(router.currentRoute.value.name).toBe("forbidden");
  });

  test("a superuser can open the diagnostic page, anyone else is forbidden", async () => {
    mockInitialData(true, 200, { is_superuser: true });
    await router.push("/settings/diagnostic");
    expect(router.currentRoute.value.name).toBe("Diagnostic");

    setActivePinia(createPinia());
    await router.push({ name: "not-found" });
    mockInitialData(true, 200, { is_superuser: false });
    await router.push("/settings/diagnostic");
    expect(router.currentRoute.value.name).toBe("forbidden");
  });

  test("a user with an administration permission can open the settings hub but not the notifications", async () => {
    mockInitialData(true, 200, { is_superuser: false });

    await router.push("/settings");
    expect(router.currentRoute.value.name).toBe("Settings");

    await router.push("/settings/notification");
    expect(router.currentRoute.value.name).toBe("forbidden");
  });

  test("a user with no administration permission is sent from settings to forbidden", async () => {
    mockInitialData(true, 200, {
      is_superuser: false,
      permissions: [{ group_id: 1, group_name: "Everyone", project: 2 }],
    });

    await router.push("/settings");

    expect(router.currentRoute.value.name).toBe("forbidden");
  });

  describe("administration levels", () => {
    function withLevels(levels: Record<string, number>) {
      mockInitialData(true, 200, {
        is_superuser: false,
        permissions: [{ group_id: 1, group_name: "Everyone", ...levels }],
      });
    }

    test.each([
      ["administration_create_user", "/settings/user", "SearchUser"],
      ["administration_create_group", "/settings/group", "SearchGroup"],
      ["administration_create_permission_set", "/settings/permission_set", "SearchPermissionSet"],
    ])("level 1 of %s opens %s", async (field, path, name) => {
      withLevels({ [field]: 1 });

      await router.push(path);

      expect(router.currentRoute.value.name).toBe(name);
    });

    test("being able to assign people opens the lists they pick from", async () => {
      withLevels({ administration_assign_user_to_group: 1 });

      await router.push("/settings/group");

      expect(router.currentRoute.value.name).toBe("SearchGroup");
    });

    test("a level of none is sent to forbidden", async () => {
      withLevels({ administration_create_user: 1 });

      await router.push("/settings/group");

      expect(router.currentRoute.value.name).toBe("forbidden");
    });

    test("an individual page needs only level 1", async () => {
      withLevels({ administration_create_group: 1 });

      await router.push("/settings/group/4");

      expect(router.currentRoute.value.name).toBe("Group");
    });

    test.each([
      ["administration_create_user", "/settings/user/new"],
      ["administration_create_group", "/settings/group/new"],
      ["administration_create_permission_set", "/settings/permission_set/new"],
    ])("creating with %s needs level 3 - level 2 is forbidden", async (field, path) => {
      withLevels({ [field]: 2 });

      await router.push(path);

      expect(router.currentRoute.value.name).toBe("forbidden");
    });

    test.each([
      ["administration_create_user", "/settings/user/new", "NewUser"],
      ["administration_create_group", "/settings/group/new", "NewGroup"],
      ["administration_create_permission_set", "/settings/permission_set/new", "NewPermissionSet"],
    ])("level 3 of %s opens %s", async (field, path, name) => {
      withLevels({ [field]: 3 });

      await router.push(path);

      expect(router.currentRoute.value.name).toBe(name);
    });

    test("a superuser opens every administration page without any level", async () => {
      mockInitialData(true, 200, { is_superuser: true, permissions: [{ group_id: 1, group_name: "Everyone" }] });

      await router.push("/settings/user/new");
      expect(router.currentRoute.value.name).toBe("NewUser");

      await router.push("/settings/permission_set/7");
      expect(router.currentRoute.value.name).toBe("PermissionSet");
    });
  });

  test("unknown paths fall back to the not found page", async () => {
    mockInitialData();

    await router.push("/does/not/exist");

    expect(router.currentRoute.value.matched.length).toBeGreaterThan(0);
    expect(router.currentRoute.value.name).toBeUndefined();
  });

  test("changing route resets the documentation and object stores", async () => {
    mockInitialData();
    await router.push("/project");

    useDocumentationStore().currentFolderId = 9;
    useObjectStore().title = "Stale";

    await router.push("/project/new");

    expect(useDocumentationStore().currentFolderId).toBe(0);
    expect(useObjectStore().title).toBe("");
  });
});
