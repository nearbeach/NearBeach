/* eslint-disable @typescript-eslint/no-non-null-assertion */
import {describe, expect, test} from "vitest";
import {mount} from "@vue/test-utils";
import i18n from "@/i18n.ts";
import {SprintGantt} from ".";

const member = (over = {}) => ({
	sprint_object_assignment_id: 1, object_type: "task", object_id: 5, title: "Write tests", status_id: 1,
	status: "New", higher_order_status: "Normal", story_point: 2,
	start_date: "2030-01-03T00:00:00Z", end_date: "2030-01-06T00:00:00Z", ...over,
});

function mountGantt(members: unknown[], editable = true) {
	return mount(SprintGantt, {
		props: {editable, startDate: "2030-01-01T00:00:00Z", endDate: "2030-01-11T00:00:00Z", members} as never,
		global: {plugins: [i18n]},
	});
}

describe("SprintGantt", () => {
	test("an empty sprint says so", () => {
		expect(mountGantt([]).text()).toContain("Nothing in this sprint yet.");
	});

	test("a task gets a bar placed inside the sprint", () => {
		const bar = mountGantt([member()]).find(".bar");
		expect(bar.attributes("style")).toContain("left: 20%");
		expect(bar.attributes("style")).toContain("width: 30%");
	});

	test("a requirement item has no bar and no date inputs", () => {
		const wrapper = mountGantt([member({object_type: "requirement_item", start_date: null, end_date: null})]);
		expect(wrapper.find(".bar").exists()).toBe(false);
		expect(wrapper.find("input[type=date]").exists()).toBe(false);
	});

	test("changing a date asks for the object to be updated", async () => {
		const wrapper = mountGantt([member()]);
		await wrapper.findAll("input[type=date]")[1].setValue("2030-01-08");

		expect(wrapper.emitted("update-dates")![0]).toEqual([member(), "2030-01-03T00:00:00Z", "2030-01-08T23:59:59Z"]);
	});

	test("an end before the start is ignored and a finished sprint can not be edited", async () => {
		const wrapper = mountGantt([member()]);
		await wrapper.findAll("input[type=date]")[1].setValue("2030-01-02");
		expect(wrapper.emitted("update-dates")).toBeUndefined();

		expect(mountGantt([member()], false).find("input[type=date]").attributes("disabled")).toBeDefined();
	});

	test("a task with no dates takes the sprint's start when only an end is chosen", async () => {
		const wrapper = mountGantt([member({start_date: null, end_date: null})]);
		await wrapper.findAll("input[type=date]")[1].setValue("2030-01-08");

		expect(wrapper.emitted("update-dates")![0][1]).toBe("2030-01-01T00:00:00Z");
		expect(wrapper.emitted("update-dates")![0][2]).toBe("2030-01-08T23:59:59Z");
	});

	test("a task with no dates takes the sprint's end when only a start is chosen", async () => {
		const wrapper = mountGantt([member({start_date: null, end_date: null})]);
		await wrapper.findAll("input[type=date]")[0].setValue("2030-01-04");

		expect(wrapper.emitted("update-dates")![0][1]).toBe("2030-01-04T00:00:00Z");
		expect(wrapper.emitted("update-dates")![0][2]).toBe("2030-01-11T00:00:00Z");
	});

	test("dates outside the sprint are flagged", () => {
		expect(mountGantt([member()]).find(".outside").exists()).toBe(false);
		const wrapper = mountGantt([member({start_date: "2029-12-01T00:00:00Z"})]);
		expect(wrapper.find(".outside").text()).toBe("This is outside the sprint dates.");
	});
});
