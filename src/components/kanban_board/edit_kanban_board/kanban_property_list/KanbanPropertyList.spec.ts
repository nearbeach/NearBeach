import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton, WlkSelect, WlkTextInput} from "whelk-ui";
import KanbanPropertyList from "@/components/kanban_board/edit_kanban_board/kanban_property_list/KanbanPropertyList.vue";
import DragAndDrop from "@/components/prefab/drag_and_drop/DragAndDrop.vue";
import i18n from "@/i18n.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";

const columns = [
	{id: 1, name: "Backlog", sort_number: 0, property: "Backlog"},
	{id: 2, name: "Doing", sort_number: 1, property: "Normal"},
	{id: 3, name: "Done", sort_number: 2, property: "Closed"},
];

function mockFetch(status: number, body: unknown = {}) {
	return vi.spyOn(globalThis, "fetch").mockResolvedValue({
		status,
		statusText: "Status text",
		json: () => Promise.resolve(body),
	} as Response);
}

function mountList(kind: "column" | "level" = "column") {
	const objectStore = useObjectStore();
	objectStore.id = 9;
	objectStore.kanban_column = columns.map((row) => ({...row}));
	objectStore.kanban_level = [{id: 10, name: "Sprint 1", sort_number: 0}];
	objectStore.kanban_card = [
		{id: 100, kanban_column: columns[0], kanban_level: {id: 10, name: "Sprint 1", sort_number: 0}} as KanbanCardInterface,
	];

	return mount(KanbanPropertyList, {
		props: {kind, canDrag: true},
		global: {plugins: [i18n]},
	});
}

function buttonWithText(wrapper: ReturnType<typeof mountList>, text: string) {
	const button = wrapper.findAllComponents(WlkButton).find((row) => row.text() === text);
	if (button === undefined) {
		throw new Error(`button ${text} not found`);
	}
	return button;
}

