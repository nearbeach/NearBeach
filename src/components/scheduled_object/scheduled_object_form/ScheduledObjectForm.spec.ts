import { beforeEach, describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkCheckBox, WlkDate, WlkDatetime, WlkSelect, WlkTextInput } from "whelk-ui";
import { usePermissionStore } from "@/stores/permissions/permission.ts";
import i18n from "@/i18n.ts";
import ScheduledObjectForm from "./ScheduledObjectForm.vue";
import type { ScheduledObjectInterface } from "@/utils/interfaces/ScheduledObjectInterface.ts";

function mountForm(initial: ScheduledObjectInterface | null = null) {
  return mount(ScheduledObjectForm, {
    props: { initial, showActive: true },
    global: { plugins: [i18n] },
  });
}

function select(wrapper: ReturnType<typeof mountForm>, label: string) {
  const found = wrapper.findAllComponents(WlkSelect).find((item) => item.props("label") === label);
  if (found === undefined) throw new Error(`No select labelled ${label}`);
  return found;
}

// Fills everything a "Weekly task" needs
async function fillForm(wrapper: ReturnType<typeof mountForm>) {
  wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "Weekly report");
  const [start, end] = wrapper.findAllComponents(WlkDatetime);
  start.vm.$emit("update:modelValue", "2026-01-01T09:00");
  end.vm.$emit("update:modelValue", "2026-01-01T11:00");
  wrapper.findComponent(WlkDate).vm.$emit("update:modelValue", "2026-02-01");
  wrapper.findComponent(WlkCheckBox).vm.$emit("update:modelValue", true);
  await wrapper.vm.$nextTick();
}

const existing: ScheduledObjectInterface = {
  id: 4,
  title: "Existing",
  description: "d",
  object_type: "project",
  object_start_date: "2026-01-01T09:00:00Z",
  object_end_date: "2026-01-01T10:00:00Z",
  kanban_card_setup: null,
  group_list: [2],
  frequency: "Set Day of the Week",
  frequency_attribute: { days_of_the_week: ["monday", "friday"] },
  start_date: "2026-01-01",
  end_date: null,
  number_of_repeats: 3,
  is_active: false,
  run_count: 1,
  last_run: null,
  date_created: "",
  date_modified: "",
};

describe("ScheduledObjectForm", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    usePermissionStore().userGroups = [{ value: "2", label: "QA Team", optGroup: "" }];
  });

  test("is invalid until the required fields are filled", async () => {
    const wrapper = mountForm();
    expect((wrapper.vm as unknown as { isValid: boolean }).isValid).toBe(false);

    await fillForm(wrapper);
    expect((wrapper.vm as unknown as { isValid: boolean }).isValid).toBe(true);
  });

  test("submitting emits the payload for a weekly task", async () => {
    const wrapper = mountForm();
    await fillForm(wrapper);

    await wrapper.find("form").trigger("submit");

    const payload = (wrapper.emitted("submit") ?? [])[0][0] as unknown as Record<string, unknown>;
    expect(payload).toMatchObject({
      title: "Weekly report",
      object_type: "task",
      group_list: [2],
      frequency: "Weekly",
      frequency_attribute: { day_of_the_week: "monday" },
      start_date: "2026-02-01",
      end_date: null,
      number_of_repeats: -1,
      kanban_card_setup: null,
      is_active: true,
    });
    expect(payload.object_start_date).toBe(new Date("2026-01-01T09:00").toISOString());
  });

  test("nothing is emitted while the form is invalid", async () => {
    const wrapper = mountForm();
    await wrapper.find("form").trigger("submit");
    expect(wrapper.emitted("submit")).toBeUndefined();
  });

  test("the day picker depends on the frequency", async () => {
    const wrapper = mountForm();
    expect(select(wrapper, "Day of the week").exists()).toBe(true);

    select(wrapper, "Frequency").vm.$emit("update:modelValue", "Set Day of the Week");
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("Days of the week");

    select(wrapper, "Frequency").vm.$emit("update:modelValue", "Monthly");
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).not.toContain("Days of the week");
    expect(wrapper.findAllComponents(WlkSelect).some((item) => item.props("label") === "Day of the week")).toBe(false);
  });

  test("an end date or a run count is only asked for when chosen", async () => {
    const wrapper = mountForm();
    expect(wrapper.findAllComponents(WlkDate)).toHaveLength(1);

    select(wrapper, "Stop the schedule").vm.$emit("update:modelValue", "end-date");
    await wrapper.vm.$nextTick();
    expect(wrapper.findAllComponents(WlkDate)).toHaveLength(2);

    select(wrapper, "Stop the schedule").vm.$emit("update:modelValue", "number-of-repeats");
    await wrapper.vm.$nextTick();
    expect(wrapper.text()).toContain("Number of runs");
  });

  test("an existing scheduled object fills the form and keeps its values", async () => {
    const wrapper = mountForm(existing);

    expect(wrapper.findComponent(WlkTextInput).props("modelValue")).toBe("Existing");
    await wrapper.find("form").trigger("submit");

    expect((wrapper.emitted("submit") ?? [])[0][0]).toMatchObject({
      object_type: "project",
      group_list: [2],
      frequency_attribute: { days_of_the_week: ["monday", "friday"] },
      number_of_repeats: 3,
      is_active: false,
    });
  });

  test("a kanban card needs a board, column and level", async () => {
    const wrapper = mountForm();
    await fillForm(wrapper);

    select(wrapper, "Object to create").vm.$emit("update:modelValue", "kanban_card");
    await wrapper.vm.$nextTick();
    expect((wrapper.vm as unknown as { isValid: boolean }).isValid).toBe(false);
    expect(select(wrapper, "Kanban board").exists()).toBe(true);
  });
});
