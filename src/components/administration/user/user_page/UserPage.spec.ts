import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkPasswordInput, WlkSwitch, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { UserPage } from ".";

const { pushMock, routeId } = vi.hoisted(() => ({ pushMock: vi.fn(), routeId: { value: "3" } }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", () => ({ useRoute: () => ({ params: { id: routeId.value } }) }));

const user = {
  id: 3, username: "tm", first_name: "Team", last_name: "Member", email: "tm@example.com",
  is_active: true, is_superuser: false, last_login: "2030-01-01T00:00:00Z",
};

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

async function mountPage() {
  const wrapper = mount(UserPage, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub, UserGroupList: true, AddUserGroup: true } },
  });
  await flushPromises();
  return wrapper;
}

function grantAll() {
  const levels = usePermissionStore().maximumPermissions;
  levels.administration_create_user = 4;
  levels.administration_assign_user_to_group = 4;
}

async function openPasswordModal(wrapper: Awaited<ReturnType<typeof mountPage>>) {
  await wrapper.find(".reset-password-button").trigger("click");
}

function fillPasswords(wrapper: Awaited<ReturnType<typeof mountPage>>, first: string, second: string) {
  const [one, two] = wrapper.findAll(".password-modal").length === 0
    ? []
    : wrapper.findAllComponents(WlkPasswordInput);
  one.vm.$emit("update:modelValue", first);
  two.vm.$emit("update:modelValue", second);
}

