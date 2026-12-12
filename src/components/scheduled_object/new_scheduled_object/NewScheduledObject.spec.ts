import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useErrorStore } from "@/stores/error/error.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import i18n from "@/i18n.ts";
import NewScheduledObject from "./NewScheduledObject.vue";
import ScheduledObjectForm from "@/components/scheduled_object/scheduled_object_form/ScheduledObjectForm.vue";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const payload = { title: "Weekly report", group_list: [2] };

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountPage(level = 3) {
  usePermissionStore().maximumPermissions.scheduled_object = level;
  return mount(NewScheduledObject, { global: { plugins: [i18n] } });
}

async function submit(wrapper: ReturnType<typeof mountPage>) {
  wrapper.findComponent(ScheduledObjectForm).vm.$emit("submit", payload);
  await flushPromises();
}

describe("NewScheduledObject", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading and the form", () => {
    const wrapper = mountPage();
    expect(wrapper.find("h1").text()).toBe("New Scheduled Object");
    expect(wrapper.findComponent(ScheduledObjectForm).exists()).toBe(true);
  });

  test("a user below add permission is sent to the forbidden page", async () => {
    mountPage(2);
    await flushPromises();
    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("a 201 posts the payload and opens the new scheduled object", async () => {
    const fetchMock = mockFetch(201, { id: 12 });
    const wrapper = mountPage();

    await submit(wrapper);

    expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/scheduled_object/");
    expect(fetchMock.mock.calls[0][1]?.method).toBe("POST");
    expect(JSON.parse(fetchMock.mock.calls[0][1]?.body as string)).toEqual(payload);
    expect(pushMock).toHaveBeenCalledWith("/scheduled_object/12");
  });

  test("a 400 shows the error and stays on the page", async () => {
    mockFetch(400, { frequency_attribute: ["bad"] });
    const wrapper = mountPage();

    await submit(wrapper);

    expect(useErrorStore().showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 redirects to the forbidden page", async () => {
    mockFetch(403);
    const wrapper = mountPage();

    await submit(wrapper);

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, {}, "Boom");
    const wrapper = mountPage();

    await submit(wrapper);

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });
});
