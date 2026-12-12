import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { SearchGroupPage } from ".";

vi.mock("@/router/router.ts", () => ({ default: { push: vi.fn() } }));

const results = [
  { id: 2, name: "QA Team", parent_group: null, parent_group_name: null },
  { id: 6, name: "Sub Team", parent_group: 2, parent_group_name: "QA Team" },
];

async function mountPage() {
  const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status: 200,
    json: () => Promise.resolve({ count: 2, next: null, previous: null, results }),
  } as Response);
  const wrapper = mount(SearchGroupPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
  await flushPromises();
  return { wrapper, fetchSpy };
}

describe("SearchGroupPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("lists groups from the administration endpoint and says where a group sits", async () => {
    const { wrapper, fetchSpy } = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/group/?search=");
    expect(wrapper.find("h1").text()).toBe("Search Groups");
    const rows = wrapper.findAll(".admin-result");
    expect(rows[0].find("p").exists()).toBe(false);
    expect(rows[1].find("p").text()).toBe("Inside QA Team");
  });

  test("links each group to its page", async () => {
    const { wrapper } = await mountPage();

    expect(wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"))).toContain("/settings/group/6/");
  });

  test("the add button needs create rights", async () => {
    usePermissionStore().maximumPermissions.administration_create_group = 2;
    expect((await mountPage()).wrapper.find(".add-item").exists()).toBe(false);

    setActivePinia(createPinia());
    usePermissionStore().maximumPermissions.administration_create_group = 3;
    expect((await mountPage()).wrapper.find(".add-item").exists()).toBe(true);

    setActivePinia(createPinia());
    useUserStore().is_superuser = true;
    expect((await mountPage()).wrapper.find(".add-item").exists()).toBe(true);
  });
});
