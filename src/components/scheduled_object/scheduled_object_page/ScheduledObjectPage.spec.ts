import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import i18n from "@/i18n.ts";
import ScheduledObjectPage from "./ScheduledObjectPage.vue";
import ScheduledObjectForm from "@/components/scheduled_object/scheduled_object_form/ScheduledObjectForm.vue";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", () => ({ useRoute: () => ({ params: { id: "4" } }) }));

const data = {
  id: 4,
  title: "Weekly report",
  description: "",
  object_type: "task",
  object_start_date: "2026-01-01T09:00:00Z",
  object_end_date: "2026-01-01T10:00:00Z",
  kanban_card_setup: null,
  group_list: [2],
  frequency: "Weekly",
  frequency_attribute: { day_of_the_week: "monday" },
  start_date: "2026-01-01",
  end_date: null,
  number_of_repeats: -1,
  is_active: true,
  run_count: 2,
  last_run: "2026-01-05",
  date_created: "",
  date_modified: "a",
};

function response(status: number, body: unknown = {}, statusText = "") {
  return { status, statusText, json: () => Promise.resolve(body) } as Response;
}

// Answers the audit request of the activity tab, and hands the page's own requests to `handler`
function mockApi(handler: (method: string) => Response) {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
    if (String(input).endsWith("/audit/?page=1")) {
      return Promise.resolve(response(200, { results: [], next: null }));
    }
    return Promise.resolve(handler(init?.method ?? "GET"));
  });
}

function pageCalls(fetchMock: ReturnType<typeof mockApi>) {
  return fetchMock.mock.calls.filter((call) => !String(call[0]).includes("/audit/"));
}

async function mountPage(level = 4) {
  usePermissionStore().maximumPermissions.scheduled_object = level;
  const wrapper = mount(ScheduledObjectPage, { global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

describe("ScheduledObjectPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the scheduled object, shows it and prepares the activity tab", async () => {
    const fetchMock = mockApi(() => response(200, data));
    const wrapper = await mountPage();

    expect(pageCalls(fetchMock)[0][0]).toBe("/api/v1/scheduled_object/4/");
    expect(fetchMock.mock.calls.some((call) => String(call[0]) === "/api/v1/scheduled_object/4/audit/?page=1")).toBe(true);
    expect(wrapper.find("h1").text()).toBe("Weekly report");
    expect(wrapper.text()).toContain("Run 2 time(s).");
    expect(wrapper.text()).toContain("Last run: 2026-01-05");
    expect(useObjectStore().destination).toBe("scheduled_object");
    expect(useObjectStore().id).toBe(4);
  });

  test("a 404 redirects to not found", async () => {
    mockApi(() => response(404));
    await mountPage();
    expect(pushMock).toHaveBeenCalledWith({ name: "not-found" });
  });

  test("a 403 redirects to forbidden", async () => {
    mockApi(() => response(403));
    await mountPage();
    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("saving sends a PATCH and shows the confirmation", async () => {
    const fetchMock = mockApi((method) =>
      method === "PATCH" ? response(200, { ...data, title: "Renamed", date_modified: "b" }) : response(200, data),
    );
    const wrapper = await mountPage();

    wrapper.findComponent(ScheduledObjectForm).vm.$emit("submit", { title: "Renamed" });
    await flushPromises();

    expect(pageCalls(fetchMock).some((call) => call[1]?.method === "PATCH")).toBe(true);
    expect(wrapper.find("h1").text()).toBe("Renamed");
    expect(wrapper.text()).toContain("Saved");
  });

  test("a failed save shows the error and keeps the form", async () => {
    mockApi((method) => (method === "PATCH" ? response(400, { title: ["bad"] }) : response(200, data)));
    const wrapper = await mountPage();

    wrapper.findComponent(ScheduledObjectForm).vm.$emit("submit", { title: "" });
    await flushPromises();

    expect(wrapper.find("h1").text()).toBe("Weekly report");
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("deleting returns to the list", async () => {
    const fetchMock = mockApi((method) => (method === "DELETE" ? response(204) : response(200, data)));
    const wrapper = await mountPage();

    const remove = wrapper.findAllComponents(WlkButton).find((item) => item.text().includes("Delete"));
    await remove?.trigger("click");
    await flushPromises();

    expect(pageCalls(fetchMock).some((call) => call[1]?.method === "DELETE")).toBe(true);
    expect(pushMock).toHaveBeenCalledWith("/scheduled_object");
  });

  test("users below the edit and delete levels do not get those buttons", async () => {
    mockApi(() => response(200, data));
    const wrapper = await mountPage(1);

    const labels = wrapper.findAllComponents(WlkButton).map((item) => item.text());
    expect(labels.some((text) => text.includes("Save"))).toBe(false);
    expect(labels.some((text) => text.includes("Delete"))).toBe(false);
  });
});
