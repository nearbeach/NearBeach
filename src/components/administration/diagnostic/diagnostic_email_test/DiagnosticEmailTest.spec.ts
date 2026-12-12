import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { DiagnosticEmailTest } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function sendEmail() {
  const wrapper = mount(DiagnosticEmailTest, { global: { plugins: [i18n] } });
  await wrapper.find(".send-email").trigger("click");
  await flushPromises();
  return wrapper;
}

describe("DiagnosticEmailTest", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("starts with the instructions and a send button, and says nothing yet", () => {
    const wrapper = mount(DiagnosticEmailTest, { global: { plugins: [i18n] } });

    expect(wrapper.find("h2").text()).toBe("Email test");
    expect(wrapper.findAll("li")).toHaveLength(3);
    expect(wrapper.find(".send-email").text()).toBe("Send email");
    expect(wrapper.find(".email-sent").exists()).toBe(false);
    expect(wrapper.find(".email-failed").exists()).toBe(false);
  });

  test("posts to the email test endpoint", async () => {
    const fetchSpy = mockFetch(200, { detail: "me@example.com" });

    await sendEmail();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/diagnostic/email_test/");
    expect((fetchSpy.mock.calls[0][1] as RequestInit).method).toBe("POST");
  });

  test("success says where it was sent, and the button offers to send again", async () => {
    mockFetch(200, { detail: "me@example.com" });

    const wrapper = await sendEmail();

    expect(wrapper.find(".email-sent").text()).toContain("me@example.com");
    expect(wrapper.find(".send-email").text()).toBe("Send again");
  });

  test.each([
    [400, { detail: "Your account has no email address." }, "Your account has no email address."],
    [502, { detail: "Could not send the email: Connection refused" }, "Connection refused"],
  ])("a %i shows the reason on the page and stays", async (status, body, expected) => {
    mockFetch(status, body);

    const wrapper = await sendEmail();

    expect(wrapper.find(".email-failed").text()).toContain(expected);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await sendEmail();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error is shown on the page too", async () => {
    mockFetch(500, {}, "Broken");

    const wrapper = await sendEmail();

    expect(wrapper.find(".email-failed").text()).toContain("Broken");
  });

  test("a failure then a success clears the failure", async () => {
    mockFetch(502, { detail: "Nope" });
    const wrapper = await sendEmail();
    expect(wrapper.find(".email-failed").exists()).toBe(true);

    mockFetch(200, { detail: "me@example.com" });
    await wrapper.find(".send-email").trigger("click");
    await flushPromises();

    expect(wrapper.find(".email-failed").exists()).toBe(false);
    expect(wrapper.find(".email-sent").exists()).toBe(true);
  });
});
