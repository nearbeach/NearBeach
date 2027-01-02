import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton} from "whelk-ui";
import {PlannerEventModal} from ".";
import i18n from "@/i18n.ts";
import {usePlannerStore} from "@/stores/planner/planner.ts";
import type {PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";

const POTENTIAL = [{object_id: 2, object_title: "Big project", object_type: "project"}];

function mountModal() {
    return mount(PlannerEventModal, {
        props: {defaultDay: new Date(2026, 11, 14)},
        global: {plugins: [i18n]},
    });
}

describe("PlannerEventModal", () => {
    beforeEach(() => {
        setActivePinia(createPinia());
        vi.spyOn(globalThis, "fetch").mockResolvedValue({
            status: 200,
            statusText: "OK",
            json: () => Promise.resolve(POTENTIAL),
        } as Response);
    });
    afterEach(() => vi.restoreAllMocks());

    test("opening for a new event loads the objects and defaults to an hour on the chosen day", async () => {
        const wrapper = mountModal();
        usePlannerStore().openEventModal(null);
        await flushPromises();

        expect(String(vi.mocked(globalThis.fetch).mock.calls[0]?.[0])).toBe("/api/v1/data/potential_object_links/");
        expect(wrapper.text()).toContain("Book time");
        const inputs = wrapper.findAll('input[type="datetime-local"]');
        expect((inputs[0]?.element as HTMLInputElement).value).toBe("2026-12-14T09:00");
        expect((inputs[1]?.element as HTMLInputElement).value).toBe("2026-12-14T10:00");
    });

    test("save stays disabled until there is a title and an object", async () => {
        const wrapper = mountModal();
        usePlannerStore().openEventModal(null);
        await flushPromises();

        const save = wrapper.findAllComponents(WlkButton).find((button) => button.text() === "Save");
        expect(save?.attributes("disabled")).toBeDefined();
    });

    test("editing shows the event and offers delete", async () => {
        const wrapper = mountModal();
        usePlannerStore().openEventModal({
            id: 3, title: "Write report", notes: "n", all_day: false,
            start_date: new Date(2026, 11, 14, 9).toISOString(),
            end_date: new Date(2026, 11, 14, 11).toISOString(),
            object_destination: "project", object_id: 2, object_title: "Big project",
        } as PlannerEventInterface);
        await flushPromises();

        expect(wrapper.text()).toContain("Edit booked time");
        expect(wrapper.findAllComponents(WlkButton).some((button) => button.text() === "Delete")).toBe(true);
    });

    test("delete removes the event and closes the modal", async () => {
        const wrapper = mountModal();
        const store = usePlannerStore();
        store.openEventModal({id: 3, title: "x", start_date: "2026-12-14T09:00:00Z", end_date: "2026-12-14T10:00:00Z"} as PlannerEventInterface);
        await flushPromises();
        vi.mocked(globalThis.fetch).mockResolvedValue({status: 204, statusText: "", json: () => Promise.resolve({})} as Response);

        const del = wrapper.findAllComponents(WlkButton).find((button) => button.text() === "Delete");
        await del?.trigger("click");
        await flushPromises();

        expect(vi.mocked(globalThis.fetch).mock.calls.at(-1)?.[1]?.method).toBe("DELETE");
        expect(store.showEventModal).toBe(false);
    });

    test("close hides the modal", async () => {
        const wrapper = mountModal();
        const store = usePlannerStore();
        store.openEventModal(null);
        await flushPromises();

        const close = wrapper.findAllComponents(WlkButton).find((button) => button.text() === "Close");
        await close?.trigger("click");

        expect(store.showEventModal).toBe(false);
    });
    test("an event that could not reach the user's calendar says so", async () => {
        const wrapper = mountModal();
        usePlannerStore().openEventModal({
            id: 4, title: "Plan", notes: "", all_day: false,
            start_date: new Date(2026, 11, 14, 9).toISOString(),
            end_date: new Date(2026, 11, 14, 10).toISOString(),
            object_destination: "project", object_id: 2, object_title: "Big project",
            sync_status: {target: "google", status: "failed"},
        } as PlannerEventInterface);
        await flushPromises();

        const note = wrapper.find(".planner-event-modal--sync");
        expect(note.attributes("role")).toBe("alert");
        expect(note.text()).toContain("Could not be copied to your calendar");
    });

    test("no sync note is shown when calendar sync is off", async () => {
        const wrapper = mountModal();
        usePlannerStore().openEventModal(null);
        await flushPromises();

        expect(wrapper.find(".planner-event-modal--sync").exists()).toBe(false);
    });
});
