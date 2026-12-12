import { beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkDropDownItem } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import { useKanbanCardStore } from "@/stores/kanban_card/kanban_card.ts";
import i18n from "@/i18n.ts";
import KanbanBoardPage from "./KanbanBoardPage.vue";
import KanbanLevel from "@/components/kanban_board/kanban_level/KanbanLevel.vue";

const { loadMock, pushMock } = vi.hoisted(() => ({ loadMock: vi.fn(), pushMock: vi.fn() }));
vi.mock("@/composables/loadObjectData.ts", () => ({ loadObjectData: loadMock }));
vi.mock("vue-router", async (importOriginal) => ({
  ...(await importOriginal<typeof import("vue-router")>()),
  useRouter: () => ({ push: pushMock }),
}));

function mountPage() {
  return mount(KanbanBoardPage, {
    global: {
      plugins: [i18n],
      stubs: { KanbanLevel: true, NewKanbanCard: true, EditKanbanCard: true, teleport: true },
    },
  });
}

function setupBoard() {
  const store = useObjectStore();
  vi.spyOn(store, "applyPermissions").mockImplementation(() => undefined);
  store.id = 4;
  store.title = "Team board";
  store.kanban_column = [
    { id: 1, name: "To do" },
    { id: 2, name: "Done" },
  ] as never;
  store.kanban_level = [
    { id: 7, name: "Default" },
    { id: 8, name: "Urgent" },
  ] as never;
  store.kanban_card = [
    { id: 1, kanban_column: { id: 1 }, kanban_level: { id: 7 } },
    { id: 2, kanban_column: { id: 1 }, kanban_level: { id: 7 } },
    { id: 3, kanban_column: { id: 2 }, kanban_level: { id: 8 } },
  ] as never;
  return store;
}

function menuItem(wrapper: ReturnType<typeof mountPage>, text: string) {
  return wrapper.findAllComponents(WlkDropDownItem).find((item) => item.text() === text);
}

describe("KanbanBoardPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    loadMock.mockReset();
    loadMock.mockResolvedValue(undefined);
    pushMock.mockReset();
  });

  test("loads the object data and applies permissions on mount", async () => {
    const store = setupBoard();
    mountPage();
    await flushPromises();

    expect(loadMock).toHaveBeenCalledOnce();
    expect(store.applyPermissions).toHaveBeenCalledOnce();
  });

  test("shows the title and each column with its card count", () => {
    setupBoard();
    const wrapper = mountPage();

    expect(wrapper.find("h1").text()).toBe("Team board");
    expect(wrapper.findAll(".column-header").map((h) => h.text())).toEqual(["To do - [2]", "Done - [1]"]);
  });

  test("renders one level per kanban level", () => {
    setupBoard();
    const wrapper = mountPage();

    const levels = wrapper.findAllComponents(KanbanLevel);
    expect(levels.map((l) => l.props("levelName"))).toEqual(["Default", "Urgent"]);
    expect(levels.map((l) => l.props("index"))).toEqual([0, 1]);
  });

  test("edit board navigates to the edit page", async () => {
    setupBoard();
    const wrapper = mountPage();

    await menuItem(wrapper, "Edit Kanban Board")?.trigger("click");

    expect(pushMock).toHaveBeenCalledWith({ name: "EditKanbanBoard", params: { id: 4 } });
  });

  test("add card defaults the new card to the first column and level", async () => {
    setupBoard();
    const cardStore = useKanbanCardStore();
    const wrapper = mountPage();

    await menuItem(wrapper, "Add New Card")?.trigger("click");

    expect(cardStore.kanban_column).toBe(1);
    expect(cardStore.kanban_level).toBe(7);
  });

  test("add card with no columns or levels shows an error", async () => {
    const store = useObjectStore();
    vi.spyOn(store, "applyPermissions").mockImplementation(() => undefined);
    store.kanban_column = [];
    store.kanban_level = [];
    const errorStore = useErrorStore();
    const wrapper = mountPage();

    await menuItem(wrapper, "Add New Card")?.trigger("click");

    expect(errorStore.message).toBe("Kanban Column or Level not found");
    expect(errorStore.showErrorModal).toBe(true);
  });

  test("the drag switch locks and unlocks card dragging", async () => {
    setupBoard();
    usePermissionStore().currentObjectPermissions.currentObject = 2;
    const wrapper = mountPage();
    const cardStore = useKanbanCardStore();
    expect(cardStore.canDragCards).toBe(true);

    await menuItem(wrapper, "Lock Card Positions")?.trigger("click");
    expect(cardStore.canDragCards).toBe(false);

    await menuItem(wrapper, "Allow Card Dragging")?.trigger("click");
    expect(cardStore.canDragCards).toBe(true);
  });

  test("the drag switch is hidden without edit permission", () => {
    setupBoard();
    usePermissionStore().currentObjectPermissions.currentObject = 1;
    const wrapper = mountPage();

    expect(menuItem(wrapper, "Lock Card Positions")).toBeUndefined();
  });
});
