import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { AddUserGroup } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const users = [
  { id: 8, username: "rox", first_name: "Read", last_name: "Extra" },
  { id: 9, username: "tnp", first_name: "", last_name: "" },
];
const groups = [{ id: 2, name: "QA Team" }, { id: 3, name: "Empty Group" }];
const permissionSets = [{ id: 5, name: "Read Only" }, { id: 6, name: "Edit Only" }];

const page = (results: unknown[]) => ({ count: results.length, next: null, previous: null, results });

// Answers by url, so the order the lists load in does not matter
function mockFetch(overrides: Record<string, { status: number; body?: unknown; statusText?: string }> = {}) {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input: RequestInfo | URL) => {
    const url = String(input);
    const key = Object.keys(overrides).find((candidate) => url.includes(candidate));
    const reply = key !== undefined
      ? overrides[key]
      : url.includes("/user/") ? { status: 200, body: page(users) }
      : url.includes("/group/") ? { status: 200, body: page(groups) }
      : url.includes("/permission_set/") ? { status: 200, body: page(permissionSets) }
      : { status: 200, body: {} };

    return Promise.resolve({
      status: reply.status,
      statusText: reply.statusText ?? "",
      json: () => Promise.resolve(reply.body ?? {}),
    } as Response);
  });
}

function findPost(fetchSpy: ReturnType<typeof mockFetch>) {
  const post = fetchSpy.mock.calls.find((call) => (call[1] as RequestInit | undefined)?.method === "POST");
  if (post === undefined) {
    throw new Error("No POST was made");
  }
  return post;
}

