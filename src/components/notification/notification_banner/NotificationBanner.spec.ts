import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import i18n from "@/i18n.ts";
import { NotificationBanner } from ".";

describe("NotificationBanner", () => {
  test("renders nothing when there are no notifications", () => {
    const wrapper = mount(NotificationBanner, { props: { notifications: [] }, global: { plugins: [i18n] } });

    expect(wrapper.find(".notification-banner").exists()).toBe(false);
  });

  test("renders every notification with its header and message", () => {
    const wrapper = mount(NotificationBanner, {
      props: {
        notifications: [
          { id: 1, header: "First", message: "One" },
          { id: 2, header: "Second", message: "Two" },
        ],
      },
      global: { plugins: [i18n] },
    });

    const items = wrapper.findAll(".notification-item");
    expect(items).toHaveLength(2);
    expect(items[0].find("h2").text()).toBe("First");
    expect(items[1].find("p").text()).toBe("Two");
  });

  test("the group is labelled for assistive technology", () => {
    const wrapper = mount(NotificationBanner, {
      props: { notifications: [{ id: 1, header: "H", message: "M" }] },
      global: { plugins: [i18n] },
    });

    expect(wrapper.find("section").attributes("aria-label")).toBe("Notifications");
  });

  test("shows the message as text, never as html", () => {
    const wrapper = mount(NotificationBanner, {
      props: { notifications: [{ id: 1, header: "H", message: "<b>bold</b>" }] },
      global: { plugins: [i18n] },
    });

    expect(wrapper.find("b").exists()).toBe(false);
    expect(wrapper.find("p").text()).toBe("<b>bold</b>");
  });
});
