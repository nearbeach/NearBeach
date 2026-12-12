import { beforeEach, describe, expect, test } from "vitest";
import { mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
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

  test("a superuser is offered the notifications", () => {
    useUserStore().is_superuser = true;

    const wrapper = mountPage();

    expect(wrapper.find(".settings-area").text()).toContain("Notifications");
    expect(wrapper.findComponent(RouterLinkStub).props("to")).toBe("/settings/notification/");
  });

  test("anyone else is told there is nothing to administer", () => {
    const wrapper = mountPage();

    expect(wrapper.find(".settings-area").exists()).toBe(false);
    expect(wrapper.find(".no-areas").text()).toBe("There is nothing to administer yet.");
  });
});
