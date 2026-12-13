import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { AdminSearchList } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

type Item = { id: number; name: string; note: string };
const items: Item[] = [
  { id: 1, name: "Alpha", note: "first" },
  { id: 2, name: "Beta", note: "second" },
];

function reply(status: number, body: unknown = {}, statusText = "") {
  return { status, statusText, json: () => Promise.resolve(body) } as Response;
}

function mockFetch(status: number, results: Item[] = items, next: string | null = null, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue(reply(status, { count: results.length, next, previous: null, results }, statusText));
}

async function mountList(props: Record<string, unknown> = {}) {
  const wrapper = mount(AdminSearchList<Item>, {
    props: {
      endpoint: "/api/v1/things/",
      title: "Things",
      backTo: "/settings",
      backLabel: "Back",
      newTo: "/things/new/",
      newLabel: "Add thing",
      emptyLabel: "No things",
      itemTo: (item: Item) => `/things/${item.id}/`,
      itemTitle: (item: Item) => item.name,
      ...props,
    },
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
  await flushPromises();
  return wrapper;
}

describe("AdminSearchList", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  test("loads and lists everything on mount", async () => {
    const fetchSpy = mockFetch(200);

    const wrapper = await mountList();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/things/?search=");
    expect(wrapper.find("h1").text()).toBe("Things");
    expect(wrapper.findAll(".admin-result").map((row) => row.text())).toEqual(["Alpha", "Beta"]);
  });

  test("each result links to its page", async () => {
    mockFetch(200);

    const wrapper = await mountList();

    const links = wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"));
    expect(links).toEqual(expect.arrayContaining(["/things/1/", "/things/2/", "/settings", "/things/new/"]));
  });

  test("shows a subtitle when one is given", async () => {
    mockFetch(200);

    const wrapper = await mountList({ itemSubtitle: (item: Item) => item.note });

    expect(wrapper.findAll(".admin-result p").map((row) => row.text())).toEqual(["first", "second"]);
  });

  test("there is no add button when nothing is given to go to", async () => {
    mockFetch(200);

    const wrapper = await mountList({ newTo: undefined });

    expect(wrapper.find(".add-item").exists()).toBe(false);
  });

  test("says so when there are no results", async () => {
    mockFetch(200, []);

    const wrapper = await mountList();

    expect(wrapper.find(".no-results").text()).toBe("No things");
  });

  test("searches 500ms after the user stops typing 3 or more characters", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountList();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "alp");
    await wrapper.vm.$nextTick();
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy).toHaveBeenCalledTimes(2);
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/things/?search=alp");
  });

  test("1 or 2 characters do not search, and emptying the box lists everything again", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountList();
    const input = wrapper.findComponent(WlkTextInput);

    input.vm.$emit("update:modelValue", "al");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(1000);
    expect(fetchSpy).toHaveBeenCalledTimes(1);

    input.vm.$emit("update:modelValue", "alp");
    await wrapper.vm.$nextTick();
    input.vm.$emit("update:modelValue", "");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy).toHaveBeenCalledTimes(2);
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/things/?search=");
  });

  test("the search is url encoded", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountList();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "a&b c");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/things/?search=a%26b%20c");
  });

  test("show more adds the next page", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    fetchSpy.mockResolvedValueOnce(reply(200, { count: 3, next: "http://localhost/api/v1/things/?page=2&search=", previous: null, results: items }));
    fetchSpy.mockResolvedValueOnce(reply(200, { count: 3, next: null, previous: null, results: [{ id: 3, name: "Gamma", note: "" }] }));
    const wrapper = await mountList();

    await wrapper.find(".show-more").trigger("click");
    await flushPromises();

    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/things/?page=2&search=");
    expect(wrapper.findAll(".admin-result")).toHaveLength(3);
    expect(wrapper.find(".show-more").exists()).toBe(false);
  });

  test("there is no show more button on the last page", async () => {
    mockFetch(200);

    const wrapper = await mountList({ newTo: undefined });

    expect(wrapper.find(".show-more").exists()).toBe(false);
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await mountList();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, [], null, "Broken");

    await mountList();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
