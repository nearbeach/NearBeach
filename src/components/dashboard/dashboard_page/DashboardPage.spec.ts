// DashboardPage.spec.ts
import {afterEach, describe, test, expect, vi} from "vitest";
import {DashboardPage} from ".";
import {flushPromises, mount} from "@vue/test-utils";
import {nextTick} from "vue";
import i18n from "@/i18n.ts";

afterEach(() => {
    vi.restoreAllMocks();
});

describe("DashboardPage", () => {
    test("mounting component", () => {
        // Dashboard Page exists
        expect(DashboardPage).toBeTruthy();
    });
});

describe("DashboardPage - A11Y checks", () => {
    test("main title exists on page", async () => {
        // Mount the component
        const wrapper = mount(DashboardPage, {global: {plugins: [i18n]}});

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
        const wrapper = mount(DashboardPage, {global: {plugins: [i18n]}});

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

        const wrapper = mount(DashboardPage, {global: {plugins: [i18n]}});
        await flushPromises();

        expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/notification/active/?location=dashboard");
        expect(wrapper.find(".notification-banner").text()).toContain("Release");
    });

    test("shows nothing when the notifications can not be loaded", async () => {
        vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 500} as Response);

        const wrapper = mount(DashboardPage, {global: {plugins: [i18n]}});
        await flushPromises();

        expect(wrapper.find(".notification-banner").exists()).toBe(false);
        expect(wrapper.find("#main-title").exists()).toBe(true);
    });
});
