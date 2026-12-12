import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkCheckBox, WlkSelect, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { PermissionSetPage } from ".";

const { pushMock, routeId } = vi.hoisted(() => ({ pushMock: vi.fn(), routeId: { value: "5" } }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", () => ({ useRoute: () => ({ params: { id: routeId.value } }) }));

const permissionSet = {
  id: 5, name: "Read Only",
  administration_assign_user_to_group: 0, administration_create_group: 2, administration_create_permission_set: 0,
  administration_create_user: 0,
  customer: 1, kanban_board: 1, organisation: 1, project: 1, request_for_change: 1, requirement: 1,
  schedule_object: 0, sprint: 1, task: 1, tag: 1,
  document: 1, kanban_note: 0, project_note: 0, task_note: 0, requirement_note: 0, requirement_item_note: 0,
  organisation_note: 0,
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
  const wrapper = mount(PermissionSetPage, {
    global: {
      plugins: [i18n],
      stubs: { RouterLink: RouterLinkStub, UserGroupList: true, AddUserGroup: true },
    },
  });
  await flushPromises();
  return wrapper;
}

function grantAll() {
  const levels = usePermissionStore().maximumPermissions;
  levels.administration_create_permission_set = 4;
  levels.administration_assign_user_to_group = 4;
}

describe("PermissionSetPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    routeId.value = "5";
    grantAll();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the permission set into the form", async () => {
    const fetchSpy = mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/permission_set/5/");
    expect(wrapper.find("h1").text()).toBe("Permission Set Information");
    expect(wrapper.findComponent(WlkTextInput).props("modelValue")).toBe("Read Only");
    // 4 administration + 10 object levels, and 7 extra abilities
    expect(wrapper.findAllComponents(WlkSelect)).toHaveLength(14);
    expect(wrapper.findAllComponents(WlkCheckBox)).toHaveLength(7);
  });

  test("each select shows its level and each box its extra ability", async () => {
    mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    const levels = wrapper.findAllComponents(WlkSelect).map((select) => select.props("modelValue"));
    expect(levels[1]).toBe(2);
    expect(levels[4]).toBe(1);
    const boxes = wrapper.findAllComponents(WlkCheckBox).map((box) => box.props("modelValue"));
    expect(boxes[0]).toBe(true);
    expect(boxes[1]).toBe(false);
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %i while loading goes to %j", async (status, destination) => {
    mockFetch({ status, statusText: "Broken" });

    await mountPage();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("saving patches the name, every level and every extra ability", async () => {
    const fetchSpy = mockFetch({ status: 200, body: permissionSet }, { status: 200, body: { ...permissionSet, project: 3 } });
    const wrapper = await mountPage();

    // 4 administration selects, then customer, kanban board, organisation and project
    wrapper.findAllComponents(WlkSelect)[7].vm.$emit("update:modelValue", 3);
    wrapper.findAllComponents(WlkCheckBox)[1].vm.$emit("update:modelValue", true);
    await wrapper.vm.$nextTick();
    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    const init = fetchSpy.mock.calls[1][1] as RequestInit;
    const sent = JSON.parse(init.body as string);
    expect(init.method).toBe("PATCH");
    expect(sent.name).toBe("Read Only");
    expect(sent.project).toBe(3);
    expect(sent.kanban_note).toBe(1);
    expect(sent.document).toBe(1);
    expect(wrapper.find(".save-status").text()).toBe("Your permission set has been saved.");
  });

  test("a 400 while saving shows the reason", async () => {
    mockFetch({ status: 200, body: permissionSet }, { status: 400, body: { detail: "Too high" } });
    const wrapper = await mountPage();

    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(useErrorStore().message).toBe("Too high");
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(wrapper.find(".save-status").exists()).toBe(false);
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %i while saving goes to %j", async (status, destination) => {
    mockFetch({ status: 200, body: permissionSet }, { status });
    const wrapper = await mountPage();

    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("someone who can only view gets a read-only form with no buttons", async () => {
    const levels = usePermissionStore().maximumPermissions;
    levels.administration_create_permission_set = 1;
    levels.administration_assign_user_to_group = 0;
    mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    expect(wrapper.find(".save-button").exists()).toBe(false);
    expect(wrapper.find(".delete-button").exists()).toBe(false);
    expect(wrapper.findAllComponents(WlkSelect).every((select) => select.props("disabled"))).toBe(true);
    expect(wrapper.findComponent({ name: "AddUserGroup" }).exists()).toBe(false);
  });

  test("someone who can edit but not delete gets no delete button", async () => {
    usePermissionStore().maximumPermissions.administration_create_permission_set = 3;
    mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    expect(wrapper.find(".save-button").exists()).toBe(true);
    expect(wrapper.find(".delete-button").exists()).toBe(false);
  });

  test("a delegate is not offered more administration than they hold", async () => {
    const levels = usePermissionStore().maximumPermissions;
    levels.administration_create_permission_set = 3;
    levels.administration_create_user = 2;
    mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    // The create_user select is the fourth administration one
    const options = wrapper.findAllComponents(WlkSelect)[3].findAll("option");
    expect(options.map((option) => option.attributes("disabled") !== undefined)).toEqual([false, false, false, true, true]);
  });

  test("a superuser is offered every level", async () => {
    usePermissionStore().maximumPermissions.administration_create_user = 0;
    useUserStore().is_superuser = true;
    mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    const options = wrapper.findAllComponents(WlkSelect)[3].findAll("option");
    expect(options.some((option) => option.attributes("disabled") !== undefined)).toBe(false);
  });

  test("a level above the delegate's own that is already set stays selectable", async () => {
    const levels = usePermissionStore().maximumPermissions;
    levels.administration_create_permission_set = 3;
    mockFetch({ status: 200, body: { ...permissionSet, administration_create_group: 4 } });

    const wrapper = await mountPage();

    const options = wrapper.findAllComponents(WlkSelect)[1].findAll("option");
    expect(options[4].attributes("disabled")).toBeUndefined();
  });

  test("the Administration permission set is read-only with a note, and has no delete button", async () => {
    routeId.value = "1";
    mockFetch({ status: 200, body: { ...permissionSet, id: 1, name: "Administration Permission Set" } });

    const wrapper = await mountPage();

    expect(wrapper.find(".protected-note").exists()).toBe(true);
    expect(wrapper.find(".save-button").exists()).toBe(false);
    expect(wrapper.find(".delete-button").exists()).toBe(false);
  });

  test("delete asks first, then deletes and goes back to the search", async () => {
    const fetchSpy = mockFetch({ status: 200, body: permissionSet }, { status: 204 });
    const wrapper = await mountPage();

    await wrapper.find(".delete-button").trigger("click");
    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(true);
    expect(fetchSpy).toHaveBeenCalledTimes(1);

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect((fetchSpy.mock.calls[1][1] as RequestInit).method).toBe("DELETE");
    expect(pushMock).toHaveBeenCalledWith("/settings/permission_set/");
  });

  test("cancelling the delete keeps everything", async () => {
    const fetchSpy = mockFetch({ status: 200, body: permissionSet });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".cancel-delete").trigger("click");

    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(false);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("a delete that finds it already gone still goes back to the search", async () => {
    mockFetch({ status: 200, body: permissionSet }, { status: 404 });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith("/settings/permission_set/");
  });

  test.each([
    [400, null],
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i while deleting is handled", async (status, destination) => {
    mockFetch({ status: 200, body: permissionSet }, { status, body: { detail: "No" }, statusText: "Broken" });
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    if (destination === null) {
      expect(useErrorStore().message).toBe("No");
      expect(pushMock).not.toHaveBeenCalled();
    } else {
      expect(pushMock).toHaveBeenCalledWith(destination);
    }
    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(false);
  });

  test("shows who holds it, and lets people be added, for someone who can assign", async () => {
    mockFetch({ status: 200, body: permissionSet });

    const wrapper = await mountPage();

    const list = wrapper.findComponent({ name: "UserGroupList" });
    expect(list.props("filter")).toEqual({ permission_set: 5 });
    expect(wrapper.findComponent({ name: "AddUserGroup" }).props("preset")).toEqual({ permission_set: 5 });
  });
});
