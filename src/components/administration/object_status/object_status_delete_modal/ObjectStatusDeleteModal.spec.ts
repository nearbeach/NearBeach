import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { WlkModal, WlkSelect } from "whelk-ui";
import i18n from "@/i18n.ts";
import { ObjectStatusDeleteModal } from ".";

const statuses = [
  { id: 1, status: "New", higher_order_status: { value: "Backlog", label: "Backlog" }, sort_order: 0, object_count: 4 },
  { id: 2, status: "In Progress", higher_order_status: { value: "Normal", label: "Normal" }, sort_order: 1, object_count: 0 },
  { id: 3, status: "Closed", higher_order_status: { value: "Closed", label: "Closed" }, sort_order: 2, object_count: 1 },
];

function mountModal(isDeleting = false) {
  return mount(ObjectStatusDeleteModal, {
    props: { status: statuses[0], statuses, isDeleting },
    global: { plugins: [i18n] },
  });
}

describe("ObjectStatusDeleteModal", () => {
  test("is open and names the status going", () => {
    const wrapper = mountModal();

    expect(wrapper.findComponent(WlkModal).classes()).toContain("open");
    expect(wrapper.find("h3").text()).toBe("Delete New");
  });

  test("says how many objects are in the status going", () => {
    expect(mountModal().find(".object-count").text()).toBe("In this status now: 4 objects.");
  });

  test.each([
    [0, "In this status now: Nothing in it."],
    [1, "In this status now: 1 object."],
  ])("says so for %i objects", (count, expected) => {
    const wrapper = mount(ObjectStatusDeleteModal, {
      props: { status: { ...statuses[0], object_count: count }, statuses, isDeleting: false },
      global: { plugins: [i18n] },
    });

    expect(wrapper.find(".object-count").text()).toBe(expected);
  });

  test("only offers the other statuses to move to, after a prompt", () => {
    const wrapper = mountModal();

    expect(wrapper.findAll("option").map((option) => option.text())).toEqual(["Choose a status", "In Progress", "Closed"]);
  });

  test("delete is disabled until a status is chosen", async () => {
    const wrapper = mountModal();
    expect(wrapper.find(".confirm-delete").attributes("disabled")).toBeDefined();

    wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", 3);
    await wrapper.vm.$nextTick();

    expect(wrapper.find(".confirm-delete").attributes("disabled")).toBeUndefined();
  });

  test("confirm emits the chosen status as a number", async () => {
    const wrapper = mountModal();
    wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", "2");
    await wrapper.vm.$nextTick();

    await wrapper.find(".confirm-delete").trigger("click");

    expect(wrapper.emitted("confirm")?.[0]).toEqual([2]);
  });

  test("cancel emits cancel", async () => {
    const wrapper = mountModal();

    await wrapper.find(".cancel-delete").trigger("click");

    expect(wrapper.emitted("cancel")).toHaveLength(1);
    expect(wrapper.emitted("confirm")).toBeUndefined();
  });

  test("shows the working label while deleting", () => {
    expect(mountModal(true).find(".confirm-delete").text()).toContain("Deleting...");
  });
});
