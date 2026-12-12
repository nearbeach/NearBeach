import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkSelect, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { NewGroup } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const groups = [
  { id: 1, name: "Administration", parent_group: null, parent_group_name: null },
  { id: 2, name: "QA Team", parent_group: null, parent_group_name: null },
];

type Reply = { status: number; body?: unknown; statusText?: string };

// One reply per call: the group list loads first, then the create
function mockFetch(...replies: Reply[]) {
  const spy = vi.spyOn(globalThis, "fetch");
  for (const reply of replies) {
    spy.mockResolvedValueOnce({
      status: reply.status,
      statusText: reply.statusText ?? "",
      json: () => Promise.resolve(reply.body ?? {}),
    } as Response);
  }
  return spy;
}

const list = { status: 200, body: { count: 2, next: null, previous: null, results: groups } };

async function mountForm() {
  const wrapper = mount(NewGroup, { global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

async function submit(wrapper: Awaited<ReturnType<typeof mountForm>>, parent?: number) {
  const input = wrapper.findComponent(WlkTextInput);
  input.vm.$emit("update:modelValue", "New group");
  input.vm.$emit("change", { isValid: true });
  if (parent !== undefined) {
    wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", parent);
  }
  await wrapper.vm.$nextTick();
  await wrapper.findComponent(WlkButton).trigger("click");
  await flushPromises();
}

describe("NewGroup", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading and offers every group, and no parent, as the parent", async () => {
    mockFetch(list);

    const wrapper = await mountForm();

    expect(wrapper.find("h1").text()).toBe("New Group");
    const labels = wrapper.findAll("option").map((option) => option.text());
    expect(labels).toEqual(["No parent group", "Administration", "QA Team"]);
  });

  test("the create button is disabled until the name is valid", async () => {
    mockFetch(list);
    const wrapper = await mountForm();
    const button = wrapper.findComponent(WlkButton);
    expect(button.attributes("disabled")).toBeDefined();

    wrapper.findComponent(WlkTextInput).vm.$emit("change", { isValid: true });
    await wrapper.vm.$nextTick();

    expect(button.attributes("disabled")).toBeUndefined();
  });

  test("creates a group with no parent as null and opens it", async () => {
    const fetchSpy = mockFetch(list, { status: 201, body: { id: 7 } });
    const wrapper = await mountForm();

    await submit(wrapper);

    const init = fetchSpy.mock.calls[1][1] as RequestInit;
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/administration/group/");
    expect([init.method, JSON.parse(init.body as string)]).toEqual(["POST", { name: "New group", parent_group: null }]);
    expect(pushMock).toHaveBeenCalledWith("/settings/group/7/");
  });

  test("creates a group under the chosen parent", async () => {
    const fetchSpy = mockFetch(list, { status: 201, body: { id: 7 } });
    const wrapper = await mountForm();

    await submit(wrapper, 2);

    expect(JSON.parse((fetchSpy.mock.calls[1][1] as RequestInit).body as string).parent_group).toBe(2);
  });

  test("a 400 stays on the page and shows the reason", async () => {
    mockFetch(list, { status: 400, body: { name: ["A group with this name already exists."] } });
    const wrapper = await mountForm();

    await submit(wrapper);

    expect(useErrorStore().message).toBe("A group with this name already exists.");
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 while creating goes to the forbidden page", async () => {
    mockFetch(list, { status: 403 });
    const wrapper = await mountForm();

    await submit(wrapper);

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other create error goes to the server error page", async () => {
    mockFetch(list, { status: 500, statusText: "Broken" });
    const wrapper = await mountForm();

    await submit(wrapper);

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });

  test("a 403 while loading the groups goes to the forbidden page", async () => {
    mockFetch({ status: 403 });

    await mountForm();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("a failure while loading the groups goes to the server error page", async () => {
    mockFetch({ status: 500, statusText: "Broken" });

    await mountForm();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });
});
