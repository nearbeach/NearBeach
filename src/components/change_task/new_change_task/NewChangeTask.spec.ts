import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount, RouterLinkStub} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton, WlkDatetime, WlkSelect, WlkTextInput} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {NewChangeTask} from ".";

const {pushMock} = vi.hoisted(() => ({pushMock: vi.fn()}));
vi.mock("@/router/router.ts", () => ({default: {push: pushMock}}));

function groupsResponse() {
	return {
		status: 200,
		json: () => Promise.resolve({potential_user_list: [{id: 2, username: "tl", first_name: "Team", last_name: "Leader"}]}),
	} as Response;
}

async function mountPage(level = 2) {
	usePermissionStore().maximumPermissions.request_for_change = level;
	const wrapper = mount(NewChangeTask, {
		props: {parentId: "5"},
		global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub}},
	});
	await flushPromises();
	return wrapper;
}

async function fillOut(wrapper: Awaited<ReturnType<typeof mountPage>>) {
	wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "Back up the database");
	const dates = wrapper.findAllComponents(WlkDatetime);
	dates[0]?.vm.$emit("update:modelValue", "2026-03-01T09:00:00Z");
	dates[1]?.vm.$emit("update:modelValue", "2026-03-01T10:00:00Z");
	const selects = wrapper.findAllComponents(WlkSelect);
	selects[0]?.vm.$emit("update:modelValue", 2);
	selects[1]?.vm.$emit("update:modelValue", 2);
	await wrapper.vm.$nextTick();
}

describe("NewChangeTask", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("loads the people of the request for change into both selects", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(groupsResponse());
		const wrapper = await mountPage();

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/groups/");
		for (const select of wrapper.findAllComponents(WlkSelect)) {
			expect(select.props("options")).toEqual([{value: 2, label: "Team Leader"}]);
		}
	});

	test("a user without edit permission goes to the forbidden page", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue(groupsResponse());
		await mountPage(1);

		expect(pushMock).toHaveBeenCalledWith({name: "forbidden"});
	});

	test("an incomplete form is not sent", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(groupsResponse());
		const wrapper = await mountPage();

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(fetchSpy).toHaveBeenCalledTimes(1);
		expect(useErrorStore().showErrorModal).toBe(true);
	});

	test("a filled out form posts the change task and opens it", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(groupsResponse())
			.mockResolvedValueOnce({status: 201, json: () => Promise.resolve({id: 9})} as Response);
		const wrapper = await mountPage();
		await fillOut(wrapper);

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		const init = fetchSpy.mock.calls[1]?.[1] as RequestInit;
		expect(fetchSpy.mock.calls[1]?.[0]).toBe("/api/v1/request_for_change/5/change_task/");
		expect(JSON.parse(init.body as string)).toEqual({
			title: "Back up the database",
			start_date: "2026-03-01T09:00:00Z",
			end_date: "2026-03-01T10:00:00Z",
			assigned_user: 2,
			qa_user: 2,
		});
		expect(pushMock).toHaveBeenCalledWith("/request_for_change/5/change_task/9");
	});

	test("a 400 stays on the page and shows the reason", async () => {
		vi.spyOn(globalThis, "fetch")
			.mockResolvedValueOnce(groupsResponse())
			.mockResolvedValueOnce({status: 400, json: () => Promise.resolve({end_date: ["Too early"]})} as Response);
		const wrapper = await mountPage();
		await fillOut(wrapper);

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(useErrorStore().message).toContain("Too early");
		expect(pushMock).not.toHaveBeenCalled();
	});

	test("a 403 goes to the forbidden page and a 404 to not found", async () => {
		for (const [status, name] of [[403, "forbidden"], [404, "not-found"]] as const) {
			setActivePinia(createPinia());
			vi.restoreAllMocks();
			pushMock.mockReset();
			vi.spyOn(globalThis, "fetch")
				.mockResolvedValueOnce(groupsResponse())
				.mockResolvedValueOnce({status} as Response);
			const wrapper = await mountPage();
			await fillOut(wrapper);

			await wrapper.findComponent(WlkButton).trigger("click");
			await flushPromises();

			expect(pushMock).toHaveBeenCalledWith({name});
		}
	});
});
