import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {createPinia, setActivePinia} from "pinia";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";

const rfc = {id: 5, title: "Release", status: {value: 1, label: "Draft"}};

function response(status: number, body: unknown = {}): Response {
	return {status, statusText: "", json: () => Promise.resolve(structuredClone(body))} as Response;
}

describe("request for change store", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("defaults", () => {
		const store = useRequestForChangeStore();

		expect(store.rfc).toBeNull();
		expect(store.is_loaded).toBe(false);
		expect(store.statusValue).toBe(0);
		expect(store.canApprove).toBe(false);
	});

	test("load fetches the request for change and its approvals", async () => {
		const approvals = [{group_approval_id: 1, can_approve: true, approval: {value: 1, label: "Waiting"}, group: {id: 1, name: "A"}}];
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(response(200, rfc))
			.mockResolvedValueOnce(response(200, approvals));
		const store = useRequestForChangeStore();

		const status = await store.load(5);

		expect(status).toBe(200);
		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/");
		expect(fetchSpy.mock.calls[1]?.[0]).toBe("/api/v1/request_for_change/5/approvals/");
		expect(store.is_loaded).toBe(true);
		expect(store.statusValue).toBe(1);
		expect(store.canApprove).toBe(true);
	});

	test("a failed load is reported and nothing is stored", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue(response(404));
		const store = useRequestForChangeStore();

		expect(await store.load(5)).toBe(404);
		expect(store.rfc).toBeNull();
		expect(store.is_loaded).toBe(false);
	});

	test("changeStatus posts the new status then re-reads everything", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(response(200, {}))
			.mockResolvedValueOnce(response(200, {...rfc, status: {value: 4, label: "Started"}}))
			.mockResolvedValueOnce(response(200, []));
		const store = useRequestForChangeStore();
		store.rfc = structuredClone(rfc) as never;

		const result = await store.changeStatus(4);

		const init = fetchSpy.mock.calls[0]?.[1] as RequestInit;
		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/status/");
		expect(init.method).toBe("POST");
		expect(JSON.parse(init.body as string)).toEqual({status: 4});
		expect(result.status).toBe(200);
		expect(store.statusValue).toBe(4);
	});

	test("submit returns the missing fields on a 400 and leaves the status alone", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(response(400, {test_plan: ["required"]}));
		const store = useRequestForChangeStore();
		store.rfc = structuredClone(rfc) as never;

		const result = await store.submit();

		expect(result.status).toBe(400);
		expect(result.data).toEqual({test_plan: ["required"]});
		expect(fetchSpy).toHaveBeenCalledTimes(1);
		expect(store.statusValue).toBe(1);
	});

	test("patch sends only the given fields", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(response(200, {}))
			.mockResolvedValueOnce(response(200, rfc))
			.mockResolvedValueOnce(response(200, []));
		const store = useRequestForChangeStore();
		store.rfc = structuredClone(rfc) as never;

		await store.patch({test_plan: "x"});

		const init = fetchSpy.mock.calls[0]?.[1] as RequestInit;
		expect(init.method).toBe("PATCH");
		expect(JSON.parse(init.body as string)).toEqual({test_plan: "x"});
	});

	test("approve and reject post to their own endpoints", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(response(403));
		const store = useRequestForChangeStore();
		store.rfc = structuredClone(rfc) as never;

		expect((await store.approve()).status).toBe(403);
		expect((await store.reject()).status).toBe(403);

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/approve/");
		expect(fetchSpy.mock.calls[1]?.[0]).toBe("/api/v1/request_for_change/5/reject/");
	});
});
