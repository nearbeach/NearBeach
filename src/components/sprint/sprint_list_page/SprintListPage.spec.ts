/* eslint-disable @typescript-eslint/no-non-null-assertion */
import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount, RouterLinkStub} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import i18n from "@/i18n.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {SprintListPage} from ".";

const {pushMock} = vi.hoisted(() => ({pushMock: vi.fn()}));
vi.mock("@/router/router.ts", () => ({default: {push: pushMock}}));

const sprint = {
	id: 4, title: "Sprint four", status: "Current", parent_destination: "project", parent_id: 1,
	parent_title: "Project one", total_story_points: 10, completed_story_points: 4,
	start_date: "2030-01-01T00:00:00Z", end_date: "2030-01-14T00:00:00Z",
};

function mockFetch(status: number, body: unknown) {
	return vi.spyOn(globalThis, "fetch").mockResolvedValue({
		status, statusText: "Nope", json: () => Promise.resolve(body),
	} as Response);
}

function mountPage() {
	return mount(SprintListPage, {global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub}}});
}

describe("SprintListPage", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
	});
	afterEach(() => vi.restoreAllMocks());

	test("sprints are listed with their status, parent and points", async () => {
		const fetchMock = mockFetch(200, {next: null, results: [sprint]});
		const wrapper = mountPage();
		await flushPromises();

		expect(String(fetchMock.mock.calls[0][0])).toContain("/api/v1/sprint/");
		expect(wrapper.text()).toContain("Sprint four");
		expect(wrapper.text()).toContain("Current");
		expect(wrapper.text()).toContain("Project one");
		expect(wrapper.text()).toContain("4 of 10 points");
		expect(wrapper.findComponent(RouterLinkStub).props("to")).toBe("/sprint/4");
	});

	test("an empty list says so", async () => {
		mockFetch(200, {next: null, results: []});
		const wrapper = mountPage();
		await flushPromises();

		expect(wrapper.text()).toContain("No sprints found.");
	});

	test("ticking include finished asks for finished sprints too", async () => {
		const fetchMock = mockFetch(200, {next: null, results: []});
		const wrapper = mountPage();
		await flushPromises();

		await wrapper.find("input[type=checkbox]").setValue(true);
		await flushPromises();

		expect(String(fetchMock.mock.calls[1][0])).toContain("include_closed=true");
	});

	test("load more adds the next page to the list", async () => {
		const fetchMock = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce({status: 200, json: () => Promise.resolve({next: "/api/v1/sprint/?page=2", results: [sprint]})} as Response)
			.mockResolvedValueOnce({status: 200, json: () => Promise.resolve({next: null, results: [{...sprint, id: 5, title: "Sprint five"}]})} as Response);
		const wrapper = mountPage();
		await flushPromises();

		await wrapper.findAll("button").find((b) => b.text() === "Load more")!.trigger("click");
		await flushPromises();

		expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/sprint/?page=2");
		expect(wrapper.text()).toContain("Sprint four");
		expect(wrapper.text()).toContain("Sprint five");
	});

	test("a 403 goes to the forbidden page and other errors to the server error page", async () => {
		mockFetch(403, {});
		mountPage();
		await flushPromises();
		expect(pushMock).toHaveBeenCalledWith({name: "forbidden"});

		vi.restoreAllMocks();
		pushMock.mockReset();
		mockFetch(500, {});
		mountPage();
		await flushPromises();
		expect(useErrorStore().message).toBe("Nope");
		expect(pushMock).toHaveBeenCalledWith({name: "server-error"});
	});
});
