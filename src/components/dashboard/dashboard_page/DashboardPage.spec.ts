// DashboardPage.spec.ts
import {describe, test, expect, vi, beforeEach, afterEach} from "vitest";
import {DashboardPage} from ".";
import {flushPromises, mount} from "@vue/test-utils";
import {nextTick} from "vue";
import {h, type SetupContext} from "vue";
import i18n from "@/i18n.ts";
import {createPinia, setActivePinia} from "pinia";

// The dashboard hosts the planner widget, which loads its data and links to routes
// A render function, as the test build has no runtime template compiler
const components = {RouterLink: (_props: object, {slots}: SetupContext) => h("a", slots.default?.())};

beforeEach(() => {
    setActivePinia(createPinia());
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
        status: 200,
        statusText: "OK",
        json: () => Promise.resolve([]),
    } as Response);
});

afterEach(() => {
    vi.restoreAllMocks();
});

describe("DashboardPage", () => {
    test("mounting component", () => {
        // Dashboard Page exists
        expect(DashboardPage).toBeTruthy();
    });
});

describe("DashboardPage - widgets", () => {
    test("shows today's planner", async () => {
        const wrapper = mount(DashboardPage, {global: {plugins: [i18n], components}});
        await flushPromises();

        expect(wrapper.text()).toContain("Today's planner");
    });
});

describe("DashboardPage - A11Y checks", () => {
    test("main title exists on page", async () => {
        // Mount the component
        const wrapper = mount(DashboardPage, {global: {plugins: [i18n], components}});

        // Wait for all promises to be completed
        await flushPromises();
        await nextTick();

        // Make sure there is only 1 <h1>, and one "main-title"
        const h1_elements = wrapper.findAll("h1");
        const main_title_elements = wrapper.findAll("#main-title");
        expect(h1_elements.length).toBe(1);
        expect(main_title_elements.length).toBe(1);
    });

    test("main title contains text", async () => {
        // Mount the component
        const wrapper = mount(DashboardPage, {global: {plugins: [i18n], components}});

        // Wait for all promises to be completed
        await flushPromises();
        await nextTick();

        // Make sure main-title contains text
        const main_title = wrapper.find("#main-title");
        expect(main_title.text()).not.toBe("");
    });
});


describe("DashboardPage - notifications", () => {
    test("shows the active dashboard notifications", async () => {
        const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({
            status: 200,
            json: () => Promise.resolve([{id: 1, header: "Release", message: "Friday"}]),
        } as Response);

        const wrapper = mount(DashboardPage, {global: {plugins: [i18n], components}});
        await flushPromises();

        // The planner widget fetches too, so look the notification call up by its URL
        const urls = fetchSpy.mock.calls.map((call) => call[0]);
        expect(urls).toContain("/api/v1/notification/active/?location=dashboard");
        expect(wrapper.find(".notification-banner").text()).toContain("Release");
    });

    test("shows nothing when the notifications can not be loaded", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 500} as Response);

        const wrapper = mount(DashboardPage, {global: {plugins: [i18n], components}});
        await flushPromises();

        expect(wrapper.find(".notification-banner").exists()).toBe(false);
        expect(wrapper.find("#main-title").exists()).toBe(true);
    });
});
