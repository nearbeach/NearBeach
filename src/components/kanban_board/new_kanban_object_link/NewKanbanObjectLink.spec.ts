import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkSelect } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import { useKanbanCardStore } from "@/stores/kanban_card/kanban_card.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import i18n from "@/i18n.ts";
import { NewKanbanObjectLink } from "./index.ts";

const POTENTIAL = [
  { object_id: 1, object_title: "Alpha", object_type: "project" },
  { object_id: 2, object_title: "Beta", object_type: "task" },
  { object_id: 3, object_title: "Gamma", object_type: "organisation" },
];

function mockFetch(responses: { status: number; body?: unknown; statusText?: string }[]) {
  const spy = vi.spyOn(globalThis, "fetch");
  for (const r of responses) {
    spy.mockResolvedValueOnce({
      status: r.status,
      statusText: r.statusText ?? "",
      json: () => Promise.resolve(r.body ?? {}),
    } as Response);
  }
  return spy;
}

async function mountOpen(cards: unknown[] = []) {
  const objectStore = useObjectStore();
  objectStore.id = 6;
  objectStore.kanban_column = [
    { id: 1, name: "To do" },
    { id: 2, name: "Done" },
  ] as never;
  objectStore.kanban_level = [{ id: 3, name: "Default" }] as never;
  objectStore.kanban_card = cards as never;

  const cardStore = useKanbanCardStore();
  cardStore.kanban_column = 1;
  cardStore.kanban_level = 3;

  const wrapper = mount(NewKanbanObjectLink, {
    global: { plugins: [i18n] },
  });
  cardStore.showNewObjectLinkModal = true;
  await flushPromises();
  return wrapper;
}

function addButton(wrapper: Awaited<ReturnType<typeof mountOpen>>) {
  return wrapper.findAllComponents(WlkButton).find((b) => b.text() === "Add link");
}

describe("NewKanbanObjectLink", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("offers only linkable objects", async () => {
    mockFetch([{ status: 200, body: POTENTIAL }]);
    const wrapper = await mountOpen();

    const options = wrapper.findAllComponents(WlkSelect)[0].props("options");
    expect(options).toEqual([
      { label: "project 1 - Alpha", value: "project-1" },
      { label: "task 2 - Beta", value: "task-2" },
    ]);
  });

  test("hides objects already on the board", async () => {
    mockFetch([{ status: 200, body: POTENTIAL }]);
    const wrapper = await mountOpen([{ id: 9, project: { id: 1 }, task: null }]);

    const options = wrapper.findAllComponents(WlkSelect)[0].props("options");
    expect(options).toEqual([{ label: "task 2 - Beta", value: "task-2" }]);
  });

  test("the add button is disabled until an object is chosen", async () => {
    mockFetch([{ status: 200, body: POTENTIAL }]);
    const wrapper = await mountOpen();
    expect(addButton(wrapper)?.attributes("disabled")).toBeDefined();

    wrapper.findAllComponents(WlkSelect)[0].vm.$emit("update:modelValue", "task-2");
    await flushPromises();

    expect(addButton(wrapper)?.attributes("disabled")).toBeUndefined();
  });

  test("posts the chosen object and location, then adds the card to the store", async () => {
    const spy = mockFetch([
      { status: 200, body: POTENTIAL },
      { status: 201, body: { id: 44, task: { id: 2 } } },
    ]);
    const wrapper = await mountOpen();
    wrapper.findAllComponents(WlkSelect)[0].vm.$emit("update:modelValue", "task-2");
    await flushPromises();

    await addButton(wrapper)?.trigger("click");
    await flushPromises();

    const [url, init] = spy.mock.calls[1];
    expect(url).toBe("/api/v1/kanban_board/6/kanban_card/");
    expect(JSON.parse((init as RequestInit).body as string)).toEqual({
      task: 2,
      kanban_column: 1,
      kanban_level: 3,
    });
    expect(useObjectStore().kanban_card).toHaveLength(1);
    expect(useKanbanCardStore().showNewObjectLinkModal).toBe(false);
  });

  test("shows the backend message on a 400", async () => {
    mockFetch([
      { status: 200, body: POTENTIAL },
      { status: 400, body: "Object is already on this kanban board" },
    ]);
    const wrapper = await mountOpen();
    wrapper.findAllComponents(WlkSelect)[0].vm.$emit("update:modelValue", "project-1");
    await flushPromises();

    await addButton(wrapper)?.trigger("click");
    await flushPromises();

    const errorStore = useErrorStore();
    expect(errorStore.showErrorModal).toBe(true);
    expect(useObjectStore().kanban_card).toHaveLength(0);
  });

  test("shows the forbidden message on a 403", async () => {
    mockFetch([
      { status: 200, body: POTENTIAL },
      { status: 403 },
    ]);
    const wrapper = await mountOpen();
    wrapper.findAllComponents(WlkSelect)[0].vm.$emit("update:modelValue", "project-1");
    await flushPromises();

    await addButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(useErrorStore().showErrorModal).toBe(true);
  });
});
