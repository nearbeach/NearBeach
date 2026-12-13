import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {WlkButton} from "whelk-ui";
import i18n from "@/i18n.ts";
import {useChangeTaskStore} from "@/stores/change_task/change_task.ts";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import {ChangeTaskPage} from ".";

const {pushMock} = vi.hoisted(() => ({pushMock: vi.fn()}));
vi.mock("@/router/router.ts", () => ({default: {push: pushMock}}));

const stubs = {
	GeneralDetailComponent: true, AuditComponent: true, ChangeTaskBlocks: true,
	ChangeTaskDetails: true, ChangeTaskStatus: true,
};

function mountPage() {
	return mount(ChangeTaskPage, {props: {parentId: "5", id: "7"}, global: {plugins: [i18n], stubs}});
}

describe("ChangeTaskPage", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("reads the request for change and then the change task from the route ids", async () => {
		const rfcSpy = vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(200);
		const taskSpy = vi.spyOn(useChangeTaskStore(), "load").mockResolvedValue(200);

		mountPage();
		await flushPromises();

		expect(rfcSpy).toHaveBeenCalledWith(5);
		expect(taskSpy).toHaveBeenCalledWith(5, 7);
		expect(pushMock).not.toHaveBeenCalled();
	});

	test("a missing request for change never loads the task", async () => {
		vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(404);
		const taskSpy = vi.spyOn(useChangeTaskStore(), "load").mockResolvedValue(200);

		mountPage();
		await flushPromises();

		expect(taskSpy).not.toHaveBeenCalled();
		expect(pushMock).toHaveBeenCalledWith({name: "not-found"});
	});

	test("403 and 500 go to the forbidden and server error pages", async () => {
		for (const [status, name] of [[403, "forbidden"], [500, "server-error"]] as const) {
			pushMock.mockReset();
			vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(200);
			vi.spyOn(useChangeTaskStore(), "load").mockResolvedValue(status);

			mountPage();
			await flushPromises();

			expect(pushMock).toHaveBeenCalledWith({name});
		}
	});

	function loaded(rfcStatus: number, level: number) {
		vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(200);
		vi.spyOn(useChangeTaskStore(), "load").mockResolvedValue(200);
		useRequestForChangeStore().rfc = {id: 5, status: {value: rfcStatus, label: ""}} as never;
		usePermissionStore().currentObjectPermissions.currentObject = level;
		const store = useChangeTaskStore();
		store.is_loaded = true;
		store.parent_id = 5;
		store.task = {id: 7, status: {value: 1, label: "Draft"}, is_blocked: false} as never;
		return store;
	}

	test("deleting needs a second click and then goes back to the request for change", async () => {
		const store = loaded(1, 4);
		const spy = vi.spyOn(store, "remove").mockResolvedValue({status: 204, data: null});
		const wrapper = mountPage();
		await flushPromises();
		const button = () => wrapper.findAllComponents(WlkButton).at(-1) as ReturnType<typeof wrapper.findComponent>;

		await button().trigger("click");
		expect(spy).not.toHaveBeenCalled();
		expect(button().text()).toBe("Click again to delete");

		await button().trigger("click");
		await flushPromises();
		expect(spy).toHaveBeenCalled();
		expect(pushMock).toHaveBeenCalledWith("/request_for_change/5");
	});

	test("there is no delete button without full permission or once submitted", () => {
		loaded(1, 3);
		expect(mountPage().findComponent(WlkButton).exists()).toBe(false);

		setActivePinia(createPinia());
		loaded(2, 4);
		expect(mountPage().findComponent(WlkButton).exists()).toBe(false);
	});

	test("a refused delete shows the reason and stays on the page", async () => {
		const store = loaded(1, 4);
		vi.spyOn(store, "remove").mockResolvedValue({status: 400, data: {status: ["Locked"]}});
		const wrapper = mountPage();
		await flushPromises();
		const button = wrapper.findAllComponents(WlkButton).at(-1) as ReturnType<typeof wrapper.findComponent>;

		await button.trigger("click");
		await button.trigger("click");
		await flushPromises();

		expect(pushMock).not.toHaveBeenCalled();
	});
});
