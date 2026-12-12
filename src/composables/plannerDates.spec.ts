import {describe, expect, test} from "vitest";
import {
    addDays,
    eventIsOnDay,
    fromLocalInputValue,
    isSameDay,
    monthGridDays,
    startOfWeek,
    toLocalInputValue,
    visibleRange,
    weekDays,
} from "@/composables/plannerDates.ts";

describe("plannerDates", () => {
    test("weeks start on Monday", () => {
        // 2026-12-13 is a Sunday
        const monday = startOfWeek(new Date(2026, 11, 13, 15, 30));
        expect(monday.getDay()).toBe(1);
        expect(monday.getDate()).toBe(7);
        expect(monday.getHours()).toBe(0);
    });

    test("the month grid is six whole weeks that include the month", () => {
        const days = monthGridDays(new Date(2026, 11, 14));
        expect(days.length).toBe(42);
        expect(days[0]?.getDay()).toBe(1);
        expect(days.some((day) => isSameDay(day, new Date(2026, 11, 1)))).toBe(true);
        expect(days.some((day) => isSameDay(day, new Date(2026, 11, 31)))).toBe(true);
    });

    test("the week view is seven days", () => {
        expect(weekDays(new Date(2026, 11, 14)).length).toBe(7);
    });

    test("the visible range ends at the start of the day after the last shown day", () => {
        const {start, end} = visibleRange(new Date(2026, 11, 14), "week");
        expect(isSameDay(start, new Date(2026, 11, 14))).toBe(true);
        expect(isSameDay(end, new Date(2026, 11, 21))).toBe(true);
    });

    test("addDays crosses month ends", () => {
        expect(isSameDay(addDays(new Date(2026, 11, 31), 1), new Date(2027, 0, 1))).toBe(true);
    });

    test("an event is on every day it overlaps", () => {
        const event = {
            start_date: new Date(2026, 11, 14, 22).toISOString(),
            end_date: new Date(2026, 11, 15, 2).toISOString(),
        };
        expect(eventIsOnDay(event, new Date(2026, 11, 13))).toBe(false);
        expect(eventIsOnDay(event, new Date(2026, 11, 14))).toBe(true);
        expect(eventIsOnDay(event, new Date(2026, 11, 15))).toBe(true);
        expect(eventIsOnDay(event, new Date(2026, 11, 16))).toBe(false);
    });

    test("local input values round trip", () => {
        const iso = new Date(2026, 11, 14, 9, 5).toISOString();
        expect(toLocalInputValue(iso)).toBe("2026-12-14T09:05");
        expect(fromLocalInputValue("2026-12-14T09:05")).toBe(iso);
    });
});
