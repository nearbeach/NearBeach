import { beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import EditKanbanBoardPage from "./EditKanbanBoardPage.vue";
import KanbanBoardDetails from "./kanban_board_details/KanbanBoardDetails.vue";

const { loadMock } = vi.hoisted(() => ({ loadMock: vi.fn() }));
vi.mock("@/composables/loadObjectData.ts", () => ({ loadObjectData: loadMock }));

describe("EditKanbanBoardPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    loadMock.mockReset();
    loadMock.mockResolvedValue(undefined);
  });

  test("loads the object data on mount", async () => {
    mount(EditKanbanBoardPage, {
      global: { stubs: { KanbanBoardDetails: true, AccessComponent: true, PublicLinks: true } },
    });
    await flushPromises();

    expect(loadMock).toHaveBeenCalledOnce();
  });

  test("shows the details, access and public links sections", () => {
    const wrapper = mount(EditKanbanBoardPage, {
      global: { stubs: { KanbanBoardDetails: true, AccessComponent: true, PublicLinks: true } },
    });

    expect(wrapper.findComponent(KanbanBoardDetails).exists()).toBe(true);
    expect(wrapper.findComponent({ name: "AccessComponent" }).exists()).toBe(true);
    expect(wrapper.find(".public-links").exists()).toBe(true);
  });
});
