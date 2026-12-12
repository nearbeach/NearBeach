import { beforeEach, describe, expect, test } from "vitest";
import { mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkSwitch } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import i18n from "@/i18n.ts";
import KanbanBoardDetails from "./KanbanBoardDetails.vue";
import KanbanPropertyList from "@/components/kanban_board/edit_kanban_board/kanban_property_list/KanbanPropertyList.vue";

function mountDetails() {
  return mount(KanbanBoardDetails, {
    global: {
      plugins: [i18n],
      stubs: { RouterLink: RouterLinkStub, KanbanPropertyList: true },
    },
  });
}

describe("KanbanBoardDetails", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("shows the board title and a link back to the board", () => {
    const store = useObjectStore();
    store.title = "Sprint board";
    store.id = 12;
    const wrapper = mountDetails();

    expect(wrapper.find("h1").text()).toBe("Sprint board");
    const link = wrapper.findComponent(RouterLinkStub);
    expect(link.props("to")).toBe("/kanban_board/12/");
    expect(link.text()).toBe("Back to Kanban Board");
  });

  test("shows a column list and a level list, locked by default", () => {
    const wrapper = mountDetails();

    const lists = wrapper.findAllComponents(KanbanPropertyList);
    expect(lists.map((list) => list.props("kind"))).toEqual(["column", "level"]);
    expect(lists.every((list) => list.props("canDrag") === false)).toBe(true);
  });

  test("the switch unlocks dragging for both lists", async () => {
    const wrapper = mountDetails();

    wrapper.findComponent(WlkSwitch).vm.$emit("update:modelValue", true);
    await wrapper.vm.$nextTick();

    const lists = wrapper.findAllComponents(KanbanPropertyList);
    expect(lists.every((list) => list.props("canDrag") === true)).toBe(true);
  });
});
