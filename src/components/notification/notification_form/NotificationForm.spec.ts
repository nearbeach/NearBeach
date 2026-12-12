import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { WlkButton, WlkDatetime, WlkSelect, WlkTextArea, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { NotificationForm } from ".";

const initial = {
  header: "Release",
  message: "Friday",
  start_date: new Date(2030, 0, 1, 9, 0).toISOString(),
  end_date: new Date(2030, 0, 2, 9, 0).toISOString(),
  location: "login" as const,
};

function mountForm(props: Record<string, unknown> = {}) {
  return mount(NotificationForm, {
    props: { isSubmitting: false, submitLabel: "Save", submittingLabel: "Saving", ...props },
    global: { plugins: [i18n] },
  });
}

function fillBlankForm(wrapper: ReturnType<typeof mountForm>) {
  wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "Header");
  wrapper.findComponent(WlkTextArea).vm.$emit("update:modelValue", "Message");
  const [start, end] = wrapper.findAllComponents(WlkDatetime);
  start.vm.$emit("update:modelValue", "2030-01-01T09:00");
  end.vm.$emit("update:modelValue", "2030-01-02T09:00");
  for (const input of [wrapper.findComponent(WlkTextInput), wrapper.findComponent(WlkTextArea), start, end]) {
    input.vm.$emit("change", { isValid: true });
  }
}

describe("NotificationForm", () => {
  test("renders every field", () => {
    const wrapper = mountForm();

    expect(wrapper.findComponent(WlkTextInput).exists()).toBe(true);
    expect(wrapper.findComponent(WlkTextArea).exists()).toBe(true);
    expect(wrapper.findAllComponents(WlkDatetime)).toHaveLength(2);
    expect(wrapper.findComponent(WlkSelect).exists()).toBe(true);
  });

  test("a blank form can not be submitted until every field is valid", async () => {
    const wrapper = mountForm();
    const button = wrapper.findComponent(WlkButton);
    expect(button.attributes("disabled")).toBeDefined();

    fillBlankForm(wrapper);
    await wrapper.vm.$nextTick();

    expect(button.attributes("disabled")).toBeUndefined();
  });

  test("an invalid field disables the button again", async () => {
    const wrapper = mountForm();
    fillBlankForm(wrapper);
    wrapper.findComponent(WlkTextInput).vm.$emit("change", { isValid: false });
    await wrapper.vm.$nextTick();

    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeDefined();
  });

  test("a form that starts filled in is already submittable", () => {
    const wrapper = mountForm({ initial });

    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeUndefined();
  });

  test("an end date before the start date blocks the form and says why", async () => {
    const wrapper = mountForm({ initial });

    wrapper.findAllComponents(WlkDatetime)[1].vm.$emit("update:modelValue", "2029-12-31T09:00");
    await wrapper.vm.$nextTick();

    expect(wrapper.find(".end-before-start").exists()).toBe(true);
    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeDefined();
  });

  test("submitting emits the payload with ISO dates", async () => {
    const wrapper = mountForm({ initial });

    await wrapper.findComponent(WlkButton).trigger("click");

    expect(wrapper.emitted("submit")?.[0]).toEqual([initial]);
  });

  test("submitting a new form emits what was typed", async () => {
    const wrapper = mountForm();
    fillBlankForm(wrapper);
    await wrapper.vm.$nextTick();

    await wrapper.findComponent(WlkButton).trigger("click");

    expect(wrapper.emitted("submit")?.[0]).toEqual([
      {
        header: "Header",
        message: "Message",
        start_date: new Date(2030, 0, 1, 9, 0).toISOString(),
        end_date: new Date(2030, 0, 2, 9, 0).toISOString(),
        location: "all",
      },
    ]);
  });

  test("the extra-buttons slot is rendered", () => {
    const wrapper = mount(NotificationForm, {
      props: { isSubmitting: false, submitLabel: "Save", submittingLabel: "Saving" },
      slots: { "extra-buttons": "<button class='extra'>Extra</button>" },
      global: { plugins: [i18n] },
    });

    expect(wrapper.find(".extra").exists()).toBe(true);
  });
});
