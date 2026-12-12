import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkSelect, WlkTextInput } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { useKanbanCardStore } from "@/stores/kanban_card/kanban_card.ts";
import i18n from "@/i18n.ts";
import NewKanbanCard from "./NewKanbanCard.vue";

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountModal() {
  const objectStore = useObjectStore();
  objectStore.id = 6;
  objectStore.kanban_column = [
    { id: 1, name: "To do" },
    { id: 2, name: "Done" },
  ] as never;
  objectStore.kanban_level = [{ id: 3, name: "Default" }] as never;
  objectStore.kanban_card = [];
  const cardStore = useKanbanCardStore();
  cardStore.title = "A new card";
  cardStore.kanban_column = 2;
  cardStore.kanban_level = 3;
  return mount(NewKanbanCard, {
    props: { modelValue: true },
    global: { plugins: [i18n] },
  });
}

function createButton(wrapper: ReturnType<typeof mountModal>) {
  return wrapper.findAllComponents(WlkButton).find((b) => b.text() === "Create");
}

async function validTitle(wrapper: ReturnType<typeof mountModal>) {
  wrapper.findComponent(WlkTextInput).vm.$emit("change", { isValid: true });
  await wrapper.vm.$nextTick();
}

describe("NewKanbanCard", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading and column and level selects", () => {
    const wrapper = mountModal();

    expect(wrapper.find("h3").text()).toBe("New Kanban Card");
    const selects = wrapper.findAllComponents(WlkSelect);
    expect(selects[0].props("options")).toEqual([
      { label: "To do", value: 1 },
      { label: "Done", value: 2 },
    ]);
    expect(selects[1].props("options")).toEqual([{ label: "Default", value: 3 }]);
  });

  test("the create button is disabled until the title is valid", async () => {
    const wrapper = mountModal();
    expect(createButton(wrapper)?.attributes("disabled")).toBeDefined();

    await validTitle(wrapper);
    expect(createButton(wrapper)?.attributes("disabled")).toBeUndefined();

    wrapper.findComponent(WlkTextInput).vm.$emit("change", { isValid: false });
    await wrapper.vm.$nextTick();
    expect(createButton(wrapper)?.attributes("disabled")).toBeDefined();
  });

  test("close button closes the modal", async () => {
    const wrapper = mountModal();

    await wrapper
      .findAllComponents(WlkButton)
      .find((b) => b.text() === "Close")
      ?.trigger("click");

    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([false]);
  });

  test("creating a card posts it, adds it to the board and closes", async () => {
    const fetchSpy = mockFetch(201, { id: 40, title: "A new card" });
    const wrapper = mountModal();
    await validTitle(wrapper);

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/kanban_board/6/kanban_card/");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ title: "A new card", kanban_column: 2, kanban_level: 3 });
    expect(useObjectStore().kanban_card).toHaveLength(1);
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([false]);
  });

  test("a 400 shows the validation errors", async () => {
    mockFetch(400, { title: ["Too short"], kanban_level: ["Invalid"] });
    const errorStore = useErrorStore();
    const wrapper = mountModal();
    await validTitle(wrapper);

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("Too short || Invalid");
    expect(errorStore.showErrorModal).toBe(true);
  });

  test("a 403 shows the forbidden message", async () => {
    mockFetch(403);
    const errorStore = useErrorStore();
    const wrapper = mountModal();
    await validTitle(wrapper);

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("You do not have access to the current object");
    expect(errorStore.showErrorModal).toBe(true);
    expect(useObjectStore().kanban_card).toHaveLength(0);
  });

  test("another failure shows the status text", async () => {
    mockFetch(500, {}, "Server error");
    const errorStore = useErrorStore();
    const wrapper = mountModal();
    await validTitle(wrapper);

    await createButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("Server error");
    expect(errorStore.showErrorModal).toBe(true);
  });
});
