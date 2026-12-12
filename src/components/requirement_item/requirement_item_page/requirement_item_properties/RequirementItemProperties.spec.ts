import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkNumberInput } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import i18n from "@/i18n.ts";
import RequirementItemProperties from "./RequirementItemProperties.vue";

function mockFetch(status: number, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve({}),
  } as Response);
}

function mountProps() {
  const store = useObjectStore();
  store.destination = "requirement_item";
  store.id = 8;
  store.story_point = 3;
  return mount(RequirementItemProperties, {
    global: { plugins: [i18n], stubs: { ObjectStatus: true, ObjectType: true } },
  });
}

describe("RequirementItemProperties", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  test("renders the heading and the story points input", () => {
    const wrapper = mountProps();

    expect(wrapper.find("h3").text()).toBe("Properties");
    expect(wrapper.findComponent(WlkNumberInput).props("label")).toBe("Story Points");
  });

  test("an invalid value shows a message and does not save", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = mountProps();
    const input = wrapper.findComponent(WlkNumberInput);

    input.vm.$emit("change", { isValid: false });
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(600);

    expect(input.props("status")).toBe("Invalid story points");
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("a valid value is saved after a short delay", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = mountProps();
    const input = wrapper.findComponent(WlkNumberInput);

    input.vm.$emit("change", { isValid: true });
    await wrapper.vm.$nextTick();
    expect(input.props("status")).toBe("Updating story points");
    expect(fetchSpy).not.toHaveBeenCalled();

    await vi.advanceTimersByTimeAsync(500);
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/requirement_item/8/");
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({ story_point: 3 });
    expect(input.props("status")).toBe("Story points updated");
  });

  test("rapid changes only save once", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = mountProps();
    const input = wrapper.findComponent(WlkNumberInput);

    input.vm.$emit("change", { isValid: true });
    await vi.advanceTimersByTimeAsync(300);
    input.vm.$emit("change", { isValid: true });
    await vi.advanceTimersByTimeAsync(500);
    await flushPromises();

    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("a 403 shows the forbidden message as an error", async () => {
    mockFetch(403);
    const wrapper = mountProps();
    const input = wrapper.findComponent(WlkNumberInput);

    input.vm.$emit("change", { isValid: true });
    await vi.advanceTimersByTimeAsync(500);
    await flushPromises();

    expect(input.props("statusClass")).toBe("error");
    expect(input.props("status")).not.toBe("");
  });

  test("another failure shows the status text as an error", async () => {
    mockFetch(500, "Server exploded");
    const wrapper = mountProps();
    const input = wrapper.findComponent(WlkNumberInput);

    input.vm.$emit("change", { isValid: true });
    await vi.advanceTimersByTimeAsync(500);
    await flushPromises();

    expect(input.props("status")).toBe("Server exploded");
    expect(input.props("statusClass")).toBe("error");
  });
});