describe("KanbanPropertyList", () => {
	beforeEach(() => setActivePinia(createPinia()));
	afterEach(() => vi.restoreAllMocks());

	test("lists the columns with their property", async () => {
		const wrapper = mountList();
		await flushPromises();

		const rows = wrapper.findAll(".property-item");
		expect(rows.map((row) => row.find(".name").text())).toEqual(["Backlog", "Doing", "Done"]);
		expect(rows[2].find(".property").text()).toBe("Closed");
		expect(wrapper.find("h2").text()).toBe("Columns");
	});

	test("a single item has no delete button", async () => {
		const wrapper = mountList("level");
		await flushPromises();

		expect(wrapper.find(".remove").exists()).toBe(false);
	});

	test("adding a column posts it and adds it to the store", async () => {
		const fetchMock = mockFetch(201, {id: 4, name: "Review", sort_number: 3, property: "Blocked"});
		const wrapper = mountList();
		await buttonWithText(wrapper, "Add Column").trigger("click");

		const input = wrapper.findComponent(WlkTextInput);
		input.vm.$emit("update:modelValue", "Review");
		input.vm.$emit("change", {isValid: true});
		wrapper.findAllComponents(WlkSelect)[0].vm.$emit("update:modelValue", "Blocked");
		await wrapper.vm.$nextTick();
		await buttonWithText(wrapper, "Save").trigger("click");
		await flushPromises();

		const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
		expect(url).toBe("/api/v1/kanban_board/9/kanban_column/");
		expect(options.method).toBe("POST");
		expect(JSON.parse(options.body as string)).toEqual({name: "Review", property: "Blocked"});
		expect(useObjectStore().kanban_column?.map((row) => row.name)).toEqual(["Backlog", "Doing", "Done", "Review"]);
	});

	test("clicking an item edits it with a patch", async () => {
		const fetchMock = mockFetch(200, {id: 2, name: "In Progress", sort_number: 1, property: "Normal"});
		const wrapper = mountList();
		await wrapper.findAll(".property-item")[1].trigger("click");

		const input = wrapper.findComponent(WlkTextInput);
		input.vm.$emit("update:modelValue", "In Progress");
		input.vm.$emit("change", {isValid: true});
		await wrapper.vm.$nextTick();
		await buttonWithText(wrapper, "Save").trigger("click");
		await flushPromises();

		const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
		expect(url).toBe("/api/v1/kanban_board/9/kanban_column/2/");
		expect(options.method).toBe("PATCH");
		expect(useObjectStore().kanban_column?.[1].name).toBe("In Progress");
	});

	test("a forbidden save shows the error and keeps the list", async () => {
		mockFetch(403);
		const wrapper = mountList();
		await wrapper.findAll(".property-item")[0].trigger("click");
		const input = wrapper.findComponent(WlkTextInput);
		input.vm.$emit("change", {isValid: true});
		await wrapper.vm.$nextTick();
		await buttonWithText(wrapper, "Save").trigger("click");
		await flushPromises();

		expect(useErrorStore().showErrorModal).toBe(true);
		expect(useObjectStore().kanban_column?.[0].name).toBe("Backlog");
	});

	test("deleting and moving the cards sends the destination and moves the cards", async () => {
		const fetchMock = mockFetch(204);
		const wrapper = mountList();
		await wrapper.findAll(".remove")[0].trigger("click");
		await buttonWithText(wrapper, "Delete").trigger("click");
		await flushPromises();

		const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
		expect(url).toBe("/api/v1/kanban_board/9/kanban_column/1/?destination=2");
		expect(options.method).toBe("DELETE");
		const objectStore = useObjectStore();
		expect(objectStore.kanban_column?.map((row) => row.id)).toEqual([2, 3]);
		expect(objectStore.kanban_card[0].kanban_column.id).toBe(2);
	});

	test("deleting and removing the cards sends no destination and removes the cards", async () => {
		const fetchMock = mockFetch(204);
		const wrapper = mountList();
		await wrapper.findAll(".remove")[0].trigger("click");
		wrapper.findAllComponents(WlkSelect)[1].vm.$emit("update:modelValue", "remove");
		await wrapper.vm.$nextTick();
		await buttonWithText(wrapper, "Delete").trigger("click");
		await flushPromises();

		expect((fetchMock.mock.calls[0] as [string])[0]).toBe("/api/v1/kanban_board/9/kanban_column/1/");
		expect(useObjectStore().kanban_card).toEqual([]);
	});

	test("a refused delete keeps the item", async () => {
		mockFetch(400, "A kanban board needs at least one kanban_column");
		const wrapper = mountList();
		await wrapper.findAll(".remove")[0].trigger("click");
		await buttonWithText(wrapper, "Delete").trigger("click");
		await flushPromises();

		expect(useObjectStore().kanban_column).toHaveLength(3);
		expect(useErrorStore().showErrorModal).toBe(true);
	});

	test("dragging an item resorts the list and posts the new order", async () => {
		const fetchMock = mockFetch(200, []);
		const wrapper = mountList();
		wrapper.findComponent(DragAndDrop).vm.$emit("moved", {
			same_cell: true,
			source: {column_id: 0, level_id: 0, index: 0},
			destination: {column_id: 0, level_id: 0, index: 2},
			object_id: 1,
		});
		await flushPromises();

		const [url, options] = fetchMock.mock.calls[0] as [string, RequestInit];
		expect(url).toBe("/api/v1/kanban_board/9/kanban_column/resort/");
		expect(JSON.parse(options.body as string)).toEqual({order: [2, 3, 1]});
		expect(useObjectStore().kanban_column?.map((row) => row.id)).toEqual([2, 3, 1]);
	});

	test("a failed resort puts the order back", async () => {
		mockFetch(500);
		const wrapper = mountList();
		wrapper.findComponent(DragAndDrop).vm.$emit("moved", {
			same_cell: true,
			source: {column_id: 0, level_id: 0, index: 0},
			destination: {column_id: 0, level_id: 0, index: 2},
			object_id: 1,
		});
		await flushPromises();

		expect(useObjectStore().kanban_column?.map((row) => row.id)).toEqual([1, 2, 3]);
		expect(useErrorStore().showErrorModal).toBe(true);
	});
});
