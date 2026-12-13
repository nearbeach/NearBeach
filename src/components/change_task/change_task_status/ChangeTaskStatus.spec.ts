import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton} from "whelk-ui";
import i18n from "@/i18n.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {ChangeTaskStatus} from ".";

function task(status: number, isBlocked = false) {
	return {id: 7, status: {value: status, label: ""}, is_blocked: isBlocked} as never;
}

function mountStatus(status: number, rfcStatus = 4, level = 2, isBlocked = false) {
	usePermissionStore().currentObjectPermissions.currentObject = level;
	return mount(ChangeTaskStatus, {
		props: {task: task(status, isBlocked), rfcId: 5, rfcStatus},
		global: {plugins: [i18n]},
	});
}

function labels(wrapper: ReturnType<typeof mount>): string[] {
	return wrapper.findAllComponents(WlkButton).map((b) => b.text());
}

describe("ChangeTaskStatus", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("an approved task can be started once the request for change runs", () => {
		expect(labels(mountStatus(3))).toEqual(["Start / resume"]);
	});

	test("a started task can pause, go to QA, finish or fail", () => {
		expect(labels(mountStatus(4))).toEqual(["Pause", "Ready for QA", "Finish", "Mark as failed"]);
	});

	test("nothing shows while the request for change is not started", () => {
		expect(labels(mountStatus(3, 3))).toEqual([]);
	});

	test("nothing shows for a read only user or a blocked task", () => {
		expect(labels(mountStatus(3, 4, 1))).toEqual([]);
		expect(labels(mountStatus(3, 4, 2, true))).toEqual([]);
	});

	test("a start posts the new status and says it changed", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200} as Response);
		const wrapper = mountStatus(3);

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/v1/request_for_change/5/change_task/7/status/");
		expect(JSON.parse((fetchSpy.mock.calls[0]?.[1] as RequestInit).body as string)).toEqual({status: 4});
		expect(wrapper.emitted("changed")).toHaveLength(1);
	});

	test("finishing needs a second click to confirm", async () => {
		const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200} as Response);
		const wrapper = mountStatus(4);
		const finish = () => wrapper.findAllComponents(WlkButton)[2] as ReturnType<typeof wrapper.findComponent>;

		await finish().trigger("click");
		expect(fetchSpy).not.toHaveBeenCalled();
		expect(finish().text()).toBe("Click again to confirm");

		await finish().trigger("click");
		await flushPromises();
		expect(JSON.parse((fetchSpy.mock.calls[0]?.[1] as RequestInit).body as string)).toEqual({status: 5});
	});

	test("a refused move shows why and does not emit", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue({
			status: 400,
			json: () => Promise.resolve({status: ["Blocked"]}),
		} as Response);
		const wrapper = mountStatus(3);

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("Blocked");
		expect(wrapper.emitted("changed")).toBeUndefined();
	});

	test("a 403 says there is no permission", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 403} as Response);
		const wrapper = mountStatus(3);

		await wrapper.findComponent(WlkButton).trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("You do not have permission to do that");
	});
});
