/* eslint-disable @typescript-eslint/no-non-null-assertion */
import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount, RouterLinkStub} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import i18n from "@/i18n.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {SprintPage} from ".";

const {pushMock} = vi.hoisted(() => ({pushMock: vi.fn()}));
vi.mock("@/router/router.ts", () => ({default: {push: pushMock}}));
vi.mock("vue-router", async (importOriginal) => ({
	...(await importOriginal<typeof import("vue-router")>()),
	useRoute: () => ({params: {id: "5"}, query: {}}),
}));

const sprint = (over = {}) => ({
	id: 5, title: "Sprint five", status: "Draft", total_story_points: 8, completed_story_points: 2, user_level: 4,
	start_date: "2030-01-01T00:00:00Z", end_date: "2030-01-11T00:00:00Z",
	project: {id: 3, title: "Project three"}, requirement: null,
	members: [{
		sprint_object_assignment_id: 7, object_type: "task", object_id: 9, title: "Write tests", status_id: 1,
		status: "New", higher_order_status: "Normal", story_point: 3,
		start_date: "2030-01-02T00:00:00Z", end_date: "2030-01-04T00:00:00Z",
	}], ...over,
});

function respond(status: number, body: unknown = {}) {
	return {status, statusText: "Nope", json: () => Promise.resolve(body)} as Response;
}

async function mountPage(data = sprint()) {
	const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(200, data));
	const wrapper = mount(SprintPage, {global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub}}});
	await flushPromises();
	return {fetchMock, wrapper};
}

const button = (wrapper: ReturnType<typeof mount>, text: string) =>
	wrapper.findAll("button").find((b) => b.text() === text)!;

describe("SprintPage", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
	});
	afterEach(() => vi.restoreAllMocks());

	test("the sprint, its parent, points and members are shown", async () => {
		const {fetchMock, wrapper} = await mountPage();

		expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/sprint/5/");
		expect(wrapper.text()).toContain("Sprint five");
		expect(wrapper.text()).toContain("Draft");
		expect(wrapper.text()).toContain("2 of 8 story points");
		expect(wrapper.text()).toContain("Write tests");
		expect(wrapper.findComponent(RouterLinkStub).props("to")).toBe("/project/3");
		expect(wrapper.find("progress").attributes("value")).toBe("25");
	});

	test("only the action that fits the status is offered", async () => {
		expect((await mountPage()).wrapper.text()).toContain("Start sprint");
		expect((await mountPage(sprint({status: "Current"}))).wrapper.text()).toContain("Finish sprint");

		const finished = (await mountPage(sprint({status: "Finished"}))).wrapper;
		expect(finished.text()).not.toContain("Start sprint");
		expect(finished.text()).not.toContain("Finish sprint");
		expect(finished.text()).not.toContain("Delete sprint");
	});

	test("starting the sprint posts and reloads it", async () => {
		const {fetchMock, wrapper} = await mountPage();
		await button(wrapper, "Start sprint").trigger("click");
		await flushPromises();

		const [url, init] = fetchMock.mock.calls[1] as [string, RequestInit];
		expect(url).toBe("/api/v1/sprint/5/start/");
		expect(init.method).toBe("POST");
		expect(fetchMock.mock.calls[2][0]).toBe("/api/v1/sprint/5/");
	});

	test("delete needs a second click and then returns to the parent", async () => {
		const {fetchMock, wrapper} = await mountPage();
		await button(wrapper, "Delete sprint").trigger("click");
		expect(fetchMock).toHaveBeenCalledTimes(1);

		fetchMock.mockResolvedValue(respond(204));
		await button(wrapper, "Click again to delete").trigger("click");
		await flushPromises();

		expect((fetchMock.mock.calls[1][1] as RequestInit).method).toBe("DELETE");
		expect(pushMock).toHaveBeenCalledWith("/project/3");
	});

	test("editing saves the new title and dates", async () => {
		const {fetchMock, wrapper} = await mountPage();
		await button(wrapper, "Edit sprint").trigger("click");
		await wrapper.find("#edit-sprint-title").setValue("Renamed");
		await button(wrapper, "Save").trigger("click");
		await flushPromises();

		const [url, init] = fetchMock.mock.calls[1] as [string, RequestInit];
		expect(url).toBe("/api/v1/sprint/5/");
		expect(init.method).toBe("PATCH");
		expect(JSON.parse(init.body as string)).toEqual({
			title: "Renamed", start_date: "2030-01-01T00:00:00Z", end_date: "2030-01-11T23:59:59Z",
		});
	});

	test("removing a member and moving a task's dates call the right endpoints", async () => {
		const {fetchMock, wrapper} = await mountPage();
		await button(wrapper, "Remove").trigger("click");
		await flushPromises();
		expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/sprint/5/member/7/");
		expect((fetchMock.mock.calls[1][1] as RequestInit).method).toBe("DELETE");

		fetchMock.mockClear();
		await wrapper.findAll("input[type=date]")[1].setValue("2030-01-08");
		await flushPromises();
		expect(fetchMock.mock.calls[0][0]).toBe("/api/v1/task/9/");
		expect(JSON.parse((fetchMock.mock.calls[0][1] as RequestInit).body as string)).toEqual({
			start_date: "2030-01-02T00:00:00Z", end_date: "2030-01-08T23:59:59Z",
		});
	});

	test("a missing sprint goes to not found and a refusal to forbidden", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(404));
		mount(SprintPage, {global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub}}});
		await flushPromises();
		expect(pushMock).toHaveBeenCalledWith({name: "not-found"});

		vi.restoreAllMocks();
		vi.spyOn(globalThis, "fetch").mockResolvedValue(respond(403));
		mount(SprintPage, {global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub}}});
		await flushPromises();
		expect(pushMock).toHaveBeenCalledWith({name: "forbidden"});
	});

	test("a user who can only read sees no way to change the sprint", async () => {
		const {wrapper} = await mountPage(sprint({user_level: 1}));

		expect(wrapper.text()).toContain("Sprint five");
		expect(wrapper.text()).toContain("Write tests");
		expect(wrapper.text()).not.toContain("Start sprint");
		expect(wrapper.text()).not.toContain("Edit sprint");
		expect(wrapper.text()).not.toContain("Delete sprint");
		expect(wrapper.text()).not.toContain("Remove");
		expect(wrapper.find(".add-member").exists()).toBe(false);
		expect(wrapper.find("input[type=date]").attributes("disabled")).toBeDefined();
	});

	test("a field error from the server is shown as plain text", async () => {
		const {fetchMock, wrapper} = await mountPage();
		fetchMock.mockResolvedValue(respond(400, {end_date: ["The end date can not be before the start date."]}));
		await button(wrapper, "Edit sprint").trigger("click");
		await button(wrapper, "Save").trigger("click");
		await flushPromises();

		expect(useErrorStore().message).toBe("The end date can not be before the start date.");
	});
});
