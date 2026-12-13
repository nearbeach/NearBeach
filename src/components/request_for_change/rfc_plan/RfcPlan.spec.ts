import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton, WlkRichText} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {RfcPlan} from ".";

function setup(status: number, level: number) {
	const store = useRequestForChangeStore();
	store.rfc = {id: 5, status: {value: status, label: ""}, test_plan: "<p>Plan</p>"} as never;
	usePermissionStore().currentObjectPermissions.currentObject = level;
	return store;
}

describe("RfcPlan", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
		vi.useRealTimers();
	});

	test("shows the stored text and a save button for a draft the user can edit", () => {
		setup(1, 2);
		const wrapper = mount(RfcPlan, {props: {field: "test_plan"}, global: {plugins: [i18n]}});

		expect(wrapper.findComponent(WlkRichText).props("modelValue")).toBe("<p>Plan</p>");
		expect(wrapper.findComponent(WlkButton).text()).toBe("Update");
	});

	test("is read only once the request for change has been submitted", () => {
		setup(2, 2);
		const wrapper = mount(RfcPlan, {props: {field: "test_plan"}, global: {plugins: [i18n]}});

		expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
		expect(wrapper.findComponent(WlkRichText).props("readOnly")).toBe(true);
	});

	test("is read only for a user without edit permission", () => {
		setup(1, 1);
		const wrapper = mount(RfcPlan, {props: {field: "test_plan"}, global: {plugins: [i18n]}});

		expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
	});

	test("saving patches just that field", async () => {
		const store = setup(1, 2);
		const spy = vi.spyOn(store, "patch").mockResolvedValue({status: 200, data: null});
		const wrapper = mount(RfcPlan, {props: {field: "test_plan"}, global: {plugins: [i18n]}});
		wrapper.findComponent(WlkRichText).vm.$emit("update:modelValue", "<p>New</p>");
		await wrapper.vm.$nextTick();

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(spy).toHaveBeenCalledWith({test_plan: "<p>New</p>"});
		expect(wrapper.findComponent(WlkButton).text()).toBe("Updated");
	});
});
