import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useObjectStore } from "@/stores/object/object.ts";
import KanbanLevel from "./KanbanLevel.vue";

const { updateMock } = vi.hoisted(() => ({ updateMock: vi.fn() }));
vi.mock("@/composables/updateUserSettings.ts", () => ({ updateUserSettings: updateMock }));

function setupStore(collapsed?: boolean) {
  const store = useObjectStore();
  store.kanban_column = [
    { id: 1, name: "To do" },
    { id: 2, name: "Done" },
  ] as never;
  store.kanban_card = [
    { id: 1, kanban_level: { id: 5 }, kanban_column: { id: 1 }, sort_number: 0 },
    { id: 2, kanban_level: { id: 5 }, kanban_column: { id: 2 }, sort_number: 0 },
    { id: 3, kanban_level: { id: 6 }, kanban_column: { id: 1 }, sort_number: 0 },
  ] as never;
  if (collapsed !== undefined) {
    store.user_setting = {
      setting_data: { can_drag: true, levels: [{ level_id: 5, is_collapsed: collapsed }] },
    } as never;
  }
  return store;
}

function mountLevel() {
  return mount(KanbanLevel, {
    props: { index: 0, levelId: 5, levelName: "Default" },
    global: { stubs: { KanbanCell: true } },
  });
}

describe("KanbanLevel", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    updateMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("shows the level name with the number of cards in the level", () => {
    setupStore();
    const wrapper = mountLevel();

    expect(wrapper.find(".level-name").text()).toBe("Default - [2]");
  });

  test("renders one cell per column", () => {
    setupStore();
    const wrapper = mountLevel();

    const cells = wrapper.findAll(".cell");
    expect(cells).toHaveLength(2);
    expect(cells[1].attributes("data-attribute-column")).toBe("2");
    expect(cells[1].attributes("data-attribute-level")).toBe("5");
  });

  test("the header width scales with the column count", () => {
    setupStore();
    const wrapper = mountLevel();

    expect(wrapper.find(".level-header").attributes("style")).toContain("calc(800px + 3.5rem)");
  });

  test("starts collapsed when the user setting says so", async () => {
    setupStore(true);
    const wrapper = mountLevel();
    await wrapper.vm.$nextTick();

    expect(wrapper.find(".cell-row").exists()).toBe(false);
    expect(wrapper.find(".expand-icon").exists()).toBe(true);
  });

  test("clicking the header collapses it and saves the user setting", async () => {
    const store = setupStore(false);
    const wrapper = mountLevel();

    await wrapper.find(".level-header").trigger("click");
    await flushPromises();

    expect(wrapper.find(".cell-row").exists()).toBe(false);
    expect(store.user_setting?.setting_data.levels[0].is_collapsed).toBe(true);
    expect(updateMock).toHaveBeenCalledOnce();
  });

  test("without a saved setting it still toggles but does not save", async () => {
    setupStore();
    const wrapper = mountLevel();

    await wrapper.find(".level-header").trigger("click");

    expect(wrapper.find(".cell-row").exists()).toBe(false);
    expect(updateMock).not.toHaveBeenCalled();
  });
});
