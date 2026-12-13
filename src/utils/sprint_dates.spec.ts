import {describe, expect, test} from "vitest";
import {endOfDay, ganttBar, startOfDay, toDateInput} from "@/utils/sprint_dates.ts";

describe("sprint dates", () => {
	test("a timestamp becomes a date input value", () => {
		expect(toDateInput("2030-01-05T10:00:00Z")).toBe("2030-01-05");
		expect(toDateInput(null)).toBe("");
	});

	test("a date input value becomes the start or end of that day", () => {
		expect(startOfDay("2030-01-05")).toBe("2030-01-05T00:00:00Z");
		expect(endOfDay("2030-01-05")).toBe("2030-01-05T23:59:59Z");
	});

	test("a bar is placed as a percentage of the sprint", () => {
		const bar = ganttBar("2030-01-01T00:00:00Z", "2030-01-11T00:00:00Z", "2030-01-03T00:00:00Z", "2030-01-06T00:00:00Z");
		expect(bar?.left).toBeCloseTo(20);
		expect(bar?.width).toBeCloseTo(30);
	});

	test("a bar outside the sprint is clamped and one without dates has no bar", () => {
		const bar = ganttBar("2030-01-01T00:00:00Z", "2030-01-11T00:00:00Z", "2029-12-01T00:00:00Z", "2031-01-01T00:00:00Z");
		expect(bar?.left).toBe(0);
		expect(bar?.width).toBeCloseTo(100);
		expect(ganttBar("2030-01-01T00:00:00Z", "2030-01-11T00:00:00Z", null, null)).toBeNull();
	});
});
