import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton, WlkSelect, WlkSwitch} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {ChangeTaskDetails} from ".";

function setup(rfcStatus: number, level: number) {
	useRequestForChangeStore().rfc = {id: 5, status: {value: rfcStatus, label: ""}} as never;
	usePermissionStore().currentObjectPermissions.currentObject = level;
	const store = useChangeTaskStore();
	store.parent_id = 5;
	store.task = {
		id: 7, assigned_user: {id: 2}, qa_user: {id: 3}, start_date: "2026-03-01T09:00:00Z",
		end_date: "2026-03-01T10:00:00Z", required_by: "Stakeholder(s)", is_downtime: false,
	} as never;
	vi.spyOn(globalThis, "fetch").mockResolvedValue({
		status: 200,
		json: () => Promise.resolve({potential_user_list: []}),
	} as Response);
	return store;
}

describe("ChangeTaskDetails", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("fills the form from the change task", async () => {
		setup(1, 2);
		const wrapper = mount(ChangeTaskDetails, {global: {plugins: [i18n]}});
		await flushPromises();

		const selects = wrapper.findAllComponents(WlkSelect);
		expect(selects[0]?.props("modelValue")).toBe(2);
		expect(selects[1]?.props("modelValue")).toBe(3);
		expect(wrapper.findComponent(WlkSwitch).props("modelValue")).toBe(false);
	});

	test("a draft can be edited and saved", async () => {
		const store = setup(1, 2);
		const spy = vi.spyOn(store, "patch").mockResolvedValue({status: 200, data: null});
		const wrapper = mount(ChangeTaskDetails, {global: {plugins: [i18n]}});
		await flushPromises();

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(spy).toHaveBeenCalledWith({
			assigned_user: 2, qa_user: 3, start_date: "2026-03-01T09:00:00Z", end_date: "2026-03-01T10:00:00Z",
			required_by: "Stakeholder(s)", is_downtime: false,
		});
		expect(wrapper.findComponent(WlkButton).text()).toBe("Updated");
	});

	test("it is read only once the request for change is submitted", async () => {
		setup(2, 2);
		const wrapper = mount(ChangeTaskDetails, {global: {plugins: [i18n]}});
		await flushPromises();

		expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
		expect(wrapper.findAllComponents(WlkSelect)[0]?.props("disabled")).toBe(true);
	});

	test("a 400 shows what was wrong", async () => {
		const store = setup(1, 2);
		vi.spyOn(store, "patch").mockResolvedValue({status: 400, data: {end_date: ["Too early"]}});
		const wrapper = mount(ChangeTaskDetails, {global: {plugins: [i18n]}});
		await flushPromises();

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("end_date: Too early");
	});
});
