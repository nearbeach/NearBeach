import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton, WlkSelect} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {useObjectStore} from "@/stores/object/object.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {RfcDetails} from ".";

function setup(status: number, level: number) {
	const store = useRequestForChangeStore();
	store.rfc = {
		id: 5,
		status: {value: status, label: ""},
		type: {value: 2, label: "Medium"},
		priority: {value: 2, label: "Medium"},
		risk: {value: 3, label: "Moderate"},
		impact: {value: 2, label: "Medium"},
		lead: {id: 7},
		version_number: "1.0",
		implementation_start_date: null,
		implementation_end_date: null,
		implementation_release_date: null,
	} as never;
	useObjectStore().potential_user_list = [
		{id: 7, username: "lead", first_name: "Lee", last_name: "Der"},
	] as never;
	usePermissionStore().currentObjectPermissions.currentObject = level;
	return store;
}

describe("RfcDetails", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("fills the form from the request for change", () => {
		setup(1, 2);
		const wrapper = mount(RfcDetails, {global: {plugins: [i18n]}});

		const selects = wrapper.findAllComponents(WlkSelect);
		expect(selects[0]?.props("modelValue")).toBe(2); // type
		expect(selects[1]?.props("modelValue")).toBe(7); // lead
		expect(selects[1]?.props("options")).toEqual([{value: 7, label: "Lee Der"}]);
	});

	test("a draft saves every field", async () => {
		const store = setup(1, 2);
		const spy = vi.spyOn(store, "patch").mockResolvedValue({status: 200, data: null});
		const wrapper = mount(RfcDetails, {global: {plugins: [i18n]}});

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(spy).toHaveBeenCalledWith({
			type: 2, priority: 2, risk: 3, impact: 2, lead: 7, version_number: "1.0",
			implementation_start_date: null, implementation_end_date: null, implementation_release_date: null,
		});
	});

	test("after submitting only the lead can change", async () => {
		const store = setup(2, 2);
		const spy = vi.spyOn(store, "patch").mockResolvedValue({status: 200, data: null});
		const wrapper = mount(RfcDetails, {global: {plugins: [i18n]}});

		const selects = wrapper.findAllComponents(WlkSelect);
		expect(selects[0]?.props("disabled")).toBe(true);
		expect(selects[1]?.props("disabled")).toBe(false);

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(spy).toHaveBeenCalledWith({lead: 7});
	});

	test("a user without edit permission gets no save button", () => {
		setup(1, 1);
		const wrapper = mount(RfcDetails, {global: {plugins: [i18n]}});

		expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
	});

	test("a 400 shows what was wrong", async () => {
		const store = setup(1, 2);
		vi.spyOn(store, "patch").mockResolvedValue({status: 400, data: {implementation_end_date: ["Too early"]}});
		const wrapper = mount(RfcDetails, {global: {plugins: [i18n]}});

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("implementation_end_date: Too early");
	});
});
