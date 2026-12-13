import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { DiagnosticUploadTest } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const passed = {
  ok: true,
  steps: [
    { name: "upload", ok: true, detail: "" },
    { name: "download", ok: true, detail: "" },
    { name: "compare", ok: true, detail: "" },
    { name: "clean_up", ok: true, detail: "" },
  ],
};

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function runTest() {
  const wrapper = mount(DiagnosticUploadTest, { global: { plugins: [i18n] } });
  await wrapper.find(".run-upload-test").trigger("click");
  await flushPromises();
  return wrapper;
}

describe("DiagnosticUploadTest", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("starts with the instructions and a run button, and no result", () => {
    const wrapper = mount(DiagnosticUploadTest, { global: { plugins: [i18n] } });

    expect(wrapper.find("h2").text()).toBe("File storage test");
    expect(wrapper.find(".run-upload-test").text()).toBe("Run test");
    expect(wrapper.find(".upload-result").exists()).toBe(false);
  });

  test("posts to the upload test endpoint with no file - the server makes it", async () => {
    const fetchSpy = mockFetch(200, passed);

    await runTest();

    const init = fetchSpy.mock.calls[0][1] as RequestInit;
    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/diagnostic/upload_test/");
    expect(init.method).toBe("POST");
    expect(init.body).toBeUndefined();
  });

  test("a pass lists every step as OK", async () => {
    mockFetch(200, passed);

    const wrapper = await runTest();

    expect(wrapper.find(".upload-passed").text()).toBe("The file storage works.");
    expect(wrapper.findAll(".upload-step")).toHaveLength(4);
    expect(wrapper.findAll(".step-ok")).toHaveLength(4);
    expect(wrapper.findAll(".upload-step").map((step) => step.find("strong").text())).toEqual([
      "Upload:", "Download:", "Compare:", "Clean up:",
    ]);
    expect(wrapper.find(".run-upload-test").text()).toBe("Run again");
  });

  test("a failed step shows what the storage said", async () => {
    mockFetch(200, {
      ok: false,
      steps: [
        { name: "upload", ok: false, detail: "Access Denied for bucket" },
        { name: "clean_up", ok: true, detail: "" },
      ],
    });

    const wrapper = await runTest();

    expect(wrapper.find(".upload-failed").exists()).toBe(true);
    expect(wrapper.find(".upload-passed").exists()).toBe(false);
    expect(wrapper.find(".step-failed").text()).toContain("Failed");
    expect(wrapper.find(".step-detail").text()).toBe("Access Denied for bucket");
  });

  test("a step with no detail shows none", async () => {
    mockFetch(200, passed);

    const wrapper = await runTest();

    expect(wrapper.find(".step-detail").exists()).toBe(false);
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await runTest();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("a failure to run the test is shown on the page", async () => {
    mockFetch(500, {}, "Broken");

    const wrapper = await runTest();

    expect(wrapper.find(".upload-error").text()).toContain("Broken");
    expect(wrapper.find(".upload-result").exists()).toBe(false);
  });

  test("running again replaces the old result", async () => {
    mockFetch(200, { ok: false, steps: [{ name: "upload", ok: false, detail: "Nope" }] });
    const wrapper = await runTest();
    expect(wrapper.find(".upload-failed").exists()).toBe(true);

    mockFetch(200, passed);
    await wrapper.find(".run-upload-test").trigger("click");
    await flushPromises();

    expect(wrapper.find(".upload-failed").exists()).toBe(false);
    expect(wrapper.find(".upload-passed").exists()).toBe(true);
  });
});
