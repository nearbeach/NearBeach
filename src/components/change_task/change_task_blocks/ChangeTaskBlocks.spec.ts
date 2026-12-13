import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount, RouterLinkStub} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton, WlkSelect} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {ChangeTaskBlocks} from ".";

const others = [{id: 7, title: "This"}, {id: 8, title: "Backup"}, {id: 9, title: "Restore"}];

function setup(rfcStatus = 1, level = 2) {
	useRequestForChangeStore().rfc = {id: 5, status: {value: rfcStatus, label: ""}} as never;
	usePermissionStore().currentObjectPermissions.currentObject = level;
	const store = useChangeTaskStore();
	store.parent_id = 5;
	store.task = {id: 7, blocked_by: [{id: 8, title: "Backup", status: {value: 1, label: "Draft"}}]} as never;
	vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200, json: () => Promise.resolve(others)} as Response);
	return store;
}

function mountBlocks() {
	return mount(ChangeTaskBlocks, {global: {plugins: [i18n], stubs: {RouterLink: RouterLinkStub}}});
}

describe("ChangeTaskBlocks", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("lists the change tasks that block this one", async () => {
		setup();
		const wrapper = mountBlocks();
		await flushPromises();

		expect(wrapper.find("li").text()).toContain("Backup");
		expect(wrapper.find("li").text()).toContain("Draft");
	});

	test("only offers change tasks that are not this one and do not already block it", async () => {
		setup();
		const wrapper = mountBlocks();
		await flushPromises();

		expect(wrapper.findComponent(WlkSelect).props("options")).toEqual([{value: 9, label: "Restore"}]);
	});

	test("adding a block asks the store", async () => {
		const store = setup();
		const spy = vi.spyOn(store, "addBlock").mockResolvedValue({status: 201, data: null});
		const wrapper = mountBlocks();
		await flushPromises();
		wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", 9);
		await wrapper.vm.$nextTick();

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(spy).toHaveBeenCalledWith(9);
	});

	test("a refused block shows the reason", async () => {
		const store = setup();
		vi.spyOn(store, "addBlock").mockResolvedValue({status: 400, data: {blocked_by: ["Loop"]}});
		const wrapper = mountBlocks();
		await flushPromises();
		wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", 9);
		await wrapper.vm.$nextTick();

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("Loop");
	});

	test("removing a block asks the store", async () => {
		const store = setup();
		const spy = vi.spyOn(store, "removeBlock").mockResolvedValue({status: 204, data: null});
		const wrapper = mountBlocks();
		await flushPromises();

		await wrapper.find("button.remove").trigger("click");

		expect(spy).toHaveBeenCalledWith(8);
	});

	test("there are no controls once the request for change is submitted", async () => {
		setup(2, 2);
		const wrapper = mountBlocks();
		await flushPromises();

		expect(wrapper.find("button.remove").exists()).toBe(false);
		expect(wrapper.findComponent(WlkSelect).exists()).toBe(false);
	});
});
