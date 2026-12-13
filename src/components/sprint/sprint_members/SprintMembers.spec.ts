/* eslint-disable @typescript-eslint/no-non-null-assertion */
import {afterEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import type {SprintMemberInterface} from "@/utils/interfaces/SprintInterface.ts";
import i18n from "@/i18n.ts";
import {SprintMembers} from ".";

const member: SprintMemberInterface = {
	sprint_object_assignment_id: 7, object_type: "task", object_id: 5, title: "Write tests", status_id: 1,
	status: "New", higher_order_status: "Normal", story_point: 3, start_date: null, end_date: null,
};

function mountMembers(members: unknown[] = [member], canAdd = true) {
	return mount(SprintMembers, {props: {canAdd, members, sprintId: 2} as never, global: {plugins: [i18n]}});
}

describe("SprintMembers", () => {
	afterEach(() => vi.restoreAllMocks());

	test("members are listed and an empty sprint says so", () => {
		expect(mountMembers().text()).toContain("Write tests");
		expect(mountMembers().text()).toContain("3 pts");
		expect(mountMembers([]).text()).toContain("No tasks, requirement items or projects have been added.");
	});

	test("remove asks the page to remove that member", async () => {
		const wrapper = mountMembers();
		await wrapper.findAll("button").find((b) => b.text() === "Remove")!.trigger("click");

		expect(wrapper.emitted("remove")![0]).toEqual([member]);
	});

	test("a finished sprint offers neither remove nor add", () => {
		const wrapper = mountMembers([member], false);
		expect(wrapper.text()).not.toContain("Remove");
		expect(wrapper.find("form").exists()).toBe(false);
	});

	test("searching lists what can be added and add reports the choice", async () => {
		const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue({
			status: 200,
			json: () => Promise.resolve([{object_type: "task", object_id: 9, title: "Fix bug", status: "New"}]),
		} as Response);
		const wrapper = mountMembers();
		await wrapper.find("#sprint-member-search").setValue("bug");
		await wrapper.findAll("button").find((b) => b.text() === "Search")!.trigger("click");
		await flushPromises();

		expect(String(fetchMock.mock.calls[0][0])).toBe("/api/v1/sprint/2/potential_member/?object_type=task&search=bug");
		await wrapper.findAll("button").find((b) => b.text() === "Add")!.trigger("click");
		expect(wrapper.emitted("add")![0]).toEqual(["task", 9]);
	});

	test("a search with no results says so", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue({status: 200, json: () => Promise.resolve([])} as Response);
		const wrapper = mountMembers();
		await wrapper.findAll("button").find((b) => b.text() === "Search")!.trigger("click");
		await flushPromises();

		expect(wrapper.text()).toContain("Nothing found that can be added.");
	});

	test("something added after the search is no longer offered", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue({
			status: 200,
			json: () => Promise.resolve([{object_type: "task", object_id: 9, title: "Fix bug", status: "New"}]),
		} as Response);
		const wrapper = mountMembers();
		await wrapper.findAll("button").find((b) => b.text() === "Search")!.trigger("click");
		await flushPromises();
		expect(wrapper.find(".potential-list").text()).toContain("Fix bug");

		await wrapper.setProps({members: [member, {...member, sprint_object_assignment_id: 8, object_id: 9, title: "Fix bug"}]});

		expect(wrapper.find(".potential-list").text()).not.toContain("Fix bug");
		expect(wrapper.text()).toContain("Nothing found that can be added.");
	});
});
