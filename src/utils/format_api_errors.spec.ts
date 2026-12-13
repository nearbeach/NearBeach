import {describe, expect, test} from "vitest";
import {formatApiErrors} from "@/utils/format_api_errors.ts";

describe("formatApiErrors", () => {
	test("a message is returned as it is", () => {
		expect(formatApiErrors("No duplicated sprints please")).toBe("No duplicated sprints please");
	});

	test("field errors lose their braces and field names", () => {
		expect(formatApiErrors({end_date: ["The end date can not be before the start date."]}))
			.toBe("The end date can not be before the start date.");
	});

	test("several fields and nested lists are joined", () => {
		expect(formatApiErrors({title: ["Required."], project: ["Bad.", "Worse."]})).toBe("Required. Bad. Worse.");
	});

	test("nothing at all gives an empty string", () => {
		expect(formatApiErrors(null)).toBe("");
	});
});
