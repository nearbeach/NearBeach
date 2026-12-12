import { beforeEach, describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useKanbanCardStore } from "@/stores/kanban_card/kanban_card.ts";
import i18n from "@/i18n.ts";
import KanbanCard from "./KanbanCard.vue";
import type { KanbanCardInterface } from "@/utils/interfaces/KanbanCardInterface.ts";

function makeCard(overrides: Partial<KanbanCardInterface> = {}): KanbanCardInterface {
  return {
    id: 9,
    date_created: "2026-01-02",
    description: "",
    priority: { id: 1, label: "High" },
    sort_number: 0,
    kanban_column: { id: 1, name: "To do" },
    kanban_level: { id: 1, name: "Default" },
    project: null,
    task: null,
    title: "Fix login",
    requirement: null,
    requirement_item: null,
    ...overrides,
  } as unknown as KanbanCardInterface;
}

function mountCard(card = makeCard()) {
  return mount(KanbanCard, { props: { card, index: 3 }, global: { plugins: [i18n] } });
}

describe("KanbanCard", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("renders the title, creation date and drag attributes", () => {
    const wrapper = mountCard();

    expect(wrapper.find(".title").text()).toBe("Fix login");
    expect(wrapper.find(".creation-date").text()).toBe("Creation Date: 2026-01-02");
    expect(wrapper.attributes("data-id")).toBe("9");
    expect(wrapper.attributes("data-sort-number")).toBe("3");
  });

  test("the priority bar uses the lower-cased priority label", () => {
    const wrapper = mountCard();

    expect(wrapper.find(".priority").classes()).toContain("high");
  });

  test("a plain card is identified as a Card", () => {
    const wrapper = mountCard();

    expect(wrapper.find(".card-id").text()).toBe("#Card-9");
  });

  test("a card linked to a project uses the project prefix", () => {
    const wrapper = mountCard(makeCard({ project: 4 }));

    expect(wrapper.find(".card-id").text()).toBe("#Pro-9");
  });

  test("a card linked to a requirement item uses the item prefix", () => {
    const wrapper = mountCard(makeCard({ requirement_item: 2 }));

    expect(wrapper.find(".card-id").text()).toBe("#Item-9");
  });

  test("clicking loads the card into the store and opens the edit modal", async () => {
    const card = makeCard();
    const store = useKanbanCardStore();
    const wrapper = mountCard(card);

    await wrapper.trigger("click");

    expect(store.showEditModal).toBe(true);
  });

  test("pressing enter on the card opens the edit modal", async () => {
    const store = useKanbanCardStore();
    const wrapper = mountCard();

    await wrapper.trigger("keydown.enter");

    expect(store.showEditModal).toBe(true);
  });
});
