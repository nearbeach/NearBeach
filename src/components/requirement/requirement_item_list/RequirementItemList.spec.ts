import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import i18n from "@/i18n.ts";
import RequirementItemList from "./RequirementItemList.vue";

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

const page = {
  next: "/api/v1/next/",
  previous: null,
  results: [
    { id: 1, title: "First item", status: { status: "Open" } },
    { id: 2, title: "Second item", status: { status: "Done" } },
  ],
};

function mountList(loaded = true) {
  const store = useObjectStore();
  store.id = 5;
  store.is_loaded = loaded;
  return mount(RequirementItemList, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
}

describe("RequirementItemList", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  test("does not fetch until the object has loaded", () => {
    const fetchSpy = mockFetch(200, page);
    const wrapper = mountList(false);

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(wrapper.find(".empty-list").text()).toBe("No Requirement Items found");
  });

  test("fetches once the object finishes loading", async () => {
    const fetchSpy = mockFetch(200, page);
    mountList(false);

    useObjectStore().is_loaded = true;
    await flushPromises();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/requirement/5/requirement_item/?search=");
  });

  test("lists the items with links to each one", async () => {
    mockFetch(200, page);
    const wrapper = mountList();
    await flushPromises();

    const items = wrapper.findAll(".link-object");
    expect(items).toHaveLength(2);
    expect(items[0].text()).toContain("Item-1: Open");
    expect(items[0].find("h4").text()).toBe("First item");
    expect(wrapper.findAllComponents(RouterLinkStub)[1].props("to")).toBe("/requirement/5/requirement_item/1/");
  });

  test("the create link points at the new item page", () => {
    mockFetch(200, page);
    const wrapper = mountList();

    expect(wrapper.findAllComponents(RouterLinkStub)[0].props("to")).toBe("/requirement/5/requirement_item/new/");
  });

  test("a failed load shows the status text in the error modal", async () => {
    mockFetch(500, {}, "Server error");
    const errorStore = useErrorStore();
    mountList();
    await flushPromises();

    expect(errorStore.message).toBe("Server error");
    expect(errorStore.showErrorModal).toBe(true);
  });

  test("typing in the search box fetches after a short delay", async () => {
    vi.useFakeTimers();
    const fetchSpy = mockFetch(200, page);
    const wrapper = mountList(false);

    await wrapper.find("input").setValue("abc");
    await wrapper.find("input").trigger("keydown");
    expect(fetchSpy).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(300);

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/requirement/5/requirement_item/?search=abc");
  });

  test("the pagination buttons follow the next and previous links", async () => {
    const fetchSpy = mockFetch(200, page);
    const wrapper = mountList();
    await flushPromises();
    // Pagination only shows while isLoaded is false, so trigger another load
    fetchSpy.mockImplementationOnce(() => new Promise(() => undefined));
    await wrapper.find("input").trigger("keydown");
    vi.useFakeTimers();
    await wrapper.find("input").trigger("keydown");
    await vi.advanceTimersByTimeAsync(300);
    await wrapper.vm.$nextTick();

    const buttons = wrapper.find(".pagination").findAllComponents(WlkButton);
    expect(buttons[0].attributes("disabled")).toBeDefined();
    expect(buttons[1].attributes("disabled")).toBeUndefined();
    await buttons[1].trigger("click");
    expect(fetchSpy.mock.calls.at(-1)?.[0]).toBe("/api/v1/next/");
  });
});
