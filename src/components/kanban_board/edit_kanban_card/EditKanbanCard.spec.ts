import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkSelect, WlkTextInput } from "whelk-ui";
import { useObjectStore } from "@/stores/object/object.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { useKanbanCardStore } from "@/stores/kanban_card/kanban_card.ts";
import i18n from "@/i18n.ts";
import EditKanbanCard from "./EditKanbanCard.vue";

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
  objectStore.kanban_column = [{ id: 1, name: "To do" }] as never;
  objectStore.kanban_level = [{ id: 3, name: "Default" }] as never;
  objectStore.kanban_card = [
    {
      id: 20,
      title: "Old title",
      description: "",
      priority: { value: "2", label: "Normal" },
      kanban_column: { id: 1, name: "To do" },
      kanban_level: { id: 3, name: "Default" },
      sort_number: 0,
    },
  ] as never;
  const cardStore = useKanbanCardStore();
  cardStore.id = 20;
  cardStore.title = "Edited title";
  cardStore.description = "More detail";
  cardStore.priority = { value: "1", label: "High" } as never;
  cardStore.kanban_column = 1;
  cardStore.kanban_level = 3;
  return mount(EditKanbanCard, { props: { modelValue: true }, global: { plugins: [i18n] } });
}

function saveButton(wrapper: ReturnType<typeof mountModal>) {
  return wrapper.findAllComponents(WlkButton).find((b) => b.text() === "Save");
}

describe("EditKanbanCard", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading and the five priority options", () => {
    const wrapper = mountModal();

    expect(wrapper.find("h3").text()).toBe("Edit Kanban Card");
    const priority = wrapper.findAllComponents(WlkSelect)[0];
    expect(priority.props("options")).toHaveLength(5);
    expect(priority.props("modelValue")).toBe("1");
  });

  test("changing the priority updates the card store with its label", async () => {
    const wrapper = mountModal();

    wrapper.findAllComponents(WlkSelect)[0].vm.$emit("update:modelValue", "4");
    await wrapper.vm.$nextTick();

    expect(useKanbanCardStore().priority.value).toBe("4");
    expect(useKanbanCardStore().priority.label).toBe("Lowest");
  });

  test("an invalid title disables save", async () => {
    const wrapper = mountModal();

    wrapper.findComponent(WlkTextInput).vm.$emit("change", { isValid: false });
    await wrapper.vm.$nextTick();

    expect(saveButton(wrapper)?.attributes("disabled")).toBeDefined();
  });

  test("saving patches the card, updates the board and closes", async () => {
    const updated = { id: 20, title: "Edited title" };
    const fetchSpy = mockFetch(200, updated);
    const wrapper = mountModal();

    await saveButton(wrapper)?.trigger("click");
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/kanban_board/6/kanban_card/20/");
    expect(init.method).toBe("PATCH");
    expect(JSON.parse(init.body as string)).toEqual({
      title: "Edited title",
      description: "More detail",
      priority: 1,
      kanban_column: 1,
      kanban_level: 3,
    });
    expect(useObjectStore().kanban_card[0].title).toBe("Edited title");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([false]);
  });

  test("a 400 keeps the modal open and shows the validation errors", async () => {
    mockFetch(400, { title: ["Too short"], description: ["Bad"] });
    const errorStore = useErrorStore();
    const wrapper = mountModal();

    await saveButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("Too short || Bad");
    expect(errorStore.showErrorModal).toBe(true);
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();
  });

  test("a 403 closes the modal and shows the forbidden message", async () => {
    mockFetch(403);
    const errorStore = useErrorStore();
    const wrapper = mountModal();

    await saveButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("You do not have access to the current object");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([false]);
  });

  test("another failure closes the modal and shows the status text", async () => {
    mockFetch(500, {}, "Server error");
    const errorStore = useErrorStore();
    const wrapper = mountModal();

    await saveButton(wrapper)?.trigger("click");
    await flushPromises();

    expect(errorStore.message).toBe("Server error");
    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual([false]);
  });
});
