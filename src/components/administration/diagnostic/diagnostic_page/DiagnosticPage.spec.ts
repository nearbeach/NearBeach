import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { DiagnosticPage } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const configuration = {
  storage: {
    active: "local",
    s3: { AWS_ACCESS_KEY_ID: false, AWS_SECRET_ACCESS_KEY: false, AWS_S3_ENDPOINT_URL: false, AWS_STORAGE_BUCKET_NAME: false },
    azure: { AZURE_STORAGE_CONNECTION_STRING: true, AZURE_STORAGE_CONTAINER_NAME: false },
  },
  email: { backend: "django.core.mail.backends.smtp.EmailBackend", settings: { EMAIL_HOST: true, EMAIL_HOST_PASSWORD: false } },
  hosts: { allowed_hosts: ["localhost", "example.com"], csrf_trusted_origins: [] },
  debug: false,
};

function mockFetch(status: number, body: unknown = configuration, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function mountPage() {
  const wrapper = mount(DiagnosticPage, {
    global: {
      plugins: [i18n],
      stubs: { RouterLink: RouterLinkStub, DiagnosticEmailTest: true, DiagnosticUploadTest: true },
    },
  });
  await flushPromises();
  return wrapper;
}

describe("DiagnosticPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the configuration report", async () => {
    const fetchSpy = mockFetch(200);

    const wrapper = await mountPage();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/diagnostic/");
    expect(wrapper.findAll("h1")).toHaveLength(1);
    expect(wrapper.find("#main-title").text()).toBe("Diagnostic Information");
  });

  test("says where documents are stored", async () => {
    mockFetch(200);
    expect((await mountPage()).find(".active-storage").text()).toBe("Documents are stored in: the server's private folder");

    mockFetch(200, { ...configuration, storage: { ...configuration.storage, active: "s3" } });
    expect((await mountPage()).find(".active-storage").text()).toBe("Documents are stored in: S3 / R2 / MinIO");

    mockFetch(200, { ...configuration, storage: { ...configuration.storage, active: "azure" } });
    expect((await mountPage()).find(".active-storage").text()).toContain("Azure Blob Storage");
  });

  test("shows each setting and whether it is filled in", async () => {
    mockFetch(200);

    const wrapper = await mountPage();

    const cells = (selector: string) =>
      wrapper.findAll(`${selector} tbody tr`).map((row) => row.findAll("td").map((cell) => cell.text()));
    expect(cells(".azure-table")).toEqual([["AZURE_STORAGE_CONNECTION_STRING", "Yes"], ["AZURE_STORAGE_CONTAINER_NAME", "No"]]);
    expect(wrapper.findAll(".s3-table tbody tr")).toHaveLength(4);
    expect(cells(".email-table")).toEqual([["EMAIL_HOST", "Yes"], ["EMAIL_HOST_PASSWORD", "No"]]);
    expect(wrapper.find(".email-backend").text()).toContain("smtp.EmailBackend");
  });

  test("filled in and empty settings are marked so they can be styled", async () => {
    mockFetch(200);

    const wrapper = await mountPage();

    expect(wrapper.findAll(".azure-table .is-filled")).toHaveLength(1);
    expect(wrapper.findAll(".azure-table .is-empty")).toHaveLength(1);
  });

  test("lists the allowed hosts and says when there are no trusted origins", async () => {
    mockFetch(200);

    const wrapper = await mountPage();

    expect(wrapper.findAll(".allowed-hosts li").map((item) => item.text())).toEqual(["localhost", "example.com"]);
    expect(wrapper.findAll(".csrf-origins li")).toHaveLength(0);
    expect(wrapper.findAll(".none-set")).toHaveLength(1);
  });

  test("lists trusted origins when there are some", async () => {
    mockFetch(200, { ...configuration, hosts: { allowed_hosts: ["a"], csrf_trusted_origins: ["https://a.example"] } });

    const wrapper = await mountPage();

    expect(wrapper.findAll(".csrf-origins li").map((item) => item.text())).toEqual(["https://a.example"]);
    expect(wrapper.find(".none-set").exists()).toBe(false);
  });

  test("warns when DEBUG is on, and only then", async () => {
    mockFetch(200);
    expect((await mountPage()).find(".debug-warning").exists()).toBe(false);

    mockFetch(200, { ...configuration, debug: true });
    expect((await mountPage()).find(".debug-warning").exists()).toBe(true);
  });

  test("includes the upload and email tests", async () => {
    mockFetch(200);

    const wrapper = await mountPage();

    expect(wrapper.findComponent({ name: "DiagnosticUploadTest" }).exists()).toBe(true);
    expect(wrapper.findComponent({ name: "DiagnosticEmailTest" }).exists()).toBe(true);
  });

  test("a 403 goes to the forbidden page and shows nothing", async () => {
    mockFetch(403);

    const wrapper = await mountPage();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
    expect(wrapper.find(".storage-configuration").exists()).toBe(false);
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, {}, "Broken");

    await mountPage();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
