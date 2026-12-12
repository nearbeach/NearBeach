import { beforeEach, describe, expect, test, vi } from "vitest";
import { mount } from "@vue/test-utils";

const { createMock, destroyMock, optionMock } = vi.hoisted(() => ({
  createMock: vi.fn(),
  destroyMock: vi.fn(),
  optionMock: vi.fn(),
}));
vi.mock("sortablejs", () => ({
  default: { create: createMock },
}));

import DragAndDrop from "./DragAndDrop.vue";

type EndHandler = (event: Record<string, unknown>) => void;

function mountZone(props = {}) {
  return mount(DragAndDrop, { props, slots: { default: "<div data-id='1'>card</div>" } });
}

function endHandler(): EndHandler {
  return createMock.mock.calls[0][1].onEnd as EndHandler;
}

function cell(column: string, level: string) {
  const el = document.createElement("div");
  el.dataset.column = column;
  el.dataset.level = level;
  return el;
}

describe("DragAndDrop", () => {
  beforeEach(() => {
    createMock.mockReset();
    destroyMock.mockReset();
    optionMock.mockReset();
    createMock.mockReturnValue({ destroy: destroyMock, option: optionMock });
  });

  test("renders its slot content", () => {
    const wrapper = mountZone();

    expect(wrapper.find(".sort-zone").text()).toBe("card");
  });

  test("creates a sortable using the default kanban group", () => {
    mountZone();

    expect(createMock).toHaveBeenCalledOnce();
    expect(createMock.mock.calls[0][1]).toMatchObject({ group: "kanban", draggable: "[data-id]" });
  });

  test("custom group and options are passed through", () => {
    mountZone({ group: "other", options: { animation: 0 } });

    expect(createMock.mock.calls[0][1]).toMatchObject({ group: "other", animation: 0 });
  });

  test("dropping in the same place emits nothing", () => {
    const wrapper = mountZone();
    const from = cell("1", "1");

    endHandler()({ item: document.createElement("div"), from, to: from, oldIndex: 2, newIndex: 2 });

    expect(wrapper.emitted("moved")).toBeUndefined();
  });

  test("moving between cells emits the source, destination and card id", () => {
    const wrapper = mountZone();
    const from = cell("1", "2");
    const to = cell("3", "4");
    const item = document.createElement("div");
    item.dataset.id = "42";
    to.appendChild(item);

    endHandler()({ item, from, to, oldIndex: 0, newIndex: 1, oldDraggableIndex: 0, newDraggableIndex: 1 });

    expect(to.contains(item)).toBe(false);
    expect(wrapper.emitted("moved")?.[0]).toEqual([
      {
        destination: { column_id: 3, index: 1, level_id: 4 },
        same_cell: false,
        source: { column_id: 1, index: 0, level_id: 2 },
        object_id: 42,
      },
    ]);
  });

  test("reordering inside one cell is flagged as same_cell", () => {
    const wrapper = mountZone();
    const zone = cell("1", "1");
    const item = document.createElement("div");
    item.dataset.id = "5";
    zone.appendChild(item);

    endHandler()({ item, from: zone, to: zone, oldIndex: 0, newIndex: 2 });

    expect((wrapper.emitted("moved")?.[0][0] as { same_cell: boolean }).same_cell).toBe(true);
  });

  test("changing options.disabled updates the sortable", async () => {
    const wrapper = mountZone({ options: { disabled: false } });

    await wrapper.setProps({ options: { disabled: true } });

    expect(optionMock).toHaveBeenCalledWith("disabled", true);
  });

  test("destroys the sortable when unmounted", () => {
    const wrapper = mountZone();

    wrapper.unmount();

    expect(destroyMock).toHaveBeenCalledOnce();
  });
});
