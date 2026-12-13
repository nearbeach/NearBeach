import { afterEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { WlkButton, WlkPasswordInput, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import ProfileTwoFactor from "./ProfileTwoFactor.vue";

type Reply = { status: number; body?: unknown; statusText?: string };

// Answers each call in order
function mockReplies(...replies: Reply[]) {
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

const OFF = { status: 200, body: { methods: [], email: "a@example.com", recovery_codes_remaining: 0 } };
const TOTP_ON = { status: 200, body: { methods: ["totp"], email: "a@example.com", recovery_codes_remaining: 0 } };

async function mountPanel() {
  const wrapper = mount(ProfileTwoFactor, { global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

function button(wrapper: Awaited<ReturnType<typeof mountPanel>>, text: string) {
  const found = wrapper.findAllComponents(WlkButton).find((b) => b.text().includes(text));
  if (!found) throw new Error(`no button "${text}"`);
  return found;
}

describe("ProfileTwoFactor", () => {
  afterEach(() => vi.restoreAllMocks());

  test("loads the status and offers set-up for both methods", async () => {
    const spy = mockReplies(OFF);

    const wrapper = await mountPanel();

    expect(spy.mock.calls[0][0]).toBe("/api/v1/profile/two_factor/");
    expect(wrapper.findAllComponents(WlkButton).filter((b) => b.text() === "Set up")).toHaveLength(2);
  });

  test("authenticator set-up shows the QR code and key, then confirms with the typed code", async () => {
    const spy = mockReplies(
      OFF,
      { status: 201, body: { qr_code: "data:image/svg+xml;base64,AAA", secret: "ABCDEF" } },
      TOTP_ON,
    );
    const wrapper = await mountPanel();

    await button(wrapper, "Set up").trigger("click");
    await flushPromises();

    expect(wrapper.find("img").attributes("src")).toBe("data:image/svg+xml;base64,AAA");
    expect(wrapper.find("code").text()).toBe("ABCDEF");

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "123456");
    await wrapper.vm.$nextTick();
    await button(wrapper, "Confirm").trigger("click");
    await flushPromises();

    const confirm = spy.mock.calls[2];
    expect(confirm[0]).toBe("/api/v1/profile/two_factor/totp_confirm/");
    expect(JSON.parse((confirm[1] as RequestInit).body as string)).toEqual({ code: "123456" });
    expect(wrapper.find('[role="status"]').text()).toBe("Authenticator app switched on.");
    expect(wrapper.find("img").exists()).toBe(false);
  });

  test("a wrong confirmation code shows the error", async () => {
    mockReplies(OFF, { status: 201, body: { qr_code: "x", secret: "S" } }, { status: 400, body: { code: ["That code is not correct."] } });
    const wrapper = await mountPanel();
    await button(wrapper, "Set up").trigger("click");
    await flushPromises();
    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "000000");
    await wrapper.vm.$nextTick();

    await button(wrapper, "Confirm").trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("That code is not correct.");
  });

  test("email set-up tells the user where the code went", async () => {
    mockReplies(OFF, { status: 201 });
    const wrapper = await mountPanel();

    await wrapper.findAllComponents(WlkButton).filter((b) => b.text() === "Set up")[1].trigger("click");
    await flushPromises();

    expect(wrapper.text()).toContain("We have emailed a code to a@example.com.");
  });

  test("disabling needs the password and sends the method", async () => {
    const spy = mockReplies(TOTP_ON, OFF);
    const wrapper = await mountPanel();
    expect(button(wrapper, "Switch off authenticator app").attributes("disabled")).toBeDefined();

    wrapper.findComponent(WlkPasswordInput).vm.$emit("update:modelValue", "secret");
    await wrapper.vm.$nextTick();
    await button(wrapper, "Switch off authenticator app").trigger("click");
    await flushPromises();

    expect(JSON.parse((spy.mock.calls[1][1] as RequestInit).body as string)).toEqual({
      method: "totp",
      current_password: "secret",
    });
    expect(wrapper.find('[role="status"]').text()).toBe("Two-factor method switched off.");
  });

  test("new recovery codes are listed once", async () => {
    mockReplies(TOTP_ON, { status: 201, body: { codes: ["aaaa1111", "bbbb2222"] } }, TOTP_ON);
    const wrapper = await mountPanel();
    wrapper.findComponent(WlkPasswordInput).vm.$emit("update:modelValue", "secret");
    await wrapper.vm.$nextTick();

    await button(wrapper, "Make new recovery codes").trigger("click");
    await flushPromises();

    const codes = wrapper.findAll(".profile-two-factor--codes code").map((c) => c.text());
    expect(codes).toEqual(["aaaa1111", "bbbb2222"]);
  });

  test("a failed status load shows the error", async () => {
    mockReplies({ status: 500, statusText: "Server Error" });

    const wrapper = await mountPanel();

    expect(wrapper.find('[role="alert"]').text()).toBe("Server Error");
  });
});
