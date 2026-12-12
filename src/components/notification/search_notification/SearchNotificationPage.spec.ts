import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { SearchNotificationPage } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const results = [
  { id: 1, header: "Alpha", message: "First", start_date: "", end_date: "", location: "all" },
  { id: 2, header: "Beta", message: "Second", start_date: "", end_date: "", location: "login" },
];

function mockFetch(status: number, body: unknown = { results }, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function mountPage() {
  const wrapper = mount(SearchNotificationPage, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
  await flushPromises();
  return wrapper;
}

describe("SearchNotificationPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  test("loads and lists every notification on mount", async () => {
    const fetchSpy = mockFetch(200);

    const wrapper = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/notification/?search=");
    const items = wrapper.findAll(".notification-result");
    expect(items).toHaveLength(2);
    expect(items[0].text()).toContain("Alpha");
    expect(items[1].text()).toContain("Second");
  });

  test("links each result to its page and offers a new one", async () => {
    mockFetch(200);

    const wrapper = await mountPage();

    const links = wrapper.findAllComponents(RouterLinkStub).map((link) => link.props("to"));
    expect(links).toContain("/settings/notification/1/");
    expect(links).toContain("/settings/notification/new/");
  });

  test("says so when there are no notifications", async () => {
    mockFetch(200, { results: [] });

    const wrapper = await mountPage();

    expect(wrapper.find(".no-results").text()).toBe("Sorry, there are no notifications.");
  });

  test("searches 500ms after the user stops typing 3 or more characters", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountPage();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "alp");
    await wrapper.vm.$nextTick();
    expect(fetchSpy).toHaveBeenCalledTimes(1);

    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy).toHaveBeenCalledTimes(2);
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/notification/?search=alp");
  });

  test("typing 1 or 2 characters does not search", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountPage();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "al");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(1000);

    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("clearing the search shows everything again", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountPage();
    const input = wrapper.findComponent(WlkTextInput);
    input.vm.$emit("update:modelValue", "alp");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(500);

    input.vm.$emit("update:modelValue", "");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy.mock.calls[2][0]).toBe("/api/v1/notification/?search=");
  });

  test("keeps typing to a single search", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountPage();
    const input = wrapper.findComponent(WlkTextInput);

    input.vm.$emit("update:modelValue", "alp");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(300);
    input.vm.$emit("update:modelValue", "alph");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy).toHaveBeenCalledTimes(2);
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/notification/?search=alph");
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await mountPage();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, {}, "Broken");

    await mountPage();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
