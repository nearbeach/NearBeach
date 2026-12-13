import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { UserGroupList } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

// A fresh copy each time - the component changes the rows it is given
const makeRows = () => [
  {
    id: 11, user: 3, username: "tm", first_name: "Team", last_name: "Member", email: "tm@example.com",
    group: 2, group_name: "QA Team", permission_set: 5, permission_set_name: "Read Only", group_leader: false,
  },
  {
    id: 12, user: 4, username: "ti", first_name: "", last_name: "", email: "ti@example.com",
    group: 2, group_name: "QA Team", permission_set: 6, permission_set_name: "Extra", group_leader: true,
  },
];

type Reply = { status: number; body?: unknown; statusText?: string };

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

const page = (results: unknown[], next: string | null = null) => ({ count: results.length, next, previous: null, results });

async function mountList(props: Record<string, unknown> = {}) {
  const wrapper = mount(UserGroupList, {
    props: { filter: { group: 2 }, showUser: true, showPermissionSet: true, canEdit: true, canDelete: true, ...props },
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
  await flushPromises();
  return wrapper;
}

describe("UserGroupList", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the rows for its filter", async () => {
    const fetchSpy = mockFetch({ status: 200, body: page(makeRows()) });

    const wrapper = await mountList({ filter: { user: 3, group: 2 } });

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/user_group/?user=3&group=2");
    expect(wrapper.findAll(".user-group-row")).toHaveLength(2);
  });

  test("shows only the columns asked for", async () => {
    mockFetch({ status: 200, body: page(makeRows()) });

    const wrapper = await mountList({ showUser: true, showGroup: false, showPermissionSet: false });

    expect(wrapper.findAll("th").map((th) => th.text())).toEqual(["User", "Group leader", "Actions"]);
  });

  test("a user without a name is shown by username, and everyone links to their page", async () => {
    mockFetch({ status: 200, body: page(makeRows()) });

    const wrapper = await mountList();

    const links = wrapper.findAllComponents(RouterLinkStub);
    expect(links.map((link) => link.text())).toContain("Team Member");
    expect(links.map((link) => link.text())).toContain("ti");
    expect(links.map((link) => link.props("to"))).toEqual(
      expect.arrayContaining(["/settings/user/3/", "/settings/permission_set/5/"]),
    );
  });

  test("says so when nobody is there", async () => {
    mockFetch({ status: 200, body: page([]) });

    const wrapper = await mountList();

    expect(wrapper.find(".no-rows").text()).toBe("Nobody is here yet.");
  });

  test("the group leader box reflects the row, and is locked without edit rights", async () => {
    mockFetch({ status: 200, body: page(makeRows()) });

    const wrapper = await mountList({ canEdit: false });

    const boxes = wrapper.findAll<HTMLInputElement>(".group-leader");
    expect(boxes.map((box) => box.element.checked)).toEqual([false, true]);
    expect(boxes.every((box) => box.element.disabled)).toBe(true);
  });

  test("ticking the group leader box patches the row", async () => {
    const fetchSpy = mockFetch({ status: 200, body: page(makeRows()) }, { status: 200, body: {} });
    const wrapper = await mountList();

    const box = wrapper.findAll<HTMLInputElement>(".group-leader")[0];
    box.element.checked = true;
    await box.trigger("change");
    await flushPromises();

    const init = fetchSpy.mock.calls[1][1] as RequestInit;
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/administration/user_group/11/");
    expect([init.method, JSON.parse(init.body as string)]).toEqual(["PATCH", { group_leader: true }]);
  });

  test("a refused group leader change puts the box back and says why", async () => {
    mockFetch({ status: 200, body: page(makeRows()) }, { status: 400, body: { detail: "Not allowed" } });
    const wrapper = await mountList();

    const box = wrapper.findAll<HTMLInputElement>(".group-leader")[0];
    box.element.checked = true;
    await box.trigger("change");
    await flushPromises();

    expect(box.element.checked).toBe(false);
    expect(useErrorStore().message).toBe("Not allowed");
    expect(useErrorStore().showErrorModal).toBe(true);
  });

  test("a server error while changing the leader goes to the server error page", async () => {
    mockFetch({ status: 200, body: page(makeRows()) }, { status: 500, statusText: "Broken" });
    const wrapper = await mountList();

    const box = wrapper.findAll<HTMLInputElement>(".group-leader")[1];
    box.element.checked = false;
    await box.trigger("change");
    await flushPromises();

    expect(box.element.checked).toBe(true);
    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });

  test("there is no remove button without delete rights", async () => {
    mockFetch({ status: 200, body: page(makeRows()) });

    const wrapper = await mountList({ canDelete: false });

    expect(wrapper.find(".remove-row").exists()).toBe(false);
  });

  test("remove asks first, then deletes and reloads", async () => {
    const fetchSpy = mockFetch(
      { status: 200, body: page(makeRows()) },
      { status: 204 },
      { status: 200, body: page([makeRows()[1]]) },
    );
    const wrapper = await mountList();

    await wrapper.find(".remove-row").trigger("click");
    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(true);
    expect(fetchSpy).toHaveBeenCalledTimes(1);

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect((fetchSpy.mock.calls[1][1] as RequestInit).method).toBe("DELETE");
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/administration/user_group/11/");
    expect(wrapper.findAll(".user-group-row")).toHaveLength(1);
    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(false);
  });

  test("cancelling the remove deletes nothing", async () => {
    const fetchSpy = mockFetch({ status: 200, body: page(makeRows()) });
    const wrapper = await mountList();
    await wrapper.find(".remove-row").trigger("click");

    await wrapper.find(".cancel-delete").trigger("click");

    expect(wrapper.find(".confirm-delete-modal").exists()).toBe(false);
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("a refused remove says why", async () => {
    mockFetch({ status: 200, body: page(makeRows()) }, { status: 400, body: { detail: "Only a superuser" } });
    const wrapper = await mountList();
    await wrapper.find(".remove-row").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect(useErrorStore().message).toBe("Only a superuser");
  });

  test("a server error while removing goes to the server error page", async () => {
    mockFetch({ status: 200, body: page(makeRows()) }, { status: 500, statusText: "Broken" });
    const wrapper = await mountList();
    await wrapper.find(".remove-row").trigger("click");

    await wrapper.find(".confirm-delete").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });

  test("changing the refresh key loads the rows again", async () => {
    const fetchSpy = mockFetch({ status: 200, body: page(makeRows()) }, { status: 200, body: page([]) });
    const wrapper = await mountList({ refreshKey: 0 });

    await wrapper.setProps({ refreshKey: 1 });
    await flushPromises();

    expect(fetchSpy).toHaveBeenCalledTimes(2);
    expect(wrapper.findAll(".user-group-row")).toHaveLength(0);
  });

  test("show more adds the next page", async () => {
    const fetchSpy = mockFetch(
      { status: 200, body: page([makeRows()[0]], "http://localhost/api/v1/administration/user_group/?group=2&page=2") },
      { status: 200, body: page([makeRows()[1]]) },
    );
    const wrapper = await mountList();

    await wrapper.find(".show-more").trigger("click");
    await flushPromises();

    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/administration/user_group/?group=2&page=2");
    expect(wrapper.findAll(".user-group-row")).toHaveLength(2);
  });

  test("a 403 while loading goes to the forbidden page", async () => {
    mockFetch({ status: 403 });

    await mountList();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other load error goes to the server error page", async () => {
    mockFetch({ status: 500, statusText: "Broken" });

    await mountList();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
