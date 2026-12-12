import {beforeEach, describe, expect, test} from "vitest";
import {createPinia, setActivePinia} from "pinia";
import {useKanbanCardStore} from "@/stores/kanban_card/kanban_card.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";

const card: KanbanCardInterface = {
	id: 7,
	date_created: "2026-01-01",
	description: "Some words",
	priority: {value: "1", label: "High"},
	sort_number: 3,
	kanban_column: {id: 4, name: "Review", sort_number: 3},
	kanban_level: {id: 2, name: "Sprint 2", sort_number: 1},
	project: null,
	task: null,
	title: "A card",
	requirement: null,
	requirement_item: null,
};

describe("kanban card store", () => {
	beforeEach(() => setActivePinia(createPinia()));

	test("loadCard copies the card and flattens column and level to ids", () => {
		const store = useKanbanCardStore();
		store.loadCard(card);

		expect(store.id).toBe(7);
		expect(store.title).toBe("A card");
		expect(store.kanban_column).toBe(4);
		expect(store.kanban_level).toBe(2);
		expect(store.priority).toEqual({value: "1", label: "High"});
	});

	test("editing the store does not change the original card", () => {
		const store = useKanbanCardStore();
		store.loadCard(card);
		store.priority.value = "4";

		expect(card.priority.value).toBe("1");
	});
});
