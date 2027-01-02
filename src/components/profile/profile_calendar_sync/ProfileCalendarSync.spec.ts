import { afterEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { WlkButton } from "whelk-ui";
import i18n from "@/i18n.ts";
import { ProfileCalendarSync } from "./index.ts";

const { navigateMock } = vi.hoisted(() => ({ navigateMock: vi.fn() }));
vi.mock("./navigateTo.ts", () => ({ navigateTo: navigateMock }));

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

function syncStatus(overrides: Record<string, unknown> = {}) {
  return {
    method: "off",
    email: "a@example.com",
    providers: {
      google: { configured: true, connected: false, account_email: "", needs_reconnect: false },
      microsoft: { configured: false, connected: false, account_email: "", needs_reconnect: false },
    },
    failed_count: 0,
    pending_count: 0,
    ...overrides,
  };
}

async function mountPanel() {
  const wrapper = mount(ProfileCalendarSync, { global: { plugins: [i18n] } });
  await flushPromises();
  return wrapper;
}

function radio(wrapper: Awaited<ReturnType<typeof mountPanel>>, value: string) {
  return wrapper.find(`input[type="radio"][value="${value}"]`);
}

function button(wrapper: Awaited<ReturnType<typeof mountPanel>>, text: string) {
  const found = wrapper.findAllComponents(WlkButton).find((b) => b.text() === text);
  if (!found) throw new Error(`no button "${text}"`);
  return found;
}

describe("ProfileCalendarSync", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.history.replaceState(null, "", "/");
  });

  test("loads the current method and only enables what the user can pick", async () => {
    const spy = mockReplies({ status: 200, body: syncStatus() });

    const wrapper = await mountPanel();

    expect(spy.mock.calls[0][0]).toBe("/api/v1/profile/calendar_sync/");
    expect((radio(wrapper, "off").element as HTMLInputElement).checked).toBe(true);
    expect(radio(wrapper, "ics").attributes("disabled")).toBeUndefined();
    expect(radio(wrapper, "google").attributes("disabled")).toBeDefined();
    expect(radio(wrapper, "microsoft").attributes("disabled")).toBeDefined();
    expect(wrapper.text()).toContain("Not set up on this NearBeach server");
    expect(button(wrapper, "Save").attributes("disabled")).toBeDefined();
  });

  test("ics is not offered without an email address", async () => {
    mockReplies({ status: 200, body: syncStatus({ email: "" }) });

    const wrapper = await mountPanel();

    expect(radio(wrapper, "ics").attributes("disabled")).toBeDefined();
  });

  test("choosing ics and saving sends the method", async () => {
    const spy = mockReplies(
      { status: 200, body: syncStatus() },
      { status: 200, body: syncStatus({ method: "ics" }) },
    );
    const wrapper = await mountPanel();

    await radio(wrapper, "ics").setValue(true);
    await button(wrapper, "Save").trigger("click");
    await flushPromises();

    expect(spy.mock.calls[1][0]).toBe("/api/v1/profile/calendar_sync/");
    expect(spy.mock.calls[1][1]?.method).toBe("PATCH");
    expect(JSON.parse(String(spy.mock.calls[1][1]?.body))).toEqual({ method: "ics" });
    expect(wrapper.text()).toContain("Calendar sync saved");
  });

  test("a 400 on save shows the server's message", async () => {
    mockReplies(
      { status: 200, body: syncStatus() },
      { status: 400, body: { method: ["Connect your calendar account first."] } },
    );
    const wrapper = await mountPanel();

    await radio(wrapper, "ics").setValue(true);
    await button(wrapper, "Save").trigger("click");
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("Connect your calendar account first.");
  });

  test("connect navigates to the server, which redirects on to the provider", async () => {
    mockReplies({ status: 200, body: syncStatus() });
    const wrapper = await mountPanel();

    await button(wrapper, "Connect").trigger("click");

    expect(navigateMock).toHaveBeenCalledWith("/api/v1/profile/calendar_sync/google/connect/");
  });

  test("a connected account shows its email and can be disconnected", async () => {
    const connected = syncStatus({
      method: "google",
      providers: {
        google: { configured: true, connected: true, account_email: "me@gmail.test", needs_reconnect: false },
        microsoft: { configured: false, connected: false, account_email: "", needs_reconnect: false },
      },
    });
    const spy = mockReplies({ status: 200, body: connected }, { status: 200, body: syncStatus() });
    const wrapper = await mountPanel();

    expect(wrapper.text()).toContain("Connected as me@gmail.test");
    expect(radio(wrapper, "google").attributes("disabled")).toBeUndefined();

    await button(wrapper, "Disconnect").trigger("click");
    await flushPromises();

    expect(spy.mock.calls[1][0]).toBe("/api/v1/profile/calendar_sync/google/");
    expect(spy.mock.calls[1][1]?.method).toBe("DELETE");
    expect(wrapper.text()).toContain("Calendar account disconnected");
  });

  test("a refused token asks the user to reconnect", async () => {
    mockReplies({
      status: 200,
      body: syncStatus({
        method: "google",
        providers: {
          google: { configured: true, connected: true, account_email: "me@gmail.test", needs_reconnect: true },
          microsoft: { configured: false, connected: false, account_email: "", needs_reconnect: false },
        },
      }),
    });

    const wrapper = await mountPanel();

    expect(wrapper.text()).toContain("NearBeach can no longer reach this calendar");
    expect(button(wrapper, "Reconnect").exists()).toBe(true);
  });

  test("failed pushes can be retried", async () => {
    const spy = mockReplies(
      { status: 200, body: syncStatus({ method: "ics", failed_count: 2 }) },
      { status: 200, body: syncStatus({ method: "ics" }) },
    );
    const wrapper = await mountPanel();
    expect(wrapper.text()).toContain("2 event(s) could not be copied");

    await button(wrapper, "Try again").trigger("click");
    await flushPromises();

    expect(spy.mock.calls[1][0]).toBe("/api/v1/profile/calendar_sync/retry/");
    expect(spy.mock.calls[1][1]?.method).toBe("POST");
    expect(wrapper.text()).not.toContain("could not be copied");
  });

  test("the result of the provider redirect is shown and removed from the address", async () => {
    window.history.replaceState(null, "", "/profile?calendar_error=provider_denied");
    mockReplies({ status: 200, body: syncStatus() });

    const wrapper = await mountPanel();

    expect(wrapper.text()).toContain("access was declined");
    expect(window.location.search).toBe("");
  });

  test("an unknown redirect error falls back to a generic message", async () => {
    window.history.replaceState(null, "", "/profile?calendar_error=something_new");
    mockReplies({ status: 200, body: syncStatus() });

    const wrapper = await mountPanel();

    expect(wrapper.text()).toContain("The calendar account could not be connected.");
  });

  test("a failed load shows the status text", async () => {
    mockReplies({ status: 500, statusText: "Server Error" });

    const wrapper = await mountPanel();

    expect(wrapper.find('[role="alert"]').text()).toBe("Server Error");
    expect(wrapper.find("fieldset").exists()).toBe(false);
  });
});
