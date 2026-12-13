import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { WlkModal, WlkSelect, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { ObjectStatusEditModal } from ".";

const statuses = [
  { id: 1, status: "New", higher_order_status: { value: "Backlog", label: "Backlog" }, sort_order: 0, object_count: 2 },
  { id: 2, status: "Closed", higher_order_status: { value: "Closed", label: "Closed" }, sort_order: 1, object_count: 0 },
];

function mountModal(props: Record<string, unknown> = {}) {
  return mount(ObjectStatusEditModal, {
    props: { statuses, nameMaxLength: 100, isSaving: false, ...props },
    global: { plugins: [i18n] },
  });
}

async function type(wrapper: ReturnType<typeof mountModal>, name: string) {
  const input = wrapper.findComponent(WlkTextInput);
  input.vm.$emit("update:modelValue", name);
  input.vm.$emit("change", { isValid: true });
  await wrapper.vm.$nextTick();
}

describe("ObjectStatusEditModal", () => {
  test("is open - a WlkModal is hidden until it has the open class", () => {
    expect(mountModal().findComponent(WlkModal).classes()).toContain("open");
  });

  test("adding starts empty, as Normal, and can not be saved yet", () => {
    const wrapper = mountModal();

    expect(wrapper.find("h3").text()).toBe("New status");
    expect(wrapper.findComponent(WlkTextInput).props("modelValue")).toBe("");
    expect(wrapper.findComponent(WlkSelect).props("modelValue")).toBe("Normal");
    expect(wrapper.find(".save-status").attributes("disabled")).toBeDefined();
  });

  test("editing starts with the status filled in and can be saved", () => {
    const wrapper = mountModal({ status: statuses[1] });

    expect(wrapper.find("h3").text()).toBe("Edit status");
    expect(wrapper.findComponent(WlkTextInput).props("modelValue")).toBe("Closed");
    expect(wrapper.findComponent(WlkSelect).props("modelValue")).toBe("Closed");
    expect(wrapper.find(".save-status").attributes("disabled")).toBeUndefined();
  });

  test("offers the four higher order statuses", () => {
    const wrapper = mountModal();

    expect(wrapper.findAll("option").map((option) => option.text())).toEqual(["Backlog", "Normal", "Blocked", "Closed"]);
  });

  test("a valid new name can be saved, trimmed, with the chosen higher order status", async () => {
    const wrapper = mountModal();
    await type(wrapper, "  Waiting  ");
    wrapper.findComponent(WlkSelect).vm.$emit("update:modelValue", "Blocked");
    await wrapper.vm.$nextTick();

    await wrapper.find(".save-status").trigger("click");

    expect(wrapper.emitted("save")?.[0]).toEqual([{ status: "Waiting", higher_order_status: "Blocked" }]);
  });

  test("a name another status has - in any case - is refused and says so", async () => {
    const wrapper = mountModal();
    await type(wrapper, "new");

    expect(wrapper.find(".duplicate-name").exists()).toBe(true);
    expect(wrapper.find(".save-status").attributes("disabled")).toBeDefined();
  });

  test("a status keeps its own name when edited", async () => {
    const wrapper = mountModal({ status: statuses[0] });
    await type(wrapper, "NEW");

    expect(wrapper.find(".duplicate-name").exists()).toBe(false);
    expect(wrapper.find(".save-status").attributes("disabled")).toBeUndefined();
  });

  test("a blank name can not be saved", async () => {
    const wrapper = mountModal();
    await type(wrapper, "   ");

    expect(wrapper.find(".save-status").attributes("disabled")).toBeDefined();
  });

  test("an invalid name can not be saved", async () => {
    const wrapper = mountModal();
    const input = wrapper.findComponent(WlkTextInput);
    input.vm.$emit("update:modelValue", "Fine");
    input.vm.$emit("change", { isValid: false });
    await wrapper.vm.$nextTick();

    expect(wrapper.find(".save-status").attributes("disabled")).toBeDefined();
  });

  test("cancel emits cancel and saves nothing", async () => {
    const wrapper = mountModal();

    await wrapper.find(".cancel-status").trigger("click");

    expect(wrapper.emitted("cancel")).toHaveLength(1);
    expect(wrapper.emitted("save")).toBeUndefined();
  });
});
