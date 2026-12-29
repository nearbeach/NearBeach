import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {PlannerPage} from ".";
import i18n from "@/i18n.ts";
import {usePlannerStore} from "@/stores/planner/planner.ts";

function mountPage() {
    return mount(PlannerPage, {
        global: {plugins: [i18n], stubs: {teleport: true, PlannerEventModal: true}},
    });
}

describe("PlannerPage", () => {
    beforeEach(() => {
        setActivePinia(createPinia());
        vi.spyOn(globalThis, "fetch").mockResolvedValue({
            status: 200,
            statusText: "OK",
            json: () => Promise.resolve([]),
        } as Response);
    });
    afterEach(() => vi.restoreAllMocks());

    test("it has one main title and loads the visible range", async () => {
        const wrapper = mountPage();
        await flushPromises();

        expect(wrapper.findAll("h1").length).toBe(1);
        expect(wrapper.find("#main-title").text()).toBe("My Planner");
        expect(vi.mocked(globalThis.fetch).mock.calls.length).toBe(1);
    });

    test("next moves the calendar on and reloads", async () => {
        const wrapper = mountPage();
        await flushPromises();
        const store = usePlannerStore();
        const before = store.anchor.getMonth();

        await wrapper.find('button[aria-label="Next"]').trigger("click");
        await flushPromises();

        expect(store.anchor.getMonth()).not.toBe(before);
        expect(vi.mocked(globalThis.fetch).mock.calls.length).toBe(2);
    });

    test("the week button switches the view", async () => {
        const wrapper = mountPage();
        await flushPromises();

        const week = wrapper.findAll("button").find((button) => button.text() === "Week");
        await week?.trigger("click");
        await flushPromises();

        expect(usePlannerStore().mode).toBe("week");
        expect(wrapper.findAll("td").length).toBe(7);
    });

    test("clicking a day opens the booking modal", async () => {
        const wrapper = mountPage();
        await flushPromises();

        await wrapper.find(".planner-calendar--day").trigger("click");

        expect(usePlannerStore().showEventModal).toBe(true);
        expect(usePlannerStore().editingEvent).toBeNull();
    });
});
