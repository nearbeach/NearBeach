import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {createPinia, setActivePinia} from "pinia";
import {usePlannerStore} from "@/stores/planner/planner.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";

const EVENT = {id: 1, title: "Focus"} as PlannerEventInterface;

function mockFetch(status: number, body: unknown = {}) {
    return vi.spyOn(globalThis, "fetch").mockResolvedValue({
        status,
        statusText: "Status text",
        json: () => Promise.resolve(body),
    } as Response);
}

describe("planner store", () => {
    beforeEach(() => setActivePinia(createPinia()));
    afterEach(() => vi.restoreAllMocks());

    test("loading events asks for the visible range and stores the result", async () => {
        const fetchMock = mockFetch(200, [EVENT]);
        const store = usePlannerStore();
        store.anchor = new Date(2026, 11, 14);

        await store.loadEvents();

        const url = String(fetchMock.mock.calls[0]?.[0]);
        expect(url).toContain("/api/v1/planner_event/?start=");
        expect(url).toContain("&end=");
        expect(store.events).toEqual([EVENT]);
        expect(store.isLoading).toBe(false);
    });

    test("a failed load shows the error modal", async () => {
        mockFetch(500);
        const store = usePlannerStore();

        await store.loadEvents();

        expect(useErrorStore().message).toBe("Status text");
        expect(useErrorStore().showErrorModal).toBe(true);
    });

    test("saving a new event posts then reloads", async () => {
        const fetchMock = mockFetch(201, []);
        const store = usePlannerStore();

        const saved = await store.saveEvent({title: "Focus", project: 2});

        expect(saved).toBe(true);
        expect(fetchMock.mock.calls[0]?.[1]?.method).toBe("POST");
        expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual({title: "Focus", project: 2});
        expect(fetchMock.mock.calls[1]?.[1]?.method).toBe("GET");
    });

    test("saving an edited event patches it", async () => {
        const fetchMock = mockFetch(200, []);
        const store = usePlannerStore();
        store.openEventModal(EVENT);

        await store.saveEvent({title: "Renamed"});

        expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/v1/planner_event/1/");
        expect(fetchMock.mock.calls[0]?.[1]?.method).toBe("PATCH");
    });

    test("a 400 shows the field errors and reports failure", async () => {
        mockFetch(400, {end_date: ["The end must be after the start"]});
        const store = usePlannerStore();

        expect(await store.saveEvent({title: "Focus"})).toBe(false);
        expect(useErrorStore().message).toBe("The end must be after the start");
    });

    test("deleting removes the event from the list", async () => {
        mockFetch(204);
        const store = usePlannerStore();
        store.events = [EVENT];

        expect(await store.deleteEvent(1)).toBe(true);
        expect(store.events).toEqual([]);
    });

    test("a failed delete keeps the event", async () => {
        mockFetch(404);
        const store = usePlannerStore();
        store.events = [EVENT];

        expect(await store.deleteEvent(1)).toBe(false);
        expect(store.events).toEqual([EVENT]);
    });

    test("stepping moves a month or a week", () => {
        const store = usePlannerStore();
        store.anchor = new Date(2026, 11, 14);

        store.step(1);
        expect(store.anchor.getMonth()).toBe(0);

        store.mode = "week";
        store.anchor = new Date(2026, 11, 14);
        store.step(-1);
        expect(store.anchor.getDate()).toBe(7);
    });
});
