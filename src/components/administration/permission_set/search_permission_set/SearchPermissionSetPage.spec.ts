import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { SearchPermissionSetPage } from ".";

vi.mock("@/router/router.ts", () => ({ default: { push: vi.fn() } }));

async function mountPage() {
  const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status: 200,
    json: () => Promise.resolve({ count: 1, next: null, previous: null, results: [{ id: 5, name: "Read Only" }] }),
  } as Response);
  const wrapper = mount(SearchPermissionSetPage, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
  await flushPromises();
  return { wrapper, fetchSpy };
}

describe("SearchPermissionSetPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("lists permission sets from the administration endpoint", async () => {
    const { wrapper, fetchSpy } = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/permission_set/?search=");
    expect(wrapper.find("h1").text()).toBe("Search Permission Sets");
    expect(wrapper.find(".admin-result").text()).toBe("Read Only");
    expect(wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"))).toContain("/settings/permission_set/5/");
  });

  test("someone who can not create gets no add button", async () => {
    usePermissionStore().maximumPermissions.administration_create_permission_set = 2;

    const { wrapper } = await mountPage();

    expect(wrapper.find(".add-item").exists()).toBe(false);
  });

  test("someone who can create gets the add button", async () => {
    usePermissionStore().maximumPermissions.administration_create_permission_set = 3;

    const { wrapper } = await mountPage();

    expect(wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"))).toContain("/settings/permission_set/new/");
  });

  test("a superuser gets the add button", async () => {
    useUserStore().is_superuser = true;

    const { wrapper } = await mountPage();

    expect(wrapper.find(".add-item").exists()).toBe(true);
  });
});
