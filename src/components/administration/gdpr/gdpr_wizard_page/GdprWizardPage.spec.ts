import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { GdprWizardPage } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const none = { project: [], requirement: [], requirement_item: [], task: [] };
const preview = {
  type: "customer",
  id: 1,
  user_action_required: {
    ...none,
    project: [{ id: 10, title: "Call Jane", status: "New", parent_id: null }],
    task: [{ id: 11, title: "Mail Jane", status: "New", parent_id: null }],
  },
  data_to_be_deleted: { ...none },
  will_also_delete: [{ label: "Customer Assignments", count: 2 }],
};
const searchResults = [{ value: 1, label: "Jane Doe - jane@example.com - Acme" }];

type Reply = { status: number; body?: unknown; statusText?: string };

// Answers by url, so the order does not matter. Later keys win.
function mockApi(overrides: Record<string, Reply> = {}) {
  return vi.spyOn(globalThis, "fetch").mockImplementation((input: RequestInfo | URL) => {
    const url = String(input);
    const key = Object.keys(overrides).find((candidate) => url.includes(candidate));
    const reply: Reply = key !== undefined
      ? overrides[key]
      : url.includes("/search/") ? { status: 200, body: searchResults }
      : url.includes("/preview/") ? { status: 200, body: preview }
      : { status: 200, body: { overwritten: 2, files_deleted: 3, files_failed: 0 } };

    return Promise.resolve({
      status: reply.status,
      statusText: reply.statusText ?? "",
      json: () => Promise.resolve(reply.body ?? {}),
    } as Response);
  });
}

async function mountPage() {
  const wrapper = mount(GdprWizardPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });
  await flushPromises();
  return wrapper;
}

const next = async (wrapper: Awaited<ReturnType<typeof mountPage>>) => {
  await wrapper.find(".next-step").trigger("click");
  await flushPromises();
};

async function chooseCustomer(wrapper: Awaited<ReturnType<typeof mountPage>>) {
  await wrapper.find("input[type=radio][value=customer]").setValue(true);
  await next(wrapper);
  await wrapper.find("input[name=gdpr-result]").setValue(true);
}

async function reachConfirm(wrapper: Awaited<ReturnType<typeof mountPage>>) {
  await chooseCustomer(wrapper);
  await next(wrapper); // to review
  await next(wrapper); // to confirm
}

const phrase = async (wrapper: Awaited<ReturnType<typeof mountPage>>, text: string) => {
  wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", text);
  await wrapper.vm.$nextTick();
};

