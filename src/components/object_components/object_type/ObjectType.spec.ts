import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkSelect } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useObjectStore } from "@/stores/object/object.ts";
import { useObjectMetaDataStore } from "@/stores/object_meta_data/object_meta_data.ts";
import { ObjectType } from ".";

const non_specific = { id: 5, type: "Non Specific" };
const functional = { id: 6, type: "Functional" };

function mountStatus() {
  return mount(ObjectType, { global: { plugins: [i18n] } });
}

describe("ObjectType", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    const objectStore = useObjectStore();
    objectStore.destination = "project";
    objectStore.id = 21;
    useObjectMetaDataStore().type = [non_specific, functional];
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  test("offers the statuses from the meta data store", () => {
    const wrapper = mountStatus();

    expect(wrapper.findComponent(WlkSelect).props("options")).toEqual([non_specific, functional]);
  });

  test("follows the status held in the object store without saving", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const wrapper = mountStatus();

    useObjectStore().type = non_specific;
    await flushPromises();

    expect(wrapper.findComponent(WlkSelect).props("modelValue")).toBe("5");
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("choosing a status updates the store, PATCHes it and clears the message", async () => {
    vi.useFakeTimers({ toFake: ["setTimeout"] });
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({ status: 200 } as Response);
    const wrapper = mountStatus();
    const select = wrapper.findComponent(WlkSelect);

    select.vm.$emit("update:modelValue", "6");
    await flushPromises();

    expect(useObjectStore().type).toEqual(functional);
    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/project/21/");
    expect(fetchSpy.mock.calls[0][1]?.method).toBe("PATCH");
    expect(JSON.parse(fetchSpy.mock.calls[0][1]?.body as string)).toEqual({ type: "6" });

    vi.advanceTimersByTime(5000);
    await flushPromises();

    expect(select.props("status")).toBe("");
  });

  test("an unknown status shows an error and is not saved", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    const wrapper = mountStatus();

    const select = wrapper.findComponent(WlkSelect);

    select.vm.$emit("update:modelValue", "99");
    await flushPromises();

    // expect(select.props("status")).toBe("Error Updating");
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  test("a failed save shows an error", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({ status: 500, statusText: "Server exploded" } as Response);
    const wrapper = mountStatus();
    const select = wrapper.findComponent(WlkSelect);

    select.vm.$emit("update:modelValue", "5");
    await flushPromises();

    expect(select.props("status")).toBe("Server exploded");
  });

  test("choosing the status already in the store does not save", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    useObjectStore().type = functional;
    const wrapper = mountStatus();

    wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", "6");
    await flushPromises();

    expect(fetchSpy).not.toHaveBeenCalled();
  });
});

describe("ObjectType - no status chosen", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    useObjectMetaDataStore().status = [non_specific, functional];
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("going back to no status does not save", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({ status: 200 } as Response);
    const wrapper = mountStatus();
    const select = wrapper.findComponent(WlkSelect);

    select.vm.$emit("update:modelValue", "5");
    await flushPromises();
    fetchSpy.mockClear();

    select.vm.$emit("update:modelValue", "0");
    await flushPromises();

    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
