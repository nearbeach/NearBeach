/* eslint-disable @typescript-eslint/no-non-null-assertion */
import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import i18n from "@/i18n.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {NewSprint} from ".";

const {pushMock, routeMock} = vi.hoisted(() => ({pushMock: vi.fn(), routeMock: {query: {} as Record<string, string>}}));
vi.mock("@/router/router.ts", () => ({default: {push: pushMock}}));
vi.mock("vue-router", async (importOriginal) => ({
	...(await importOriginal<typeof import("vue-router")>()),
	useRoute: () => routeMock,
}));

function mockFetch(status: number, body: unknown) {
	return vi.spyOn(globalThis, "fetch").mockResolvedValue({
		status, statusText: "Nope", json: () => Promise.resolve(body),
	} as Response);
}

async function fillIn(wrapper: ReturnType<typeof mount>, end = "2030-01-14") {
	await wrapper.find("#new-sprint-title").setValue("Sprint one");
	await wrapper.find("#new-sprint-parent-id").setValue("3");
	await wrapper.find("#new-sprint-start").setValue("2030-01-01");
	await wrapper.find("#new-sprint-end").setValue(end);
}

const createButton = (wrapper: ReturnType<typeof mount>) =>
	wrapper.findAll("button").find((b) => b.text() === "Create sprint")!;

describe("NewSprint", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
		routeMock.query = {};
	});
	afterEach(() => vi.restoreAllMocks());

	test("the create button waits for every field", async () => {
		const wrapper = mount(NewSprint, {global: {plugins: [i18n]}});
		expect(createButton(wrapper).attributes("disabled")).toBeDefined();

		await fillIn(wrapper);
		expect(createButton(wrapper).attributes("disabled")).toBeUndefined();
	});

	test("an end date before the start date keeps the button disabled", async () => {
		const wrapper = mount(NewSprint, {global: {plugins: [i18n]}});
		await fillIn(wrapper, "2029-12-01");

		expect(createButton(wrapper).attributes("disabled")).toBeDefined();
	});

	test("a requirement in the url pre-fills the parent", () => {
		routeMock.query = {requirement: "7"};
		const wrapper = mount(NewSprint, {global: {plugins: [i18n]}});

		expect((wrapper.find("#new-sprint-parent-type").element as HTMLSelectElement).value).toBe("requirement");
		expect((wrapper.find("#new-sprint-parent-id").element as HTMLInputElement).value).toBe("7");
	});

	test("creating posts the sprint and opens it", async () => {
		const fetchMock = mockFetch(201, {id: 9});
		const wrapper = mount(NewSprint, {global: {plugins: [i18n]}});
		await fillIn(wrapper);
		await createButton(wrapper).trigger("click");
		await flushPromises();

		const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
		expect(url).toBe("/api/v1/sprint/");
		expect(init.method).toBe("POST");
		expect(JSON.parse(init.body as string)).toEqual({
			title: "Sprint one", project: 3, start_date: "2030-01-01T00:00:00Z", end_date: "2030-01-14T23:59:59Z",
		});
		expect(pushMock).toHaveBeenCalledWith("/sprint/9");
	});

	test("a 400 shows the message, a 403 goes to forbidden and anything else to the server error page", async () => {
		mockFetch(400, "No duplicated sprints please");
		const wrapper = mount(NewSprint, {global: {plugins: [i18n]}});
		await fillIn(wrapper);
		await createButton(wrapper).trigger("click");
		await flushPromises();
		expect(useErrorStore().showErrorModal).toBe(true);
		expect(pushMock).not.toHaveBeenCalled();

		for (const [status, target] of [[403, {name: "forbidden"}], [500, {name: "server-error"}]] as const) {
			vi.restoreAllMocks();
			pushMock.mockReset();
			mockFetch(status, {});
			await createButton(wrapper).trigger("click");
			await flushPromises();
			expect(pushMock).toHaveBeenCalledWith(target);
		}
	});

	test("a field error from the server is shown as plain text", async () => {
		mockFetch(400, {project: ["A sprint needs exactly one parent."]});
		const wrapper = mount(NewSprint, {global: {plugins: [i18n]}});
		await fillIn(wrapper);
		await createButton(wrapper).trigger("click");
		await flushPromises();

		expect(useErrorStore().message).toBe("A sprint needs exactly one parent.");
	});
});
