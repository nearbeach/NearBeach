import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { SearchUserPage } from ".";

vi.mock("@/router/router.ts", () => ({ default: { push: vi.fn() } }));

const results = [
  { id: 3, username: "tm", first_name: "Team", last_name: "Member", email: "tm@example.com", is_active: true, is_superuser: false },
  { id: 4, username: "gone", first_name: "", last_name: "", email: "", is_active: false, is_superuser: true },
];

async function mountPage() {
  const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status: 200,
    json: () => Promise.resolve({ count: 2, next: null, previous: null, results }),
  } as Response);
  const wrapper = mount(SearchUserPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
  await flushPromises();
  return { wrapper, fetchSpy };
}

describe("SearchUserPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("lists users from the administration endpoint", async () => {
    const { wrapper, fetchSpy } = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/user/?search=");
    expect(wrapper.find("h1").text()).toBe("Search Users");
    expect(wrapper.findAll(".admin-result strong").map((row) => row.text())).toEqual(["Team Member", "gone"]);
  });

  test("the subtitle shows username and email, and flags inactive and superuser users", async () => {
    const { wrapper } = await mountPage();

    const subtitles = wrapper.findAll(".admin-result p").map((row) => row.text());
    expect(subtitles[0]).toBe("tm · tm@example.com");
    expect(subtitles[1]).toBe("gone · inactive · superuser");
  });

  test("links each user to their page", async () => {
    const { wrapper } = await mountPage();

    expect(wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"))).toContain("/settings/user/3/");
  });

  test("the add button needs create rights", async () => {
    usePermissionStore().maximumPermissions.administration_create_user = 2;
    expect((await mountPage()).wrapper.find(".add-item").exists()).toBe(false);

    setActivePinia(createPinia());
    usePermissionStore().maximumPermissions.administration_create_user = 3;
    expect((await mountPage()).wrapper.find(".add-item").exists()).toBe(true);

    setActivePinia(createPinia());
    useUserStore().is_superuser = true;
    expect((await mountPage()).wrapper.find(".add-item").exists()).toBe(true);
  });
});
