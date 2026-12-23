import { beforeEach, describe, expect, test } from "vitest";
import { mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { SettingsPage } from ".";

function mountPage() {
  return mount(SettingsPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
}

describe("SettingsPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("has one main title", () => {
    const wrapper = mountPage();

    expect(wrapper.findAll("h1")).toHaveLength(1);
    expect(wrapper.find("#main-title").text()).toBe("Settings");
  });

  test("a superuser is offered every area", () => {
    useUserStore().is_superuser = true;

    const wrapper = mountPage();

    expect(wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"))).toEqual([
      "/settings/user/",
      "/settings/group/",
      "/settings/permission_set/",
      "/settings/notification/",
      "/settings/object_status/",
      "/settings/gdpr/",
      "/settings/diagnostic/",
      "/scheduled_object/",
      "/scheduled_object/new/",
    ]);
  });

  test.each([
    ["administration_create_user", ["/settings/user/"]],
    ["administration_create_group", ["/settings/group/"]],
    // The scheduled object card is currently gated on the permission set fields
    ["administration_create_permission_set", ["/settings/permission_set/", "/scheduled_object/","/scheduled_object/new/"]],
  ] as const)("holding %s shows only that area", (field, links) => {
    usePermissionStore().maximumPermissions[field] = 1;

    const wrapper = mountPage();

    expect(wrapper.findAllComponents(RouterLinkStub).map((item) => item.props("to"))).toEqual(links);
  });

  test("being able to assign people shows the lists they pick from", () => {
    usePermissionStore().maximumPermissions.administration_assign_user_to_group = 1;

    const wrapper = mountPage();

    expect(wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"))).toEqual([
      "/settings/user/",
      "/settings/group/",
      "/settings/permission_set/",
      "/scheduled_object/",
      "/scheduled_object/new/",
    ]);
  });

  test("a level of none shows nothing", () => {
    usePermissionStore().maximumPermissions.administration_create_user = 0;

    expect(mountPage().find(".settings-area").exists()).toBe(false);
  });

  test("anyone else is told there is nothing to administer", () => {
    const wrapper = mountPage();

    expect(wrapper.find(".settings-area").exists()).toBe(false);
    expect(wrapper.find(".no-areas").text()).toBe("There is nothing to administer yet.");
  });
});
