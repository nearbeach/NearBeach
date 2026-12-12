import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {TodaysPlanner} from ".";
import {h, type SetupContext} from "vue";
import i18n from "@/i18n.ts";
import {useErrorStore} from "@/stores/error/error.ts";

// A render function, as the test build has no runtime template compiler
const components = {RouterLink: (_props: object, {slots}: SetupContext) => h("a", slots.default?.())};

function mockFetch(status: number, body: unknown) {
    return vi.spyOn(globalThis, "fetch").mockResolvedValue({
        status,
        statusText: "Broken",
        json: () => Promise.resolve(body),
    } as Response);
}

describe("TodaysPlanner", () => {
    beforeEach(() => setActivePinia(createPinia()));
    afterEach(() => vi.restoreAllMocks());

    test("it asks for the events of the user's day", async () => {
        const fetchMock = mockFetch(200, []);
        mount(TodaysPlanner, {global: {plugins: [i18n], components}});
        await flushPromises();

        const url = String(fetchMock.mock.calls[0]?.[0]);
        expect(url).toContain("/api/v1/planner_event/?start=");
        expect(fetchMock.mock.calls[0]?.[1]?.method).toBe("GET");
    });

    test("an empty day says nothing is booked", async () => {
        mockFetch(200, []);
        const wrapper = mount(TodaysPlanner, {global: {plugins: [i18n], components}});
        await flushPromises();

        expect(wrapper.text()).toContain("Nothing is booked for today");
    });

    test("booked events are listed with the object they are for", async () => {
        mockFetch(200, [{
            id: 1, title: "Write report", all_day: false,
            start_date: new Date(2026, 11, 14, 9).toISOString(),
            end_date: new Date(2026, 11, 14, 10).toISOString(),
            object_destination: "project", object_id: 2, object_title: "Big project",
        }, {
            id: 2, title: "Review item", all_day: true,
            start_date: new Date(2026, 11, 14).toISOString(),
            end_date: new Date(2026, 11, 15).toISOString(),
            object_destination: "requirement_item", object_id: 4, object_title: "Item four",
        }]);
        const wrapper = mount(TodaysPlanner, {global: {plugins: [i18n], components}});
        await flushPromises();

        const rows = wrapper.findAll("li");
        expect(rows.length).toBe(2);
        expect(rows[0]?.text()).toContain("Write report");
        expect(rows[0]?.find("a").text()).toBe("Big project");
        expect(rows[1]?.text()).toContain("All day");
        // Requirement items have no page, so no link
        expect(rows[1]?.find("a").exists()).toBe(false);
    });

    test("a failed load shows the error modal", async () => {
        mockFetch(500, {});
        mount(TodaysPlanner, {global: {plugins: [i18n], components}});
        await flushPromises();

        expect(useErrorStore().message).toBe("Broken");
        expect(useErrorStore().showErrorModal).toBe(true);
    });
});
