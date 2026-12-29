import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { HeaderComponent } from ".";
import { createPinia, setActivePinia } from "pinia";
import { nextTick } from "vue";
import { WlkDropDownItem } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useNavStore } from "@/stores/nav/nav.ts";

// The header pushes through the app router, so mock it
const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

function mountHeader() {
  return mount(HeaderComponent, {
    global: {
      plugins: [i18n],
    },
  });
}

function menuItem(wrapper: ReturnType<typeof mountHeader>, text: string) {
  return wrapper.findAllComponents(WlkDropDownItem).find((item) => item.text() === text);
}

beforeEach(() => {
  setActivePinia(createPinia());
  pushMock.mockReset();
  Object.defineProperty(window, "innerWidth", {
    writable: true, // Make it writable for mocking
    configurable: true, // Allow redefinition
    value: 1440, // Set your desired mock width
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("HeaderComponent", () => {
  test("mounting component", () => {
    // Header component exists
    expect(HeaderComponent).toBeTruthy();
  });
});

describe("HeaderComponent - toggle Menu", () => {
  test("menu button exists", async () => {
    const wrapper = mountHeader();

    // Flush all promises
    await flushPromises();
    await nextTick();

    // There exists only one menu button
    const menu_button = wrapper.findAll(".header--show-menu");
    expect(menu_button.length).toBe(1);
  });

  test("toggle menu closes the menu", async () => {
    // Mount the wrapper
    const wrapper = mountHeader();

    // Flush all promises
    await flushPromises();
    await nextTick();

    // Default the menu will be open on desktops
    const nav = useNavStore();
    nav.isNavOpen = true;
    expect(nav.isNavOpen).toBe(true);

    // Click on the menu button
    const menu_button = wrapper.find(".header--show-menu button");
    await menu_button.trigger("click");

    // Check the menu is now closed
    await nextTick();
    expect(nav.isNavOpen).toBe(false);
  });

  test("toggle menu opens the menu", async () => {
    // Nav store
    const nav = useNavStore();

    // Mount the wrapper
    const wrapper = mountHeader();

    // Flush all promises
    await flushPromises();
    await nextTick();

    // Start with the menu closed
    nav.isNavOpen = false;
    expect(nav.isNavOpen).toBe(false);

    // Click on the menu button
    const menu_button = wrapper.find(".header--show-menu button");
    await menu_button.trigger("click");

    // Check the menu is now open
    await nextTick();
    expect(nav.isNavOpen).toBe(true);
  });
});

describe("HeaderComponent - profile drop down", () => {
  test("shows my planner, my profile and logout", async () => {
    const wrapper = mountHeader();
    await flushPromises();

    const items = wrapper.findAllComponents(WlkDropDownItem).map((item) => item.text());
    expect(items).toEqual(["My Planner", "My Profile", "Logout"]);
  });

  test("my planner goes to the planner page", async () => {
    const wrapper = mountHeader();
    await flushPromises();

    await menuItem(wrapper, "My Planner")?.trigger("click");

    expect(pushMock).toHaveBeenCalledWith("/planner/");
  });

  test("my profile goes to the profile page", async () => {
    const wrapper = mountHeader();
    await flushPromises();

    await menuItem(wrapper, "My Profile")?.trigger("click");

    expect(pushMock).toHaveBeenCalledWith("/profile/");
  });
});

describe("HeaderComponent - A11Y", () => {
  test("the menu toggle is a real button with an accessible name", () => {
    // Mount the wrapper
    const wrapper = mountHeader();

    // The toggle is a keyboard-focusable <button>, not a click handler on a <div>
    const buttons = wrapper.findAll(".header--show-menu button");
    expect(buttons.length).toBe(1);
    expect(buttons[0].attributes("aria-label")).toBeTruthy();

    // Unmount wrapper
    wrapper.unmount();
  });

  test("the profile drop down button has an accessible name", async () => {
    const wrapper = mountHeader();
    await flushPromises();

    // The name is hidden text inside the button, so it is read even without a profile picture
    const button = wrapper.find(".wlk-drop-down button");
    expect(button.exists()).toBe(true);
    expect(button.find(".hidden-visually").text()).toBe("Open your account menu");

    wrapper.unmount();
  });

  test("closed menu - tells screen reader 'Open Navigation Menu'", async () => {
    // Nav store
    const nav = useNavStore();

    // Mount the wrapper
    const wrapper = mountHeader();

    // Update the isNavOpen to false
    nav.isNavOpen = false;
    expect(nav.isNavOpen).toBe(false);

    // Flush all promises
    await flushPromises();
    await nextTick();

    // The button's accessible name tells the screen reader what it does
    const menu_button = wrapper.find(".header--show-menu button");
    expect(menu_button.attributes("aria-label")).toBe("Open Navigation Menu");

    // Unmount
    wrapper.unmount();
  });

  test("open menu - tells screen reader 'Close Navigation Menu'", async () => {
    // Nav store
    const nav = useNavStore();

    // Mount the wrapper
    const wrapper = mountHeader();

    // Update the isNavOpen to true
    nav.isNavOpen = true;
    expect(nav.isNavOpen).toBe(true);

    // Flush all promises
    await flushPromises();
    await nextTick();

    // The button's accessible name tells the screen reader what it does
    const menu_button = wrapper.find(".header--show-menu button");
    expect(menu_button.attributes("aria-label")).toBe("Close Navigation Menu");

    // Unmount
    wrapper.unmount();
  });
});
