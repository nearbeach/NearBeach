import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkModal } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import NotificationForm from "@/components/notification/notification_form/NotificationForm.vue";
import { NotificationPage } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", () => ({ useRoute: () => ({ params: { id: "3" } }) }));

const notification = {
  id: 3,
  header: "Release",
  message: "Friday",
  start_date: "2030-01-01T00:00:00Z",
  end_date: "2030-01-02T00:00:00Z",
  location: "all",
};

type Reply = { status: number; body?: unknown; statusText?: string };

// One reply per call, in order - the page always loads first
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

async function mountPage() {
  const wrapper = mount(NotificationPage, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
  await flushPromises();
  return wrapper;
}

describe("NotificationPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the notification into the form", async () => {
    const fetchSpy = mockFetch({ status: 200, body: notification });

    const wrapper = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/notification/3/");
    expect(wrapper.findComponent(NotificationForm).props("initial")).toEqual(notification);
    expect(wrapper.find("h1").text()).toBe("Notification Information");
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %s while loading goes to %j", async (status, destination) => {
    mockFetch({ status, statusText: "Broken" });

    await mountPage();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("updating patches the notification and says it saved", async () => {
    const fetchSpy = mockFetch({ status: 200, body: notification }, { status: 200, body: { ...notification, header: "New" } });
    const wrapper = await mountPage();

    wrapper.findComponent(NotificationForm).vm.$emit("submit", { ...notification, header: "New" });
    await flushPromises();

    const init = fetchSpy.mock.calls[1][1] as RequestInit;
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string).header).toBe("New");
    expect(wrapper.find(".save-status").text()).toBe("Your notification has been saved.");
  });

  test("a 400 while updating shows the errors and stays", async () => {
    mockFetch({ status: 200, body: notification }, { status: 400, body: { header: ["Too long"] } });
    const wrapper = await mountPage();

    wrapper.findComponent(NotificationForm).vm.$emit("submit", notification);
    await flushPromises();

    expect(useErrorStore().showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
    expect(wrapper.find(".save-status").exists()).toBe(false);
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %s while updating goes to %j", async (status, destination) => {
    mockFetch({ status: 200, body: notification }, { status });
    const wrapper = await mountPage();

    wrapper.findComponent(NotificationForm).vm.$emit("submit", notification);
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("delete asks for confirmation first", async () => {
    const fetchSpy = mockFetch({ status: 200, body: notification });
    const wrapper = await mountPage();
    expect(wrapper.findComponent(WlkModal).exists()).toBe(false);

    await wrapper.find(".delete-button").trigger("click");

    expect(wrapper.findComponent(WlkModal).exists()).toBe(true);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("cancelling the delete closes the dialog without deleting", async () => {
    const fetchSpy = mockFetch({ status: 200, body: notification });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".cancel-delete").trigger("click");

    expect(wrapper.findComponent(WlkModal).exists()).toBe(false);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("confirming the delete removes it and goes back to the search", async () => {
    const fetchSpy = mockFetch({ status: 200, body: notification }, { status: 204 });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect((fetchSpy.mock.calls[1][1] as RequestInit).method).toBe("DELETE");
    expect(pushMock).toHaveBeenCalledWith("/settings/notification/");
  });

  test("a delete that finds it already gone still goes back to the search", async () => {
    mockFetch({ status: 200, body: notification }, { status: 404 });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith("/settings/notification/");
  });

  test("a 403 while deleting goes to forbidden", async () => {
    mockFetch({ status: 200, body: notification }, { status: 403 });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other delete error goes to the server error page", async () => {
    mockFetch({ status: 200, body: notification }, { status: 500, statusText: "Broken" });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
