import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import type { GdprSearchResultInterface } from "@/utils/interfaces/GdprInterface.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { GdprSearchStep } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

const results = [
  { value: 1, label: "Jane Doe - jane@example.com - Acme" },
  { value: 2, label: "John Roe - john@example.com - Acme" },
];

function mockFetch(status: number, body: unknown = results, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

async function mountStep(modelValue: GdprSearchResultInterface | null = null) {
  const wrapper = mount(GdprSearchStep, {
    props: { type: "customer", modelValue, "onUpdate:modelValue": () => undefined },
    global: { plugins: [i18n] },
  });
  await flushPromises();
  return wrapper;
}

describe("GdprSearchStep", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  test("searches for the kind of thing on mount and lists what it finds", async () => {
    const fetchSpy = mockFetch(200);

    const wrapper = await mountStep();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/gdpr/search/?type=customer&search=");
    expect(wrapper.find("h2").text()).toBe("Find the customer");
    expect(wrapper.findAll(".gdpr-result").map((row) => row.text())).toEqual(results.map((row) => row.label));
  });

  test("says when nothing matches", async () => {
    mockFetch(200, []);

    const wrapper = await mountStep();

    expect(wrapper.find(".no-results").text()).toBe("Nothing matches.");
  });

  test("picking a result emits it", async () => {
    mockFetch(200);
    const wrapper = await mountStep();

    await wrapper.findAll("input[type=radio]")[1].setValue(true);

    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([results[1]]);
  });

  test("shows which result is picked", async () => {
    mockFetch(200);

    const wrapper = await mountStep(results[0]);

    expect(wrapper.findAll<HTMLInputElement>("input[type=radio]").map((radio) => radio.element.checked)).toEqual([true, false]);
  });

  test("searches 500ms after the user stops typing 3 or more characters, encoded", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountStep();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "o'n ei");
    await wrapper.vm.$nextTick();
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    await vi.advanceTimersByTimeAsync(500);

    expect(fetchSpy.mock.calls[1][0]).toBe("/api/v1/administration/gdpr/search/?type=customer&search=o'n%20ei");
  });

  test("1 or 2 characters do not search", async () => {
    const fetchSpy = mockFetch(200);
    const wrapper = await mountStep();

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "ja");
    await wrapper.vm.$nextTick();
    await vi.advanceTimersByTimeAsync(1000);

    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  test("a 403 goes to the forbidden page", async () => {
    mockFetch(403);

    await mountStep();

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    mockFetch(500, {}, "Broken");

    await mountStep();

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
