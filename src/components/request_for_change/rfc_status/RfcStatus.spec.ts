import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import i18n from "@/i18n.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {RfcStatusComponent} from ".";

function setStatus(value: number, label: string, level = 2) {
	const store = useRequestForChangeStore();
	store.rfc = {id: 5, status: {value, label}} as never;
	usePermissionStore().currentObjectPermissions.currentObject = level;
	return store;
}

function buttons(wrapper: ReturnType<typeof mount>): string[] {
	return wrapper.findAll("button").map((b) => b.text());
}

describe("RfcStatus", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("a draft shows its status and a submit button", () => {
		setStatus(1, "Draft");
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		expect(wrapper.find(".current-status").text()).toBe("Draft");
		expect(buttons(wrapper)).toEqual(["Submit for approval"]);
	});

	test("a read only user gets no buttons", () => {
		setStatus(1, "Draft", 1);
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		expect(buttons(wrapper)).toEqual([]);
	});

	test("a started request for change can be paused, sent to QA, finished or failed", () => {
		setStatus(4, "Started");
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		expect(buttons(wrapper)).toEqual(["Pause", "Ready for QA", "Finish", "Mark as failed"]);
	});

	test("approve and reject only show for a group leader while waiting", () => {
		const store = setStatus(2, "Waiting for approval");
		store.approvals = [{group_approval_id: 1, can_approve: true, approval: {value: 1, label: "Waiting"}, group: {id: 1, name: "QA"}}] as never;
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		expect(buttons(wrapper)).toEqual(["Approve", "Reject", "Back to draft"]);
		expect(wrapper.find(".approvals").text()).toContain("QA");
	});

	test("someone who does not lead a group cannot approve", () => {
		const store = setStatus(2, "Waiting for approval");
		store.approvals = [{group_approval_id: 1, can_approve: false, approval: {value: 1, label: "Waiting"}, group: {id: 1, name: "QA"}}] as never;
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		expect(buttons(wrapper)).toEqual(["Back to draft"]);
	});

	test("a failed submit lists the fields that are missing", async () => {
		const store = setStatus(1, "Draft");
		vi.spyOn(store, "submit").mockResolvedValue({status: 400, data: {test_plan: ["Fill it in"], lead: ["Fill it in"]}});
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		await wrapper.find("button").trigger("click");
		await flushPromises();

		const text = wrapper.text();
		expect(text).toContain("Test plan: Fill it in");
		expect(text).toContain("Change lead: Fill it in");
	});

	test("a 403 tells the user they have no permission", async () => {
		const store = setStatus(1, "Draft");
		vi.spyOn(store, "submit").mockResolvedValue({status: 403, data: null});
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		await wrapper.find("button").trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("You do not have permission to do that");
	});

	test("a status button asks the store to change status", async () => {
		const store = setStatus(3, "Approved");
		const spy = vi.spyOn(store, "changeStatus").mockResolvedValue({status: 200, data: null});
		const wrapper = mount(RfcStatusComponent, {global: {plugins: [i18n]}});

		await wrapper.find("button").trigger("click");

		expect(spy).toHaveBeenCalledWith(4);
	});
});
