import {describe, expect, test} from "vitest";
import {mount} from "@vue/test-utils";
import {PlannerCalendar} from ".";
import i18n from "@/i18n.ts";
import type {PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";

const EVENT = {
    id: 5,
    title: "Write report",
    start_date: new Date(2026, 11, 14, 9).toISOString(),
    end_date: new Date(2026, 11, 14, 10).toISOString(),
    all_day: false,
} as PlannerEventInterface;

function mountCalendar(mode: "month" | "week") {
    return mount(PlannerCalendar, {
        props: {anchor: new Date(2026, 11, 14), events: [EVENT], mode},
        global: {plugins: [i18n]},
    });
}

describe("PlannerCalendar", () => {
    test("the month view is a grid of 42 days", () => {
        const wrapper = mountCalendar("month");
        expect(wrapper.find("table").attributes("role")).toBe("grid");
        expect(wrapper.findAll("td").length).toBe(42);
        expect(wrapper.findAll("th").length).toBe(7);
    });

    test("the week view shows seven days", () => {
        expect(mountCalendar("week").findAll("td").length).toBe(7);
    });

    test("an event shows on its day only", () => {
        const wrapper = mountCalendar("month");
        expect(wrapper.findAll(".planner-calendar--event").length).toBe(1);
        expect(wrapper.find(".planner-calendar--event").text()).toContain("Write report");
    });

    test("clicking a day asks to book time on it", async () => {
        const wrapper = mountCalendar("month");
        await wrapper.find(".planner-calendar--day").trigger("click");
        expect(wrapper.emitted("select-day")?.length).toBe(1);
    });

    test("clicking an event selects it", async () => {
        const wrapper = mountCalendar("month");
        await wrapper.find(".planner-calendar--event").trigger("click");
        expect(wrapper.emitted("select-event")?.[0]).toEqual([EVENT]);
    });

    test("every day button has an accessible name", () => {
        const wrapper = mountCalendar("week");
        for (const button of wrapper.findAll(".planner-calendar--day")) {
            expect(button.attributes("aria-label")).toContain("2026");
        }
    });
});
