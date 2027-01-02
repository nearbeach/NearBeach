import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { useObjectStore } from "@/stores/object/object.ts";
import { AssociatedObjects } from "./index.ts";

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function mountComponent() {
  const wrapper = mount(AssociatedObjects, { global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

const results = [
  { id: 4, title: "Build the thing", object_type: "project", status: { id: 1, status: "New" } },
  { id: 7, title: "Fix the thing", object_type: "task", status: null },
];

describe("AssociatedObjects", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    const objectStore = useObjectStore();
    objectStore.id = 3;
    objectStore.parent_id = 1;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("fetches the organisation's associated objects", async () => {
    const fetchSpy = mockFetch(200, { results: [] });
    await mountComponent();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/organisation/3/associated_objects/");
    expect(fetchSpy.mock.calls[0][1]?.method).toBe("GET");
  });

  test("fetches a customer's associated objects through its organisation", async () => {
    useObjectStore().destination = "customer";
    const fetchSpy = mockFetch(200, { results: [] });
    await mountComponent();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/organisation/1/customer/3/associated_objects/");
  });

  test("lists each object with its title and status", async () => {
    mockFetch(200, { results });
    const wrapper = await mountComponent();

    const rows = wrapper.findAll(".single-object");
    expect(rows).toHaveLength(2);
    expect(rows[0].find("h4").text()).toBe("Build the thing");
    expect(rows[0].find("p").text()).toContain("New");
    expect(rows[1].find("h4").text()).toBe("Fix the thing");
    expect(wrapper.find(".no-results").exists()).toBe(false);
  });

  test("shows a message when there are no objects", async () => {
    mockFetch(200, { results: [] });
    const wrapper = await mountComponent();

    expect(wrapper.find(".single-object").exists()).toBe(false);
    expect(wrapper.find(".no-results").text()).toBe("No Associated Objects");
  });

  test("a failure records the error and opens the error modal", async () => {
    mockFetch(500, {}, "Internal Server Error");
    const wrapper = await mountComponent();

    expect(useErrorStore().message).toBe("Internal Server Error");
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(wrapper.find(".no-results").exists()).toBe(true);
  });
});
