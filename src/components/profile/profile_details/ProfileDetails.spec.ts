import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkTextInput } from "whelk-ui";
import { useUserStore } from "@/stores/user/user.ts";
import i18n from "@/i18n.ts";
import ProfileDetails from "./ProfileDetails.vue";

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountDetails() {
  return mount(ProfileDetails, { global: { plugins: [i18n] } });
}

describe("ProfileDetails", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    useUserStore().$patch({ first_name: "Ada", last_name: "Lovelace", email: "ada@example.com", theme: "light" });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    document.documentElement.classList.remove("dark");
  });

  test("shows the current names and a read-only email", () => {
    const wrapper = mountDetails();

    const inputs = wrapper.findAllComponents(WlkTextInput);
    expect(inputs).toHaveLength(2);
    expect(inputs[0].props("modelValue")).toBe("Ada");
    expect(inputs[1].props("modelValue")).toBe("Lovelace");

    const email = wrapper.find("#profile-email");
    expect((email.element as HTMLInputElement).value).toBe("ada@example.com");
    expect(email.attributes("readonly")).toBeDefined();
  });

  test("the save button is disabled while a name is invalid", async () => {
    const wrapper = mountDetails();

    wrapper.findAllComponents(WlkTextInput)[0].vm.$emit("change", { isValid: false });
    await wrapper.vm.$nextTick();

    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeDefined();
  });

  test("saving sends the names and theme, then updates the store and the page theme", async () => {
    const fetchSpy = mockFetch(200, { first_name: "Grace", last_name: "Hopper", theme: "dark" });
    const wrapper = mountDetails();
    const [first, last] = wrapper.findAllComponents(WlkTextInput);
    first.vm.$emit("update:modelValue", "Grace");
    last.vm.$emit("update:modelValue", "Hopper");
    await wrapper.find('input[value="dark"]').setValue(true);

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/profile/");
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({ first_name: "Grace", last_name: "Hopper", theme: "dark" });
    expect(useUserStore().first_name).toBe("Grace");
    expect(useUserStore().theme).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(wrapper.find('[role="status"]').text()).toBe("Your details have been saved.");
  });

  test("a rejected save shows the error and leaves the store alone", async () => {
    mockFetch(400, { first_name: ["This field may not be blank."] });
    const wrapper = mountDetails();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("This field may not be blank.");
    expect(useUserStore().first_name).toBe("Ada");
  });

  test("a server failure shows the status text", async () => {
    mockFetch(500, {}, "Server Error");
    const wrapper = mountDetails();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("Server Error");
  });
});