async function mountAdd(preset: Record<string, number>) {
  const wrapper = mount(AddUserGroup, { props: { preset }, global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

async function tick(wrapper: { find: (selector: string) => { trigger: (event: string) => Promise<void> } }, selector: string) {
  await wrapper.find(selector).trigger("click");
}

async function chooseByLabel(wrapper: Awaited<ReturnType<typeof mountAdd>>, fieldset: string, text: string) {
  const label = wrapper.findAll(`${fieldset} label.choice`).find((candidate) => candidate.text().includes(text));
  if (label === undefined) {
    throw new Error(`No choice containing "${text}" in ${fieldset}`);
  }
  await label.find("input").setValue(true);
}

describe("AddUserGroup", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("a preset group only asks for users and permission sets", async () => {
    const fetchSpy = mockFetch();

    const wrapper = await mountAdd({ group: 2 });

    expect(wrapper.find(".choose-users").exists()).toBe(true);
    expect(wrapper.find(".choose-permission-sets").exists()).toBe(true);
    expect(wrapper.find(".choose-groups").exists()).toBe(false);
    expect(fetchSpy.mock.calls.map((call) => String(call[0])).some((url) => url.includes("/group/"))).toBe(false);
  });

  test("a preset user only asks for groups and permission sets", async () => {
    const fetchSpy = mockFetch();

    const wrapper = await mountAdd({ user: 3 });

    expect(wrapper.find(".choose-users").exists()).toBe(false);
    expect(wrapper.find(".choose-groups").exists()).toBe(true);
    expect(wrapper.find(".choose-permission-sets").exists()).toBe(true);
    expect(fetchSpy.mock.calls.map((call) => String(call[0])).some((url) => url.includes("/user/"))).toBe(false);
  });

  test("a preset permission set asks for users and groups", async () => {
    const wrapper = await mountAdd({ permission_set: 5 });

    expect(wrapper.find(".choose-users").exists()).toBe(true);
    expect(wrapper.find(".choose-groups").exists()).toBe(true);
    expect(wrapper.find(".choose-permission-sets").exists()).toBe(false);
  });

  test("lists the active users to pick from, by name or username", async () => {
    const fetchSpy = mockFetch();

    const wrapper = await mountAdd({ group: 2 });

    expect(String(fetchSpy.mock.calls[0][0])).toContain("is_active=true");
    expect(wrapper.findAll(".choose-users label.choice").map((label) => label.text())).toEqual([
      "Read Extra (rox)",
      "tnp (tnp)",
    ]);
  });

  test("add is disabled until everything needed is chosen", async () => {
    mockFetch();
    const wrapper = await mountAdd({ group: 2 });
    const button = wrapper.findComponent(WlkButton);
    expect(button.attributes("disabled")).toBeDefined();

    await chooseByLabel(wrapper, ".choose-users", "rox");
    expect(button.attributes("disabled")).toBeDefined();

    await chooseByLabel(wrapper, ".choose-permission-sets", "Read Only");
    expect(button.attributes("disabled")).toBeUndefined();
  });

  test("counts the users picked", async () => {
    mockFetch();
    const wrapper = await mountAdd({ group: 2 });

    await chooseByLabel(wrapper, ".choose-users", "rox");
    await chooseByLabel(wrapper, ".choose-users", "tnp");

    expect(wrapper.find(".selected-count").text()).toBe("2 selected");
  });

  test("adding posts the preset and the choices, then says how many were added and resets", async () => {
    const fetchSpy = mockFetch({ "/user_group/": { status: 201, body: [{ id: 1 }, { id: 2 }] } });
    const wrapper = await mountAdd({ group: 2 });
    await chooseByLabel(wrapper, ".choose-users", "rox");
    await chooseByLabel(wrapper, ".choose-permission-sets", "Read Only");
    await chooseByLabel(wrapper, ".choose-permission-sets", "Edit Only");
    await wrapper.find(".group-leader-choice input").setValue(true);

    await tick(wrapper, ".add-button");
    await flushPromises();

    const post = findPost(fetchSpy);
    expect(String(post[0])).toBe("/api/v1/administration/user_group/");
    expect(JSON.parse((post[1] as RequestInit).body as string)).toEqual({
      user_list: [8],
      group_list: [2],
      permission_set_list: [5, 6],
      group_leader: true,
    });
    expect(wrapper.find(".add-status").text()).toBe("Added 2 new entries.");
    expect(wrapper.emitted("added")).toHaveLength(1);
    expect(wrapper.find(".selected-count").text()).toBe("0 selected");
    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeDefined();
  });

  test("a preset user is sent as the only user", async () => {
    const fetchSpy = mockFetch({ "/user_group/": { status: 201, body: [] } });
    const wrapper = await mountAdd({ user: 3 });
    await chooseByLabel(wrapper, ".choose-groups", "QA Team");
    await chooseByLabel(wrapper, ".choose-permission-sets", "Read Only");

    await tick(wrapper, ".add-button");
    await flushPromises();

    const post = findPost(fetchSpy);
    expect(JSON.parse((post[1] as RequestInit).body as string)).toMatchObject({ user_list: [3], group_list: [2], permission_set_list: [5] });
  });

  test.each([400, 403])("a %i shows the reason and keeps the choices", async (status) => {
    mockFetch({ "/user_group/": { status, body: { detail: "Only a superuser" } } });
    const wrapper = await mountAdd({ group: 2 });
    await chooseByLabel(wrapper, ".choose-users", "rox");
    await chooseByLabel(wrapper, ".choose-permission-sets", "Read Only");

    await tick(wrapper, ".add-button");
    await flushPromises();

    expect(useErrorStore().message).toBe("Only a superuser");
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(wrapper.find(".selected-count").text()).toBe("1 selected");
    expect(wrapper.emitted("added")).toBeUndefined();
  });

  test("any other error goes to the server error page", async () => {
    mockFetch({ "/user_group/": { status: 500, statusText: "Broken" } });
    const wrapper = await mountAdd({ group: 2 });
    await chooseByLabel(wrapper, ".choose-users", "rox");
    await chooseByLabel(wrapper, ".choose-permission-sets", "Read Only");

    await tick(wrapper, ".add-button");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });

  test("a 403 while loading a list goes to the forbidden page", async () => {
    mockFetch({ "/permission_set/": { status: 403 } });

    await mountAdd({ user: 3 });

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("a failure while loading a list goes to the server error page", async () => {
    mockFetch({ "/group/": { status: 500, statusText: "Broken" } });

    await mountAdd({ user: 3 });

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });
});