describe("GdprWizardPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("starts on the first step, with one main title and no way back", async () => {
    mockApi();

    const wrapper = await mountPage();

    expect(wrapper.findAll("h1")).toHaveLength(1);
    expect(wrapper.find("#main-title").text()).toBe("GDPR Wizard");
    expect(wrapper.find(".gdpr-type-step").exists()).toBe(true);
    expect(wrapper.find(".previous-step").exists()).toBe(false);
  });

  test("Next waits for a kind to be chosen", async () => {
    mockApi();
    const wrapper = await mountPage();
    expect(wrapper.find(".next-step").attributes("disabled")).toBeDefined();

    await wrapper.find("input[type=radio][value=user]").setValue(true);

    expect(wrapper.find(".next-step").attributes("disabled")).toBeUndefined();
  });

  test("the second step searches for the chosen kind and waits for one to be picked", async () => {
    const spy = mockApi();
    const wrapper = await mountPage();

    await wrapper.find("input[type=radio][value=customer]").setValue(true);
    await next(wrapper);

    expect(wrapper.find(".gdpr-search-step").exists()).toBe(true);
    expect(String(spy.mock.calls[0][0])).toContain("/search/?type=customer");
    expect(wrapper.find(".next-step").attributes("disabled")).toBeDefined();

    await wrapper.find("input[name=gdpr-result]").setValue(true);
    expect(wrapper.find(".next-step").attributes("disabled")).toBeUndefined();
  });

  test("Next from the search loads the preview and shows the review with everything offered ticked", async () => {
    const spy = mockApi();
    const wrapper = await mountPage();
    await chooseCustomer(wrapper);

    await next(wrapper);

    expect(String(spy.mock.calls.at(-1)?.[0])).toBe("/api/v1/administration/gdpr/preview/?type=customer&id=1");
    expect(wrapper.find(".gdpr-review-step").exists()).toBe(true);
    const ticks = wrapper.findAll<HTMLInputElement>(".action-item input").map((box) => box.element.checked);
    expect(ticks).toEqual([true, true]);
  });

  test("Previous goes back a step and keeps what was chosen", async () => {
    mockApi();
    const wrapper = await mountPage();
    await chooseCustomer(wrapper);
    await next(wrapper);

    await wrapper.find(".previous-step").trigger("click");
    await flushPromises();

    expect(wrapper.find(".gdpr-search-step").exists()).toBe(true);
    expect(wrapper.find<HTMLInputElement>("input[name=gdpr-result]").element.checked).toBe(true);
  });

  test("changing the kind of thing forgets the one that was picked", async () => {
    mockApi();
    const wrapper = await mountPage();
    await chooseCustomer(wrapper);
    await wrapper.find(".previous-step").trigger("click");

    await wrapper.find("input[type=radio][value=user]").setValue(true);
    await next(wrapper);
    await flushPromises();

    expect(wrapper.find<HTMLInputElement>("input[name=gdpr-result]").element.checked).toBe(false);
    expect(wrapper.find(".next-step").attributes("disabled")).toBeDefined();
  });

  test("the confirm step needs the exact phrase before the erase button works", async () => {
    mockApi();
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    expect(wrapper.find(".submit-erase").attributes("disabled")).toBeDefined();
    expect(wrapper.find(".next-step").exists()).toBe(false);

    await phrase(wrapper, "deleting customer");
    expect(wrapper.find(".submit-erase").attributes("disabled")).toBeDefined();

    await phrase(wrapper, "Deleting customer");
    expect(wrapper.find(".submit-erase").attributes("disabled")).toBeUndefined();
  });

  test("erasing sends the kind, the id, the phrase and only the ticked objects", async () => {
    const spy = mockApi();
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    await wrapper.find(".previous-step").trigger("click");
    await wrapper.findAll(".action-task .action-item input")[0].setValue(false);
    await next(wrapper);
    await phrase(wrapper, "Deleting customer");

    await wrapper.find(".submit-erase").trigger("click");
    await flushPromises();

    const call = spy.mock.calls.find((candidate) => String(candidate[0]).endsWith("/erase/"));
    expect(call).toBeDefined();
    const init = call?.[1] as RequestInit;
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({
      type: "customer", id: 1, confirmation: "Deleting customer",
      project: [10], requirement: [], requirement_item: [], task: [],
    });
  });

  test("when it has been erased it says what was done and can start again", async () => {
    mockApi();
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    await phrase(wrapper, "Deleting customer");

    await wrapper.find(".submit-erase").trigger("click");
    await flushPromises();

    expect(wrapper.find("h2").text()).toBe("Erased");
    expect(wrapper.find(".done-overwritten").text()).toBe("Objects with the name and email overwritten: 2.");
    expect(wrapper.find(".done-files").text()).toBe("Stored files deleted: 3.");
    expect(wrapper.find(".done-files-failed").exists()).toBe(false);
    expect(wrapper.find(".submit-erase").exists()).toBe(false);

    await wrapper.find(".start-again").trigger("click");
    expect(wrapper.find(".gdpr-type-step").exists()).toBe(true);
    expect(wrapper.find<HTMLInputElement>("input[type=radio][value=customer]").element.checked).toBe(false);
  });

  test("files that could not be deleted are called out", async () => {
    mockApi({ "/erase/": { status: 200, body: { overwritten: 0, files_deleted: 1, files_failed: 2 } } });
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    await phrase(wrapper, "Deleting customer");

    await wrapper.find(".submit-erase").trigger("click");
    await flushPromises();

    expect(wrapper.find(".done-files-failed").text()).toContain("Stored files that could not be deleted: 2");
  });

  test.each([
    [400, { detail: "You can not erase yourself." }, "You can not erase yourself."],
    [400, { confirmation: ['Type "Deleting customer" to confirm.'] }, 'Type "Deleting customer" to confirm.'],
  ])("a %i while erasing shows why and stays on the confirm step", async (status, body, message) => {
    mockApi({ "/erase/": { status, body } });
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    await phrase(wrapper, "Deleting customer");

    await wrapper.find(".submit-erase").trigger("click");
    await flushPromises();

    expect(useErrorStore().message).toBe(message);
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(wrapper.find(".gdpr-confirm-step").exists()).toBe(true);
  });

  test("a customer that has already gone sends the user back to choose again", async () => {
    mockApi({ "/erase/": { status: 404 } });
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    await phrase(wrapper, "Deleting customer");

    await wrapper.find(".submit-erase").trigger("click");
    await flushPromises();

    expect(useErrorStore().message).toBe("That no longer exists. Please choose again.");
    expect(wrapper.find(".gdpr-search-step").exists()).toBe(true);
    expect(wrapper.find(".next-step").attributes("disabled")).toBeDefined();
  });

  test.each([
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i while erasing goes to %j", async (status, destination) => {
    mockApi({ "/erase/": { status, statusText: "Broken" } });
    const wrapper = await mountPage();
    await reachConfirm(wrapper);
    await phrase(wrapper, "Deleting customer");

    await wrapper.find(".submit-erase").trigger("click");
    await flushPromises();

    expect(pushMock).toHaveBeenCalledWith(destination);
  });

  test.each([
    [400, { detail: "You can not erase yourself." }],
    [404, "Customer does not exist"],
  ])("a %i from the preview shows why and stays on the search", async (status, body) => {
    mockApi({ "/preview/": { status, body } });
    const wrapper = await mountPage();
    await chooseCustomer(wrapper);

    await next(wrapper);

    expect(useErrorStore().showErrorModal).toBe(true);
    expect(wrapper.find(".gdpr-search-step").exists()).toBe(true);
  });

  test.each([
    [403, { name: "forbidden" }],
    [500, { name: "server-error" }],
  ])("a %i from the preview goes to %j", async (status, destination) => {
    mockApi({ "/preview/": { status, statusText: "Broken" } });
    const wrapper = await mountPage();
    await chooseCustomer(wrapper);

    await next(wrapper);

    expect(pushMock).toHaveBeenCalledWith(destination);
    expect(wrapper.find(".gdpr-search-step").exists()).toBe(true);
  });
});
