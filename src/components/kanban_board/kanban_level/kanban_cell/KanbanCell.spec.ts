import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useObjectStore } from "@/stores/object/object.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import i18n from "@/i18n.ts";
import KanbanCell from "./KanbanCell.vue";
import KanbanCard from "./kanban_card/KanbanCard.vue";
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";

function mockFetch(status: number, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve({}),
  } as Response);
}

function card(id: number, column: number, level: number, sort: number) {
  return {
    id,
    title: `Card ${id}`,
    date_created: null,
    priority: { id: 1, label: "Normal" },
    kanban_column: { id: column, name: `C${column}` },
    kanban_level: { id: level, name: `L${level}` },
    sort_number: sort,
    project: null,
    task: null,
    requirement: null,
    requirement_item: null,
  };
}

function setupStore() {
  const store = useObjectStore();
  store.id = 3;
  store.kanban_column = [
    { id: 1, name: "To do" },
    { id: 2, name: "Done" },
  ] as never;
  store.kanban_level = [{ id: 1, name: "Default" }] as never;
  store.kanban_card = [card(10, 1, 1, 1), card(11, 1, 1, 0), card(12, 2, 1, 0), card(13, 2, 2, 0)] as never;
  return store;
}

function mountCell() {
  return mount(KanbanCell, {
    props: { columnId: 1, levelId: 1 },
    global: { plugins: [i18n] },
  });
}

function move(wrapper: ReturnType<typeof mountCell>, object_id: number, column: number, index: number) {
  wrapper.findComponent(DragAndDrop).vm.$emit("moved", {
    object_id,
    same_cell: false,
    source: { column_id: 1, level_id: 1, index: 0 },
    destination: { column_id: column, level_id: 1, index },
  });
}

describe("KanbanCell", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("shows only the cards for its column and level, ordered by sort number", () => {
    setupStore();
    const wrapper = mountCell();

    const cards = wrapper.findAllComponents(KanbanCard);
    expect(cards.map((c) => c.props("card").id)).toEqual([11, 10]);
  });

  test("the drop zone carries the column and level", () => {
    setupStore();
    const wrapper = mountCell();

    const zone = wrapper.findComponent(DragAndDrop);
    expect(zone.attributes("data-column")).toBe("1");
    expect(zone.attributes("data-level")).toBe("1");
  });

  test("moving a card to another column saves it and updates the store", async () => {
    const store = setupStore();
    const fetchSpy = mockFetch(200);
    const wrapper = mountCell();

    move(wrapper, 10, 2, 0);
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/kanban_board/3/kanban_card/10/");
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({ kanban_column: 2, kanban_level: 1, sort_number: 0 });
    const moved = store.kanban_card.find((row) => row.id === 10);
    expect(moved?.kanban_column.id).toBe(2);
    // The card it displaced moved down one
    expect(store.kanban_card.find((row) => row.id === 12)?.sort_number).toBe(1);
  });

  test("dropping into an empty slot goes to the end of the cell", async () => {
    setupStore();
    const fetchSpy = mockFetch(200);
    const wrapper = mountCell();

    move(wrapper, 10, 2, 5);
    await flushPromises();

    expect(JSON.parse((fetchSpy.mock.calls[0][1] as RequestInit).body as string).sort_number).toBe(1);
  });

  test("an unknown destination column shows an error and does not save", async () => {
    setupStore();
    const fetchSpy = mockFetch(200);
    const errorStore = useErrorStore();
    const wrapper = mountCell();

    move(wrapper, 10, 99, 0);
    await flushPromises();

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(errorStore.message).toBe("Kanban Column or Level not found");
    expect(errorStore.showErrorModal).toBe(true);
  });

  test("a 403 rolls the board back and shows the forbidden message", async () => {
    const store = setupStore();
    mockFetch(403);
    const errorStore = useErrorStore();
    const wrapper = mountCell();

    move(wrapper, 10, 2, 0);
    await flushPromises();

    expect(store.kanban_card.find((row) => row.id === 10)?.kanban_column.id).toBe(1);
    expect(errorStore.message).toBe("You do not have access to the current object");
    expect(errorStore.showErrorModal).toBe(true);
  });

  test("another failure rolls back and shows the status text", async () => {
    const store = setupStore();
    mockFetch(500, "Boom");
    const errorStore = useErrorStore();
    const wrapper = mountCell();

    move(wrapper, 10, 2, 0);
    await flushPromises();

    expect(store.kanban_card.find((row) => row.id === 12)?.sort_number).toBe(0);
    expect(errorStore.message).toBe("Unable to move the card: Boom");
  });
});
