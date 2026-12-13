import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkSelect, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { GroupPage } from ".";

const { pushMock, routeId } = vi.hoisted(() => ({ pushMock: vi.fn(), routeId: { value: "2" } }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", () => ({ useRoute: () => ({ params: { id: routeId.value } }) }));

const group = { id: 2, name: "QA Team", parent_group: 3, parent_group_name: "Empty Group" };
const list = {
  status: 200,
  body: {
    count: 3, next: null, previous: null,
    results: [
      { id: 1, name: "Administration", parent_group: null, parent_group_name: null },
      group,
      { id: 3, name: "Empty Group", parent_group: null, parent_group_name: null },
    ],
  },
};

type Reply = { status: number; body?: unknown; statusText?: string };

// One reply per call, in order - the group loads first, then the list of parents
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
  const wrapper = mount(GroupPage, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub, UserGroupList: true, AddUserGroup: true } },
  });
  await flushPromises();
  return wrapper;
}

describe("GroupPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    routeId.value = "2";
    const levels = usePermissionStore().maximumPermissions;
    levels.administration_create_group = 4;
    levels.administration_assign_user_to_group = 4;
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the group and its possible parents", async () => {
    const fetchSpy = mockFetch({ status: 200, body: group }, list);

    const wrapper = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/group/2/");
    expect(wrapper.find("h1").text()).toBe("Group Information");
    expect(wrapper.findComponent(WlkTextInput).props("modelValue")).toBe("QA Team");
    expect(wrapper.findComponent(WlkSelect).props("modelValue")).toBe(3);
  });

  test("a group can not be offered as its own parent", async () => {
    mockFetch({ status: 200, body: group }, list);

    const wrapper = await mountPage();

    expect(wrapper.findAll("option").map((option) => option.text())).toEqual([
      "No parent group", "Administration", "Empty Group",
    ]);
  });

  test("a group with no parent shows no parent", async () => {
    mockFetch({ status: 200, body: { ...group, parent_group: null, parent_group_name: null } }, list);

    const wrapper = await mountPage();

    expect(wrapper.findComponent(WlkSelect).props("modelValue")).toBe(0);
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

  test("saving patches the name and parent, with no parent sent as null", async () => {
    const fetchSpy = mockFetch({ status: 200, body: group }, list, { status: 200, body: { ...group, parent_group: null } });
    const wrapper = await mountPage();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "QA");
    wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", 0);
    await wrapper.vm.$nextTick();
    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    const init = fetchSpy.mock.calls[2][1] as RequestInit;
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({ name: "QA", parent_group: null });
    expect(wrapper.find(".save-status").text()).toBe("Your group has been saved.");
  });

  test("a 400 while saving shows the reason", async () => {
    mockFetch({ status: 200, body: group }, list, { status: 400, body: { parent_group: ["A group can not be its own parent."] } });
    const wrapper = await mountPage();

    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(useErrorStore().message).toBe("A group can not be its own parent.");
    expect(useErrorStore().showErrorModal).toBe(true);
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %i while saving goes to %j", async (status, destination) => {
    mockFetch({ status: 200, body: group }, list, { status });
    const wrapper = await mountPage();

    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("someone who can only view gets no save, delete or add controls", async () => {
    const levels = usePermissionStore().maximumPermissions;
    levels.administration_create_group = 1;
    levels.administration_assign_user_to_group = 0;
    mockFetch({ status: 200, body: group }, list);

    const wrapper = await mountPage();

    expect(wrapper.find(".save-button").exists()).toBe(false);
    expect(wrapper.find(".delete-button").exists()).toBe(false);
    expect(wrapper.findComponent({ name: "AddUserGroup" }).exists()).toBe(false);
    expect(wrapper.findComponent(WlkTextInput).props("disabled")).toBe(true);
  });

  test("the Administration group is read-only with a note, and has no delete button", async () => {
    routeId.value = "1";
    mockFetch({ status: 200, body: { id: 1, name: "Administration", parent_group: null, parent_group_name: null } }, list);

    const wrapper = await mountPage();

    expect(wrapper.find(".protected-note").exists()).toBe(true);
    expect(wrapper.find(".save-button").exists()).toBe(false);
    expect(wrapper.find(".delete-button").exists()).toBe(false);
  });

  test("delete asks first, then deletes and goes back to the search", async () => {
    const fetchSpy = mockFetch({ status: 200, body: group }, list, { status: 204 });
    const wrapper = await mountPage();

    await wrapper.find(".delete-button").trigger("click");
    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(true);
    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect((fetchSpy.mock.calls[2][1] as RequestInit).method).toBe("DELETE");
    expect(pushMock).toHaveBeenCalledWith("/settings/group/");
  });

  test("cancelling the delete keeps everything", async () => {
    const fetchSpy = mockFetch({ status: 200, body: group }, list);
    const wrapper = await mountPage();
    await wrapper.find(".delete-button").trigger("click");

    await wrapper.find(".cancel-delete").trigger("click");

    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(false);
    expect(fetchSpy).toHaveBeenCalledTimes(2);
  });

  test.each([
    [404, "/settings/group/"],
    [400, null],
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i while deleting is handled", async (status, destination) => {
    mockFetch({ status: 200, body: group }, list, { status, body: { detail: "No" }, statusText: "Broken" });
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
  });

  test("lists the members and lets people be added", async () => {
    mockFetch({ status: 200, body: group }, list);

    const wrapper = await mountPage();

    expect(wrapper.findComponent({ name: "UserGroupList" }).props("filter")).toEqual({ group: 2 });
    expect(wrapper.findComponent({ name: "AddUserGroup" }).props("preset")).toEqual({ group: 2 });
  });
});
