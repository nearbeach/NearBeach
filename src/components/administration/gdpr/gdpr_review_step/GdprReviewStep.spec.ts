import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import i18n from "@/i18n.ts";
import type { GdprPreviewInterface } from "@/utils/interfaces/GdprInterface.ts";
import { GdprReviewStep } from ".";

const none = { project: [], requirement: [], requirement_item: [], task: [] };

function makePreview(overrides: Partial<GdprPreviewInterface> = {}): GdprPreviewInterface {
  return {
    type: "customer",
    id: 1,
    user_action_required: {
      ...none,
      project: [
        { id: 10, title: "Call Jane", status: "New", parent_id: null },
        { id: 11, title: "Mail jane@example.com", status: "Closed", parent_id: null },
      ],
      requirement_item: [{ id: 30, title: "Item for Jane", status: "Draft", parent_id: 20 }],
    },
    data_to_be_deleted: { ...none, task: [{ id: 40, title: "Linked task", status: "Backlog", parent_id: null }] },
    will_also_delete: [{ label: "Customer Assignments", count: 3 }],
    ...overrides,
  };
}

function mountStep(preview: GdprPreviewInterface, chosen = { project: [10, 11], requirement: [], requirement_item: [30], task: [] }) {
  return mount(GdprReviewStep, {
    props: { preview, chosen, "onUpdate:chosen": () => undefined },
    global: { plugins: [i18n] },
  });
}

describe("GdprReviewStep", () => {
  test("lists the objects that need a decision, grouped by kind, with their status", () => {
    const wrapper = mountStep(makePreview());

    expect(wrapper.findAll(".action-project .action-item").map((row) => row.text())).toEqual([
      "Call JaneNew", "Mail jane@example.comClosed",
    ]);
    expect(wrapper.find(".action-requirement_item").exists()).toBe(true);
    expect(wrapper.find(".action-task").exists()).toBe(false);
    expect(wrapper.find(".action-requirement").exists()).toBe(false);
  });

  test("the ticks follow what is chosen", () => {
    const wrapper = mountStep(makePreview(), { project: [10], requirement: [], requirement_item: [], task: [] });

    const boxes = wrapper.findAll<HTMLInputElement>(".action-project .action-item input");
    expect(boxes.map((box) => box.element.checked)).toEqual([true, false]);
  });

  test("ticking and unticking changes what is chosen", async () => {
    const wrapper = mountStep(makePreview(), { project: [10, 11], requirement: [], requirement_item: [30], task: [] });

    await wrapper.findAll(".action-project .action-item input")[0].setValue(false);

    // The checkbox list changes the array in the object the page gave it, which the page keeps reactive
    expect((wrapper.props("chosen") as Record<string, number[]>).project).toEqual([11]);
  });

  test("select all ticks or unticks a whole kind", async () => {
    const wrapper = mountStep(makePreview(), { project: [], requirement: [], requirement_item: [], task: [] });

    await wrapper.find(".action-project .toggle-all input").setValue(true);
    expect((wrapper.emitted("update:chosen")?.[0][0] as Record<string, number[]>).project).toEqual([10, 11]);

    await wrapper.setProps({ chosen: { project: [10, 11], requirement: [], requirement_item: [], task: [] } });
    await wrapper.find(".action-project .toggle-all input").setValue(false);
    expect((wrapper.emitted("update:chosen")?.[1][0] as Record<string, number[]>).project).toEqual([]);
  });

  test("links each object to its own page, a requirement item under its requirement", () => {
    const wrapper = mountStep(makePreview());

    expect(wrapper.find(".action-project a").attributes("href")).toBe("/project/10/");
    expect(wrapper.find(".action-requirement_item a").attributes("href")).toBe("/requirement/20/requirement_item/30/");
    expect(wrapper.find(".deleted-task a").attributes("href")).toBe("/task/40/");
  });

  test("links open in a new tab safely", () => {
    const link = mountStep(makePreview()).find(".action-project a");

    expect(link.attributes("target")).toBe("_blank");
    expect(link.attributes("rel")).toContain("noopener");
  });

  test("says when nothing mentions them", () => {
    const wrapper = mountStep(makePreview({ user_action_required: { ...none } }));

    expect(wrapper.find(".nothing-to-review").exists()).toBe(true);
    expect(wrapper.find(".action-project").exists()).toBe(false);
  });

  test("lists what will be removed and explains it for the kind of thing", () => {
    const wrapper = mountStep(makePreview());

    expect(wrapper.find(".to-be-deleted .instructions").text()).toContain("lose their link to the customer");
    expect(wrapper.findAll(".deleted-task li")).toHaveLength(1);
  });

  test.each([
    ["organisation", "deleted with the organisation"],
    ["user", "taken off these objects"],
  ] as const)("a %s preview explains what happens to the objects", (type, expected) => {
    const wrapper = mountStep(makePreview({ type }));

    expect(wrapper.find(".to-be-deleted .instructions").text()).toContain(expected);
  });

  test("counts everything else that goes with it", () => {
    const wrapper = mountStep(makePreview());

    expect(wrapper.findAll(".will-also-delete tr").map((row) => row.text())).toEqual(["Customer Assignments3"]);
  });

  test("no table when nothing else goes", () => {
    expect(mountStep(makePreview({ will_also_delete: [] })).find(".will-also-delete").exists()).toBe(false);
  });

  test("a user preview says how many records will show the administrator as the author", () => {
    const wrapper = mountStep(makePreview({ type: "user", repointed: 12 }));

    expect(wrapper.find(".repointed-note").text()).toContain("Records that say this user created or changed them: 12");
  });

  test("the author note is only for users", () => {
    expect(mountStep(makePreview()).find(".repointed-note").exists()).toBe(false);
  });
});
