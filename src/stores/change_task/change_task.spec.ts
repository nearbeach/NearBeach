import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {createPinia, setActivePinia} from "pinia";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";

const task = {id: 7, title: "Back up", status: {value: 3, label: "Approved"}};

function response(status: number, body: unknown = {}): Response {
	return {status, statusText: "", json: () => Promise.resolve(structuredClone(body))} as Response;
}

describe("change task store", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("defaults", () => {
		const store = useChangeTaskStore();

		expect(store.task).toBeNull();
		expect(store.is_loaded).toBe(false);
		expect(store.statusValue).toBe(0);
	});

	test("load reads the task from its request for change", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(response(200, task));
		const store = useChangeTaskStore();

		expect(await store.load(5, 7)).toBe(200);

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/change_task/7/");
		expect(store.parent_id).toBe(5);
		expect(store.statusValue).toBe(3);
		expect(store.is_loaded).toBe(true);
	});

	test("a failed load stores nothing", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue(response(404));
		const store = useChangeTaskStore();

		expect(await store.load(5, 7)).toBe(404);
		expect(store.task).toBeNull();
	});

	test("changeStatus posts the status then re-reads the task", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(response(200, {}))
			.mockResolvedValueOnce(response(200, {...task, status: {value: 4, label: "Started"}}));
		const store = useChangeTaskStore();
		store.parent_id = 5;
		store.task = structuredClone(task) as never;

		const result = await store.changeStatus(4);

		const init = fetchSpy.mock.calls[0]?.[1] as RequestInit;
		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/change_task/7/status/");
		expect(init.method).toBe("POST");
		expect(JSON.parse(init.body as string)).toEqual({status: 4});
		expect(result.status).toBe(200);
		expect(store.statusValue).toBe(4);
	});

	test("a locked or invalid move returns the reasons and keeps the task", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue(response(423, {status: ["Not started"]}));
		const store = useChangeTaskStore();
		store.parent_id = 5;
		store.task = structuredClone(task) as never;

		const result = await store.changeStatus(4);

		expect(result).toEqual({status: 423, data: {status: ["Not started"]}});
		expect(store.statusValue).toBe(3);
	});

	test("addBlock and removeBlock use the block endpoints", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(response(201, {}))
			.mockResolvedValueOnce(response(200, task))
			.mockResolvedValueOnce(response(204))
			.mockResolvedValueOnce(response(200, task));
		const store = useChangeTaskStore();
		store.parent_id = 5;
		store.task = structuredClone(task) as never;

		await store.addBlock(9);
		await store.removeBlock(9);

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/change_task/7/block/");
		expect(JSON.parse((fetchSpy.mock.calls[0]?.[1] as RequestInit).body as string)).toEqual({blocked_by: 9});
		expect(fetchSpy.mock.calls[2]?.[0]).toBe("/api/v1/request_for_change/5/change_task/7/block/9/");
		expect((fetchSpy.mock.calls[2]?.[1] as RequestInit).method).toBe("DELETE");
	});

	test("remove deletes the task without re-reading it", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(response(204));
		const store = useChangeTaskStore();
		store.parent_id = 5;
		store.task = structuredClone(task) as never;

		const result = await store.remove();

		expect(result.status).toBe(204);
		expect(fetchSpy).toHaveBeenCalledTimes(1);
	});
});
