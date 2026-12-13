import { afterEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { WlkButton, WlkPasswordInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import ProfilePassword from "./ProfilePassword.vue";

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function fill(wrapper: ReturnType<typeof mountPassword>, current: string, next: string, confirm: string) {
  const [a, b, c] = wrapper.findAllComponents(WlkPasswordInput);
  a.vm.$emit("update:modelValue", current);
  b.vm.$emit("update:modelValue", next);
  c.vm.$emit("update:modelValue", confirm);
}

function mountPassword() {
  return mount(ProfilePassword, { global: { plugins: [i18n] } });
}

describe("ProfilePassword", () => {
  afterEach(() => vi.restoreAllMocks());

  test("the button is disabled until all three fields are filled", async () => {
    const wrapper = mountPassword();
    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeDefined();

    fill(wrapper, "old", "new", "new");
    await wrapper.vm.$nextTick();

    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeUndefined();
  });

  test("mismatched new passwords never reach the server", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = mountPassword();
    fill(wrapper, "old", "new-one", "new-two");
    await wrapper.vm.$nextTick();

    await wrapper.findComponent(WlkButton).trigger("click");

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(wrapper.find('[role="alert"]').text()).toBe("The new passwords do not match.");
  });

  test("success posts both passwords and clears the form", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = mountPassword();
    fill(wrapper, "old", "new", "new");
    await wrapper.vm.$nextTick();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/profile/password/");
    expect(JSON.parse(init.body as string)).toEqual({ current_password: "old", new_password: "new" });
    expect(wrapper.find('[role="status"]').text()).toBe("Your password has been changed.");
    expect(wrapper.findAllComponents(WlkPasswordInput)[0].props("modelValue")).toBe("");
  });

  test("a wrong current password shows the server's message", async () => {
    mockFetch(400, { current_password: ["Current password is incorrect."] });
    const wrapper = mountPassword();
    fill(wrapper, "bad", "new", "new");
    await wrapper.vm.$nextTick();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("Current password is incorrect.");
  });

  test("a throttled request shows the status text", async () => {
    mockFetch(429, {}, "Too Many Requests");
    const wrapper = mountPassword();
    fill(wrapper, "old", "new", "new");
    await wrapper.vm.$nextTick();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("Too Many Requests");
  });
});
