import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import type { GdprType } from "@/utils/interfaces/GdprInterface.ts";
import { GdprConfirmStep } from ".";

const mountStep = (type: GdprType, modelValue = "") =>
  mount(GdprConfirmStep, {
    props: { type, label: "Jane Doe - jane@example.com", modelValue, "onUpdate:modelValue": () => undefined },
    global: { plugins: [i18n] },
  });

describe("GdprConfirmStep", () => {
  test("names what is about to be erased and warns it is permanent", () => {
    const wrapper = mountStep("customer");

    expect(wrapper.find("h2").text()).toBe("Confirm erasing the customer");
    expect(wrapper.find(".chosen-label").text()).toBe("Jane Doe - jane@example.com");
    expect(wrapper.find(".danger-note").text()).toContain("can not be undone");
  });

  test("tells the user exactly what to type", () => {
    expect(mountStep("organisation").find(".instructions").text()).toContain('"Deleting organisation"');
  });

  test("typing something else says it does not match yet", () => {
    expect(mountStep("customer", "Deleting").find(".not-confirmed").text()).toContain("not");
  });

  test("typing nothing does not nag", () => {
    expect(mountStep("customer").find(".not-confirmed").exists()).toBe(false);
  });

  test("typing the phrase right stops the message", () => {
    expect(mountStep("customer", "Deleting customer").find(".not-confirmed").exists()).toBe(false);
  });

  test("capital letters matter", () => {
    expect(mountStep("customer", "deleting customer").find(".not-confirmed").exists()).toBe(true);
  });

  test("what is typed is emitted", () => {
    const wrapper = mountStep("user");

    wrapper.findComponent(WlkTextInput).vm.$emit("update:modelValue", "Deleting user");

    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["Deleting user"]);
  });

  test("users and organisations get their own extra warning", () => {
    expect(mountStep("user").find(".user-note").exists()).toBe(true);
    expect(mountStep("user").find(".organisation-note").exists()).toBe(false);
    expect(mountStep("organisation").find(".organisation-note").exists()).toBe(true);
    expect(mountStep("customer").find(".user-note, .organisation-note").exists()).toBe(false);
  });
});
