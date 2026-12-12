import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { NewPermissionSet } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountForm() {
  return mount(NewPermissionSet, { global: { plugins: [i18n] } });
}

async function fillAndSubmit(wrapper: ReturnType<typeof mountForm>) {
  const input = wrapper.findComponent(WlkTextInput);
  input.vm.$emit("update:modelValue", "Auditors");
  input.vm.$emit("change", { isValid: true });
  await wrapper.vm.$nextTick();
  await wrapper.findComponent(WlkButton).trigger("click");
  await flushPromises();
}

describe("NewPermissionSet", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading and the name input", () => {
    const wrapper = mountForm();

    expect(wrapper.find("h1").text()).toBe("New Permission Set");
    expect(wrapper.findAllComponents(WlkTextInput)).toHaveLength(1);
  });

  test("the create button is disabled until the name is valid", async () => {
    const wrapper = mountForm();
    const button = wrapper.findComponent(WlkButton);
    expect(button.attributes("disabled")).toBeDefined();

    wrapper.findComponent(WlkTextInput).vm.$emit("change", { isValid: true });
    await wrapper.vm.$nextTick();

    expect(button.attributes("disabled")).toBeUndefined();
  });

  test("posts the name and opens the new permission set", async () => {
    const fetchSpy = mockFetch(201, { id: 9 });
    const wrapper = mountForm();

    await fillAndSubmit(wrapper);

    const init = fetchSpy.mock.calls[0][1] as RequestInit;
    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/permission_set/");
    expect([init.method, JSON.parse(init.body as string)]).toEqual(["POST", { name: "Auditors" }]);
    expect(pushMock).toHaveBeenCalledWith("/settings/permission_set/9/");
  });

  test("a 400 stays on the page and shows the reason", async () => {
    mockFetch(400, { name: ["A permission set with this name already exists."] });

    await fillAndSubmit(mountForm());

    expect(useErrorStore().message).toBe("A permission set with this name already exists.");
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await fillAndSubmit(mountForm());

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, {}, "Broken");

    await fillAndSubmit(mountForm());

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
