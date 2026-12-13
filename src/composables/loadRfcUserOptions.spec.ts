import {afterEach, describe, expect, test, vi} from "vitest";
import {loadRfcUserOptions} from "@/composables/loadRfcUserOptions.ts";

describe("loadRfcUserOptions", () => {
	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("turns the potential users into select options", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
			status: 200,
			json: () => Promise.resolve({
				potential_user_list: [
					{id: 1, username: "admin", first_name: "Ad", last_name: "Min"},
					{id: 2, username: "bare", first_name: "", last_name: ""},
				],
			}),
		} as Response);

		const options = await loadRfcUserOptions(5);

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/groups/");
		expect(options).toEqual([{value: 1, label: "Ad Min"}, {value: 2, label: "bare"}]);
	});

	test("a failed request gives no options", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 403} as Response);

		expect(await loadRfcUserOptions(5)).toEqual([]);
	});
});
