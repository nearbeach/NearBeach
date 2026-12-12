import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { useObjectMetaDataStore } from "@/stores/object_meta_data/object_meta_data.ts";
import { ObjectStatusPage } from ".";

const { pushMock, routeDestination } = vi.hoisted(() => ({ pushMock: vi.fn(), routeDestination: { value: "project" } }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", () => ({ useRoute: () => ({ params: { destination: routeDestination.value } }) }));

const makeStatuses = () => [
  { id: 1, status: "New", higher_order_status: { value: "Backlog", label: "Backlog" }, sort_order: 0, object_count: 4 },
  { id: 2, status: "In Progress", higher_order_status: { value: "Normal", label: "Normal" }, sort_order: 1, object_count: 1 },
  { id: 3, status: "Closed", higher_order_status: { value: "Closed", label: "Closed" }, sort_order: 2, object_count: 0 },
];

type Reply = { status: number; body?: unknown; statusText?: string };

// One reply per call, in order - the list always loads first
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

async function mountPage(...afterLoad: Reply[]) {
  const spy = mockFetch({ status: 200, body: makeStatuses() }, ...afterLoad);
  const wrapper = mount(ObjectStatusPage, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
  await flushPromises();
  return { wrapper, spy };
}

const names = (wrapper: Awaited<ReturnType<typeof mountPage>>["wrapper"]) =>
  wrapper.findAll(".status-name").map((item) => item.text());

describe("ObjectStatusPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    routeDestination.value = "project";
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the statuses for the kind of object in the url, in order", async () => {
    const { wrapper, spy } = await mountPage();

    expect(spy.mock.calls[0][0]).toBe("/api/v1/administration/object_status/project/");
    expect(wrapper.find("h1").text()).toBe("Project Statuses");
    expect(names(wrapper)).toEqual(["New", "In Progress", "Closed"]);
    expect(wrapper.findAll(".status-higher-order").map((item) => item.text())).toEqual(["Backlog", "Normal", "Closed"]);
  });

  test("shows how many objects are in each status", async () => {
    const { wrapper } = await mountPage();

    expect(wrapper.findAll(".status-object-count").map((item) => item.text())).toEqual([
      "4 objects", "1 object", "Nothing in it",
    ]);
  });

  test("the delete dialog says how many objects are in the status", async () => {
    const { wrapper } = await mountPage();

    await wrapper.findAll(".delete-status")[0].trigger("click");

    expect(wrapper.find(".object-count").text()).toBe("In this status now: 4 objects.");
  });

  test("deleting adds the deleted status's objects to the one they moved to", async () => {
    const { wrapper } = await mountPage({ status: 200, body: { migrated: 4 } });
    await wrapper.findAll(".delete-status")[0].trigger("click");

    wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).vm.$emit("confirm", 2);
    await flushPromises();

    expect(wrapper.findAll(".status-name").map((item) => item.text())).toEqual(["In Progress", "Closed"]);
    expect(wrapper.findAll(".status-object-count").map((item) => item.text())).toEqual(["5 objects", "Nothing in it"]);
  });

  test("a new status has no objects", async () => {
    const created = { id: 9, status: "Waiting", higher_order_status: { value: "Normal", label: "Normal" }, sort_order: 3, object_count: 0 };
    const { wrapper } = await mountPage({ status: 201, body: created });

    await wrapper.find(".add-status").trigger("click");
    wrapper.findComponent({ name: "ObjectStatusEditModal" }).vm.$emit("save", { status: "Waiting", higher_order_status: "Normal" });
    await flushPromises();

    expect(wrapper.findAll(".status-object-count")[3].text()).toBe("Nothing in it");
  });

  test("says that new objects start in the first status", async () => {
    const { wrapper } = await mountPage();

    expect(wrapper.find(".first-status-note").text()).toBe("New objects start in the first status.");
  });

  test("each kind of object gets its own title and url", async () => {
    routeDestination.value = "requirement_item";
    const { wrapper, spy } = await mountPage();

    expect(spy.mock.calls[0][0]).toBe("/api/v1/administration/object_status/requirement_item/");
    expect(wrapper.find("h1").text()).toBe("Requirement Item Statuses");
  });

  test("an unknown kind of object goes to the not found page without asking the server", async () => {
    routeDestination.value = "banana";
    const spy = vi.spyOn(globalThis, "fetch");

    mount(ObjectStatusPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "not-found" });
    expect(spy).not.toHaveBeenCalled();
  });

  test.each([
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i while loading goes to %j", async (status, destination) => {
    mockFetch({ status, statusText: "Broken" });
    mount(ObjectStatusPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("the first status can not move up and the last can not move down", async () => {
    const { wrapper } = await mountPage();

    const up = wrapper.findAll(".move-up").map((button) => button.attributes("disabled") !== undefined);
    const down = wrapper.findAll(".move-down").map((button) => button.attributes("disabled") !== undefined);
    expect(up).toEqual([true, false, false]);
    expect(down).toEqual([false, false, true]);
  });

  test("only one status left means no delete button", async () => {
    mockFetch({ status: 200, body: [makeStatuses()[0]] });
    const wrapper = mount(ObjectStatusPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
    await flushPromises();

    expect(wrapper.find(".delete-status").exists()).toBe(false);
  });

  test("an empty list says one is needed", async () => {
    mockFetch({ status: 200, body: [] });
    const wrapper = mount(ObjectStatusPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
    await flushPromises();

    expect(wrapper.find(".need-one").exists()).toBe(true);
  });

  // --- ordering -----------------------------------------------------------------------------------------------

  test("moving a status down posts the new order and shows what the server answers", async () => {
    const reordered = [makeStatuses()[1], makeStatuses()[0], makeStatuses()[2]];
    const { wrapper, spy } = await mountPage({ status: 200, body: reordered });

    await wrapper.findAll(".move-down")[0].trigger("click");
    await flushPromises();

    const init = spy.mock.calls[1][1] as RequestInit;
    expect(spy.mock.calls[1][0]).toBe("/api/v1/administration/object_status/project/resort/");
    expect([init.method, JSON.parse(init.body as string)]).toEqual(["POST", { order: [2, 1, 3] }]);
    expect(names(wrapper)).toEqual(["In Progress", "New", "Closed"]);
  });

  test("dragging a status posts the order the drag made", async () => {
    const { wrapper, spy } = await mountPage({ status: 200, body: makeStatuses() });

    wrapper.findComponent(DragAndDrop).vm.$emit("moved", {
      same_cell: true,
      object_id: 3,
      source: { column_id: 0, level_id: 0, index: 2 },
      destination: { column_id: 0, level_id: 0, index: 0 },
    });
    await flushPromises();

    expect(JSON.parse((spy.mock.calls[1][1] as RequestInit).body as string)).toEqual({ order: [3, 1, 2] });
  });

  test("a refused reorder puts the list back and says why", async () => {
    const { wrapper } = await mountPage({ status: 400, body: { detail: "Not every status" } });

    await wrapper.findAll(".move-down")[0].trigger("click");
    await flushPromises();

    expect(names(wrapper)).toEqual(["New", "In Progress", "Closed"]);
    expect(useErrorStore().message).toBe("Not every status");
    expect(useErrorStore().showErrorModal).toBe(true);
  });

  test("a server error while reordering also puts the list back", async () => {
    const { wrapper } = await mountPage({ status: 500, statusText: "Broken" });

    await wrapper.findAll(".move-up")[1].trigger("click");
    await flushPromises();

    expect(names(wrapper)).toEqual(["New", "In Progress", "Closed"]);
    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });

  test("a drag that lands where it started does nothing", async () => {
    const { wrapper, spy } = await mountPage();

    wrapper.findComponent(DragAndDrop).vm.$emit("moved", {
      same_cell: true, object_id: 1,
      source: { column_id: 0, level_id: 0, index: 1 },
      destination: { column_id: 0, level_id: 0, index: 1 },
    });
    await flushPromises();

    expect(spy).toHaveBeenCalledTimes(1);
  });

  // --- adding and editing -------------------------------------------------------------------------------------

  test("adding opens an empty dialog, posts, and adds the status at the end", async () => {
    const created = { id: 9, status: "Waiting", higher_order_status: { value: "Blocked", label: "Blocked" }, sort_order: 3, object_count: 0 };
    const { wrapper, spy } = await mountPage({ status: 201, body: created });

    await wrapper.find(".add-status").trigger("click");
    const modal = wrapper.findComponent({ name: "ObjectStatusEditModal" });
    expect(modal.exists()).toBe(true);
    modal.vm.$emit("save", { status: "Waiting", higher_order_status: "Blocked" });
    await flushPromises();

    const init = spy.mock.calls[1][1] as RequestInit;
    expect([init.method, JSON.parse(init.body as string)]).toEqual(["POST", { status: "Waiting", higher_order_status: "Blocked" }]);
    expect(names(wrapper)).toEqual(["New", "In Progress", "Closed", "Waiting"]);
    expect(wrapper.findComponent({ name: "ObjectStatusEditModal" }).exists()).toBe(false);
  });

  test("editing patches that status and updates it in place", async () => {
    const edited = { ...makeStatuses()[1], status: "Working", higher_order_status: { value: "Blocked", label: "Blocked" } };
    const { wrapper, spy } = await mountPage({ status: 200, body: edited });

    await wrapper.findAll(".edit-status")[1].trigger("click");
    wrapper.findComponent({ name: "ObjectStatusEditModal" }).vm.$emit("save", { status: "Working", higher_order_status: "Blocked" });
    await flushPromises();

    expect(spy.mock.calls[1][0]).toBe("/api/v1/administration/object_status/project/2/");
    expect((spy.mock.calls[1][1] as RequestInit).method).toBe("PATCH");
    expect(names(wrapper)).toEqual(["New", "Working", "Closed"]);
  });

  test("cancelling the dialog changes nothing", async () => {
    const { wrapper, spy } = await mountPage();
    await wrapper.find(".add-status").trigger("click");

    wrapper.findComponent({ name: "ObjectStatusEditModal" }).vm.$emit("cancel");
    await wrapper.vm.$nextTick();

    expect(wrapper.findComponent({ name: "ObjectStatusEditModal" }).exists()).toBe(false);
    expect(spy).toHaveBeenCalledTimes(1);
  });

  test("a refused save keeps the dialog open and says why", async () => {
    const { wrapper } = await mountPage({ status: 400, body: { status: ["There is a status with this name already."] } });
    await wrapper.find(".add-status").trigger("click");

    wrapper.findComponent({ name: "ObjectStatusEditModal" }).vm.$emit("save", { status: "New", higher_order_status: "Normal" });
    await flushPromises();

    expect(wrapper.findComponent({ name: "ObjectStatusEditModal" }).exists()).toBe(true);
    expect(useErrorStore().message).toBe("There is a status with this name already.");
    expect(names(wrapper)).toEqual(["New", "In Progress", "Closed"]);
  });

  test.each([
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i while saving goes to %j", async (status, destination) => {
    const { wrapper } = await mountPage({ status, statusText: "Broken" });
    await wrapper.find(".add-status").trigger("click");

    wrapper.findComponent({ name: "ObjectStatusEditModal" }).vm.$emit("save", { status: "X", higher_order_status: "Normal" });
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  // --- deleting -----------------------------------------------------------------------------------------------

  test("delete asks where the objects go, then deletes with that and removes the status", async () => {
    const { wrapper, spy } = await mountPage({ status: 200, body: { migrated: 2 } });

    await wrapper.findAll(".delete-status")[0].trigger("click");
    const modal = wrapper.findComponent({ name: "ObjectStatusDeleteModal" });
    expect(modal.exists()).toBe(true);
    modal.vm.$emit("confirm", 2);
    await flushPromises();

    expect(spy.mock.calls[1][0]).toBe("/api/v1/administration/object_status/project/1/?migration_status=2");
    expect((spy.mock.calls[1][1] as RequestInit).method).toBe("DELETE");
    expect(names(wrapper)).toEqual(["In Progress", "Closed"]);
    expect(wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).exists()).toBe(false);
  });

  test("cancelling the delete deletes nothing", async () => {
    const { wrapper, spy } = await mountPage();
    await wrapper.findAll(".delete-status")[0].trigger("click");

    wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).vm.$emit("cancel");
    await wrapper.vm.$nextTick();

    expect(wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).exists()).toBe(false);
    expect(spy).toHaveBeenCalledTimes(1);
  });

  test("a delete that finds it already gone still removes it from the list", async () => {
    const { wrapper } = await mountPage({ status: 404 });
    await wrapper.findAll(".delete-status")[0].trigger("click");

    wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).vm.$emit("confirm", 2);
    await flushPromises();

    expect(names(wrapper)).toEqual(["In Progress", "Closed"]);
  });

  test("a refused delete keeps the status and says why", async () => {
    const { wrapper } = await mountPage({ status: 400, body: { detail: "There has to be at least one status." } });
    await wrapper.findAll(".delete-status")[0].trigger("click");

    wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).vm.$emit("confirm", 2);
    await flushPromises();

    expect(names(wrapper)).toEqual(["New", "In Progress", "Closed"]);
    expect(useErrorStore().message).toBe("There has to be at least one status.");
  });

  test.each([
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i while deleting goes to %j", async (status, destination) => {
    const { wrapper } = await mountPage({ status, statusText: "Broken" });
    await wrapper.findAll(".delete-status")[0].trigger("click");

    wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).vm.$emit("confirm", 2);
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  // --- the rest of the app ------------------------------------------------------------------------------------

  test("every change is shared with the status lists the rest of the app uses", async () => {
    const created = { id: 9, status: "Waiting", higher_order_status: { value: "Normal", label: "Normal" }, sort_order: 3, object_count: 0 };
    const { wrapper } = await mountPage({ status: 201, body: created }, { status: 200, body: { migrated: 0 } });
    const store = useObjectMetaDataStore();

    await wrapper.find(".add-status").trigger("click");
    wrapper.findComponent({ name: "ObjectStatusEditModal" }).vm.$emit("save", { status: "Waiting", higher_order_status: "Normal" });
    await flushPromises();
    expect(store.object_status.project.map((row) => row.status)).toEqual(["New", "In Progress", "Closed", "Waiting"]);

    await wrapper.findAll(".delete-status")[0].trigger("click");
    wrapper.findComponent({ name: "ObjectStatusDeleteModal" }).vm.$emit("confirm", 2);
    await flushPromises();
    expect(store.object_status.project.map((row) => row.status)).toEqual(["In Progress", "Closed", "Waiting"]);
    expect(store.object_status.task).toEqual([]);
  });
});
