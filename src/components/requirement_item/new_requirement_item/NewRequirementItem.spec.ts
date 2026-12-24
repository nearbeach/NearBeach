import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkSelect, WlkTextInput } from "whelk-ui";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useObjectMetaDataStore } from "@/stores/object_meta_data/object_meta_data.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import i18n from "@/i18n.ts";
import { NewRequirementItem } from "./index.ts";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));
vi.mock("vue-router", async (importOriginal) => ({
  ...(await importOriginal<typeof import("vue-router")>()),
  useRoute: () => ({ meta: { destination: "requirement_item" }, params: { id: "5" } }),
}));

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountForm(permission = 3) {
  const permissions = usePermissionStore();
  permissions.maximumPermissions.requirement = permission;
  const meta = useObjectMetaDataStore();
  vi.spyOn(meta, "updateObjectStatus").mockImplementation(() => undefined);
  vi.spyOn(meta, "updateObjectTypes").mockImplementation(() => undefined);
  return mount(NewRequirementItem, {
    props: { parentId: "5" },
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
}

// Fills the title, status and type, and marks each valid
function fillForm(wrapper: ReturnType<typeof mountForm>) {
  const title = wrapper.findComponent(WlkTextInput);
  const [status, type] = wrapper.findAllComponents(WlkSelect);
  title.vm.$emit("update:modelValue", "A new item");
  status.vm.$emit("update:modelValue", "2");
  type.vm.$emit("update:modelValue", "3");
  for (const input of [title, status, type]) {
    input.vm.$emit("change", { isValid: true });
  }
}

function createButton(wrapper: ReturnType<typeof mountForm>) {
  return wrapper.findAllComponents(WlkButton).find((b) => b.text().includes("Create"));
}

describe("NewRequirementItem", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("loads the status and type options for requirement items", () => {
    mountForm();
    const meta = useObjectMetaDataStore();

    expect(meta.updateObjectStatus).toHaveBeenCalledWith("requirement_item");
    expect(meta.updateObjectTypes).toHaveBeenCalledWith("requirement_item");
  });

  test("a user without enough permission is sent to the forbidden page", async () => {
    mountForm(1);
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("a user with permission stays on the page", async () => {
    mountForm(3);
    await flushPromises();

    expect(pushMock).not.toHaveBeenCalled();
  });

  test("the create button is disabled until every field is valid", async () => {
    const wrapper = mountForm();
    expect(createButton(wrapper)?.attributes("disabled")).toBeDefined();

    fillForm(wrapper);
    await wrapper.vm.$nextTick();

    expect(createButton(wrapper)?.attributes("disabled")).toBeUndefined();
  });

  test("creating posts the item and navigates to it", async () => {
    const fetchSpy = mockFetch(201, { id: 77 });
    const wrapper = mountForm();
    fillForm(wrapper);
    await wrapper.vm.$nextTick();

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/requirement/5/requirement_item/");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ title: "A new item", status: "2", type: "3" });
    expect(pushMock).toHaveBeenCalledWith("/requirement/5/requirement_item/77/");
  });

  test("a 400 shows the validation errors and stays on the page", async () => {
    mockFetch(400, { title: ["Too short"], status: ["Required"] });
    const errorStore = useErrorStore();
    const wrapper = mountForm();
    fillForm(wrapper);
    await wrapper.vm.$nextTick();

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("Too short || Required");
    expect(errorStore.showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 redirects to the forbidden page", async () => {
    mockFetch(403);
    const wrapper = mountForm();
    fillForm(wrapper);
    await wrapper.vm.$nextTick();

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("another failure goes to the server error page", async () => {
    mockFetch(500, {}, "Server error");
    const errorStore = useErrorStore();
    const wrapper = mountForm();
    fillForm(wrapper);
    await wrapper.vm.$nextTick();

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("Server error");
    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
  });
});