describe("UserPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    routeId.value = "3";
    grantAll();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the user into the form", async () => {
    const fetchSpy = mockFetch({ status: 200, body: user });

    const wrapper = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/user/3/");
    expect(wrapper.find("h1").text()).toBe("User Information");
    expect(wrapper.find(".user-heading").text()).toBe("Team Member (tm)");
    const inputs = wrapper.findAllComponents(WlkTextInput).map((input) => input.props("modelValue"));
    expect(inputs).toEqual(["Team", "Member", "tm@example.com"]);
    expect(wrapper.find(".last-login").text()).toContain("Last signed in");
  });

  test("says when the user has never signed in", async () => {
    mockFetch({ status: 200, body: { ...user, last_login: null } });

    const wrapper = await mountPage();

    expect(wrapper.find(".last-login").text()).toBe("Has never signed in");
  });

  test("a user with no name is shown by username", async () => {
    mockFetch({ status: 200, body: { ...user, first_name: "", last_name: "" } });

    const wrapper = await mountPage();

    expect(wrapper.find(".user-heading").text()).toBe("tm (tm)");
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

  test("only a superuser is offered the superuser switch", async () => {
    mockFetch({ status: 200, body: user });
    const ordinary = await mountPage();
    expect(ordinary.findAllComponents(WlkSwitch)).toHaveLength(1);
    expect(ordinary.find(".is-superuser-field").exists()).toBe(false);

    useUserStore().is_superuser = true;
    mockFetch({ status: 200, body: user });
    expect((await mountPage()).findAllComponents(WlkSwitch)).toHaveLength(2);
  });

  test("saving patches the details and says it saved", async () => {
    const fetchSpy = mockFetch({ status: 200, body: user }, { status: 200, body: { ...user, first_name: "Tim" } });
    const wrapper = await mountPage();

    wrapper.findAllComponents(WlkTextInput)[0].vm.$emit("update:modelValue", "Tim");
    await wrapper.vm.$nextTick();
    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    const init = fetchSpy.mock.calls[1][1] as RequestInit;
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({
      first_name: "Tim", last_name: "Member", email: "tm@example.com", is_active: true,
    });
    expect(wrapper.find(".save-status").text()).toBe("Your user has been saved.");
  });

  test("a superuser also sends the superuser flag", async () => {
    useUserStore().is_superuser = true;
    const fetchSpy = mockFetch({ status: 200, body: user }, { status: 200, body: user });
    const wrapper = await mountPage();

    wrapper.findAllComponents(WlkSwitch)[1].vm.$emit("update:modelValue", true);
    await wrapper.vm.$nextTick();
    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(JSON.parse((fetchSpy.mock.calls[1][1] as RequestInit).body as string).is_superuser).toBe(true);
  });

  test("a 400 while saving shows the reason", async () => {
    mockFetch({ status: 200, body: user }, { status: 400, body: { email: ["Enter a valid email address."] } });
    const wrapper = await mountPage();

    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(useErrorStore().message).toBe("Enter a valid email address.");
    expect(useErrorStore().showErrorModal).toBe(true);
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %i while saving goes to %j", async (status, destination) => {
    mockFetch({ status: 200, body: user }, { status });
    const wrapper = await mountPage();

    await wrapper.find(".save-button").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("you can not deactivate or demote yourself - the switches become text", async () => {
    useUserStore().id = 3;
    useUserStore().is_superuser = true;
    mockFetch({ status: 200, body: { ...user, is_superuser: true } });

    const wrapper = await mountPage();

    expect(wrapper.findAllComponents(WlkSwitch)).toHaveLength(0);
    expect(wrapper.find(".is-active-field").text()).toBe("Active: Yes");
    expect(wrapper.find(".is-superuser-field").text()).toBe("Superuser: Yes");
  });

  test("when the user can not edit, the switches are text too", async () => {
    usePermissionStore().maximumPermissions.administration_create_user = 1;
    mockFetch({ status: 200, body: { ...user, is_active: false } });

    const wrapper = await mountPage();

    expect(wrapper.findAllComponents(WlkSwitch)).toHaveLength(0);
    expect(wrapper.find(".is-active-field").text()).toBe("Active: No");
  });

  test("someone who can only view gets a read-only form with no buttons", async () => {
    const levels = usePermissionStore().maximumPermissions;
    levels.administration_create_user = 1;
    levels.administration_assign_user_to_group = 0;
    mockFetch({ status: 200, body: user });

    const wrapper = await mountPage();

    expect(wrapper.find(".save-button").exists()).toBe(false);
    expect(wrapper.find(".reset-password-button").exists()).toBe(false);
    expect(wrapper.findAllComponents(WlkTextInput).every((input) => input.props("disabled"))).toBe(true);
    expect(wrapper.findComponent({ name: "AddUserGroup" }).exists()).toBe(false);
  });

  test("a superuser can only be changed by a superuser", async () => {
    mockFetch({ status: 200, body: { ...user, is_superuser: true } });

    const wrapper = await mountPage();

    expect(wrapper.find(".superuser-note").exists()).toBe(true);
    expect(wrapper.find(".save-button").exists()).toBe(false);
    expect(wrapper.find(".reset-password-button").exists()).toBe(false);
  });

  test("a superuser can change another superuser", async () => {
    useUserStore().is_superuser = true;
    mockFetch({ status: 200, body: { ...user, is_superuser: true } });

    const wrapper = await mountPage();

    expect(wrapper.find(".superuser-note").exists()).toBe(false);
    expect(wrapper.find(".save-button").exists()).toBe(true);
  });

  test("shows their groups and lets people be added", async () => {
    mockFetch({ status: 200, body: user });

    const wrapper = await mountPage();

    expect(wrapper.findComponent({ name: "UserGroupList" }).props("filter")).toEqual({ user: 3 });
    expect(wrapper.findComponent({ name: "AddUserGroup" }).props("preset")).toEqual({ user: 3 });
  });

  test("reset password opens a dialog", async () => {
    mockFetch({ status: 200, body: user });
    const wrapper = await mountPage();
    expect(wrapper.find(".password-modal").exists()).toBe(false);

    await openPasswordModal(wrapper);

    expect(wrapper.find(".password-modal").exists()).toBe(true);
    expect(wrapper.find(".password-modal").classes()).toContain("open");
  });

  test("the reset button needs matching passwords of 8 or more characters", async () => {
    mockFetch({ status: 200, body: user });
    const wrapper = await mountPage();
    await openPasswordModal(wrapper);
    const confirm = wrapper.find(".confirm-password");
    expect(confirm.attributes("disabled")).toBeDefined();

    fillPasswords(wrapper, "short", "short");
    await wrapper.vm.$nextTick();
    expect(confirm.attributes("disabled")).toBeDefined();

    fillPasswords(wrapper, "Long-enough-1!", "Different-1234!");
    await wrapper.vm.$nextTick();
    expect(confirm.attributes("disabled")).toBeDefined();
    expect(wrapper.find(".password-mismatch").exists()).toBe(true);

    fillPasswords(wrapper, "Long-enough-1!", "Long-enough-1!");
    await wrapper.vm.$nextTick();
    expect(confirm.attributes("disabled")).toBeUndefined();
  });

  test("resetting posts the password, closes the dialog and says it was reset", async () => {
    const fetchSpy = mockFetch({ status: 200, body: user }, { status: 204 });
    const wrapper = await mountPage();
    await openPasswordModal(wrapper);
    fillPasswords(wrapper, "Long-enough-1!", "Long-enough-1!");
    await wrapper.vm.$nextTick();

    await wrapper.find(".confirm-password").trigger("click");
    await flushPromises();

    const init = fetchSpy.mock.calls[1][1] as RequestInit;
    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/administration/user/3/password/");
    expect([init.method, JSON.parse(init.body as string)]).toEqual(["POST", { password: "Long-enough-1!" }]);
    expect(wrapper.find(".password-modal").exists()).toBe(false);
    expect(wrapper.find(".save-status").text()).toBe("The password has been reset.");
  });

  test("a rejected password keeps the dialog open and shows why", async () => {
    mockFetch({ status: 200, body: user }, { status: 400, body: { password: ["This password is too common."] } });
    const wrapper = await mountPage();
    await openPasswordModal(wrapper);
    fillPasswords(wrapper, "Password1234!", "Password1234!");
    await wrapper.vm.$nextTick();

    await wrapper.find(".confirm-password").trigger("click");
    await flushPromises();

    expect(wrapper.find(".password-modal").exists()).toBe(true);
    expect(useErrorStore().message).toBe("This password is too common.");
  });

  test.each([
    [403, { name: "forbidden" }],
    [404, { name: "not-found" }],
    [500, { name: "server-error" }],
  ])("a %i while resetting goes to %j", async (status, destination) => {
    mockFetch({ status: 200, body: user }, { status });
    const wrapper = await mountPage();
    await openPasswordModal(wrapper);
    fillPasswords(wrapper, "Long-enough-1!", "Long-enough-1!");
    await wrapper.vm.$nextTick();

    await wrapper.find(".confirm-password").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test("cancelling the dialog forgets what was typed", async () => {
    mockFetch({ status: 200, body: user });
    const wrapper = await mountPage();
    await openPasswordModal(wrapper);
    fillPasswords(wrapper, "Long-enough-1!", "Long-enough-1!");

    await wrapper.find(".cancel-password").trigger("click");
    await openPasswordModal(wrapper);

    expect(wrapper.findAllComponents(WlkPasswordInput).map((input) => input.props("modelValue"))).toEqual(["", ""]);
  });
});
