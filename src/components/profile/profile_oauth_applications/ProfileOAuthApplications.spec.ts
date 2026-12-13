import { afterEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { WlkButton, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import ProfileOAuthApplications from "./ProfileOAuthApplications.vue";

type Reply = { status: number; body?: unknown; statusText?: string };

function mockReplies(...replies: Reply[]) {
  const spy = vi.spyOn(globalThis, "fetch");
  for (const reply of replies) {
    spy.mockResolvedValueOnce({
      status: reply.status,
      statusText: reply.statusText ?? "",
      json: () => (reply.status === 204 ? Promise.reject(new Error("no body")) : Promise.resolve(reply.body ?? {})),
    } as Response);
  }
  return spy;
}

const APP = {
  id: 7,
  name: "Reporting",
  client_id: "cid",
  client_type: "confidential",
  authorization_grant_type: "authorization-code",
  redirect_uris: "https://example.com/cb",
};

async function mountPanel() {
  const wrapper = mount(ProfileOAuthApplications, { global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

function button(wrapper: Awaited<ReturnType<typeof mountPanel>>, text: string) {
  const found = wrapper.findAllComponents(WlkButton).find((b) => b.text().includes(text));
  if (!found) throw new Error(`no button "${text}"`);
  return found;
}

describe("ProfileOAuthApplications", () => {
  afterEach(() => vi.restoreAllMocks());

  test("shows an empty message when there are no applications", async () => {
    mockReplies({ status: 200, body: [] });

    const wrapper = await mountPanel();

    expect(wrapper.text()).toContain("You have no OAuth applications.");
  });

  test("lists applications with their client id but never a secret", async () => {
    mockReplies({ status: 200, body: [APP] });

    const wrapper = await mountPanel();

    expect(wrapper.text()).toContain("Reporting");
    expect(wrapper.text()).toContain("cid");
    expect(wrapper.text()).not.toContain("secret:");
  });

  test("create is disabled until a name and redirect URI are given", async () => {
    mockReplies({ status: 200, body: [] });
    const wrapper = await mountPanel();
    expect(button(wrapper, "Create application").attributes("disabled")).toBeDefined();

    const [name, redirect] = wrapper.findAllComponents(WlkTextInput);
    name.vm.$emit("update:modelValue", "Bot");
    redirect.vm.$emit("update:modelValue", "https://example.com/cb");
    await wrapper.vm.$nextTick();

    expect(button(wrapper, "Create application").attributes("disabled")).toBeUndefined();
  });

  test("creating shows the secret once, then the list refreshes", async () => {
    const spy = mockReplies(
      { status: 200, body: [] },
      { status: 201, body: { ...APP, client_secret: "TOPSECRET" } },
      { status: 200, body: [APP] },
    );
    const wrapper = await mountPanel();
    const [name, redirect] = wrapper.findAllComponents(WlkTextInput);
    name.vm.$emit("update:modelValue", "Reporting");
    redirect.vm.$emit("update:modelValue", "https://example.com/cb");
    await wrapper.vm.$nextTick();

    await button(wrapper, "Create application").trigger("click");
    await flushPromises();

    expect(JSON.parse((spy.mock.calls[1][1] as RequestInit).body as string)).toMatchObject({
      name: "Reporting",
      authorization_grant_type: "authorization-code",
      client_type: "confidential",
    });
    expect(wrapper.find(".profile-oauth--secret").text()).toContain("TOPSECRET");

    await button(wrapper, "I have copied it").trigger("click");
    expect(wrapper.find(".profile-oauth--secret").exists()).toBe(false);
  });

  test("a rejected create shows the message", async () => {
    mockReplies({ status: 200, body: [] }, { status: 400, body: { redirect_uris: ["A redirect URI is required."] } });
    const wrapper = await mountPanel();
    const [name, redirect] = wrapper.findAllComponents(WlkTextInput);
    name.vm.$emit("update:modelValue", "Bot");
    redirect.vm.$emit("update:modelValue", "x");
    await wrapper.vm.$nextTick();

    await button(wrapper, "Create application").trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("A redirect URI is required.");
  });

  test("regenerate shows the new secret", async () => {
    const spy = mockReplies({ status: 200, body: [APP] }, { status: 200, body: { client_secret: "NEWSECRET" } });
    const wrapper = await mountPanel();

    await button(wrapper, "New secret").trigger("click");
    await flushPromises();

    expect(spy.mock.calls[1][0]).toBe("/api/v1/profile/oauth_applications/7/regenerate_secret/");
    expect(wrapper.find(".profile-oauth--secret").text()).toContain("NEWSECRET");
  });

  test("public applications have no regenerate button", async () => {
    mockReplies({ status: 200, body: [{ ...APP, client_type: "public" }] });

    const wrapper = await mountPanel();

    expect(wrapper.findAllComponents(WlkButton).some((b) => b.text().includes("New secret"))).toBe(false);
  });

  test("delete removes the application and reloads", async () => {
    const spy = mockReplies({ status: 200, body: [APP] }, { status: 204 }, { status: 200, body: [] });
    const wrapper = await mountPanel();

    await button(wrapper, "Delete").trigger("click");
    await flushPromises();

    expect((spy.mock.calls[1][1] as RequestInit).method).toBe("DELETE");
    expect(wrapper.find('[role="status"]').text()).toBe("Reporting has been deleted.");
    expect(wrapper.text()).toContain("You have no OAuth applications.");
  });
});
