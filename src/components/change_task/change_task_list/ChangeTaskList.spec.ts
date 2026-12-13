import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount, RouterLinkStub} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {ChangeTaskList} from ".";

const {pushMock} = vi.hoisted(() => ({pushMock: vi.fn()}));
vi.mock("vue-router", () => ({useRouter: () => ({push: pushMock})}));

const user = {id: 1, username: "admin", first_name: "Ad", last_name: "Min"};
const tasks = [
	{
		id: 7, title: "Back up", start_date: "2026-03-01T09:00:00Z", end_date: "2026-03-01T10:00:00Z",
		assigned_user: user, qa_user: user, status: {value: 1, label: "Draft"}, is_downtime: true, is_blocked: false, blocked_by: [],
	},
	{
		id: 8, title: "Restore", start_date: "2026-03-02T09:00:00Z", end_date: "2026-03-02T10:00:00Z",
		assigned_user: user, qa_user: user, status: {value: 1, label: "Draft"}, is_downtime: false, is_blocked: true,
		blocked_by: [{id: 7, title: "Back up", status: {value: 1, label: "Draft"}}],
	},
];

function setup(status = 1, level = 2) {
	const store = useRequestForChangeStore();
	store.rfc = {id: 5, status: {value: status, label: ""}} as never;
	usePermissionStore().currentObjectPermissions.currentObject = level;
}

function mountList() {
	return mount(ChangeTaskList, {
		global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub, ChangeTaskStatus: true}},
	});
}

describe("ChangeTaskList", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("loads and lists the change tasks of the request for change", async () => {
		setup();
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200, json: () => Promise.resolve(tasks)} as Response);

		const wrapper = mountList();
		await flushPromises();

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/change_task/");
		const rows = wrapper.findAll(".change-task-row");
		expect(rows).toHaveLength(2);
		expect(rows[0]?.text()).toContain("Back up");
		expect(rows[0]?.text()).toContain("Downtime scheduled");
		expect(rows[1]?.find(".blocked-by").text()).toContain("Back up");
	});

	test("an empty run sheet says so", async () => {
		setup();
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200, json: () => Promise.resolve([])} as Response);

		const wrapper = mountList();
		await flushPromises();

		expect(wrapper.find(".empty").exists()).toBe(true);
	});

	test("a failed load shows an error", async () => {
		setup();
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 500} as Response);

		const wrapper = mountList();
		await flushPromises();

		expect(wrapper.find(".error").exists()).toBe(true);
	});

	test("the new button opens the new change task page for a draft", async () => {
		setup();
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200, json: () => Promise.resolve([])} as Response);
		const wrapper = mountList();
		await flushPromises();

		await wrapper.findComponent(WlkButton).trigger("click");

		expect(pushMock).toHaveBeenCalledWith("/request_for_change/5/change_task/new");
	});

	test("there is no new button once submitted or for a read only user", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200, json: () => Promise.resolve([])} as Response);

		setup(2, 2);
		let wrapper = mountList();
		await flushPromises();
		expect(wrapper.findComponent(WlkButton).exists()).toBe(false);

		setActivePinia(createPinia());
		setup(1, 1);
		wrapper = mountList();
		await flushPromises();
		expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
	});
});
