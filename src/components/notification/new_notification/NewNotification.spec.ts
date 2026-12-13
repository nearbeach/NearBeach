import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import NotificationForm from "@/components/notification/notification_form/NotificationForm.vue";
import { NewNotification } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const payload = {
  header: "Release",
  message: "Friday",
  start_date: "2030-01-01T00:00:00.000Z",
  end_date: "2030-01-02T00:00:00.000Z",
  location: "all",
};

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function submit() {
  const wrapper = mount(NewNotification, { global: { plugins: [i18n] } });
  wrapper.findComponent(NotificationForm).vm.$emit("submit", payload);
  await flushPromises();
  return wrapper;
}

describe("NewNotification", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading", () => {
    const wrapper = mount(NewNotification, { global: { plugins: [i18n] } });

    expect(wrapper.find("h1").text()).toBe("New Notification");
    expect(wrapper.findAll("h1")).toHaveLength(1);
  });

  test("posts the payload as json", async () => {
    const fetchSpy = mockFetch(201, { id: 4 });

    await submit();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/notification/");
    const init = fetchSpy.mock.calls[0][1] as RequestInit;
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual(payload);
  });

  test("a created notification opens its page", async () => {
    mockFetch(201, { id: 4 });

    await submit();

    expect(pushMock).toHaveBeenCalledWith("/settings/notification/4/");
  });

  test("a 400 stays on the page and shows the errors", async () => {
    mockFetch(400, { end_date: ["Bad date"] });

    await submit();

    const errorStore = useErrorStore();
    expect(errorStore.showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await submit();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, {}, "Broken");

    await submit();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
