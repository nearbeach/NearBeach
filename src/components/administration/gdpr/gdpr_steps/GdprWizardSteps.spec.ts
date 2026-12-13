import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import i18n from "@/i18n.ts";
import { GdprWizardSteps } from ".";

const mountSteps = (currentStep: number) =>
  mount(GdprWizardSteps, { props: { currentStep }, global: { plugins: [i18n] } });

describe("GdprWizardSteps", () => {
  test("lists the four steps in order", () => {
    const wrapper = mountSteps(0);

    expect(wrapper.findAll(".gdpr-step").map((step) => step.text())).toEqual([
      "1What to erase", "2Find it", "3Review", "4Confirm",
    ]);
    expect(wrapper.find("nav").attributes("aria-label")).toBe("Steps");
  });

  test("marks only the current step, for assistive technology too", () => {
    const wrapper = mountSteps(2);

    const current = wrapper.findAll(".gdpr-step").map((step) => step.attributes("aria-current"));
    expect(current).toEqual([undefined, undefined, "step", undefined]);
    expect(wrapper.findAll(".is-current")).toHaveLength(1);
  });

  test("marks the steps already done", () => {
    expect(mountSteps(2).findAll(".is-done")).toHaveLength(2);
    expect(mountSteps(0).findAll(".is-done")).toHaveLength(0);
  });

  test("when it is all done no step is current", () => {
    const wrapper = mountSteps(4);

    expect(wrapper.findAll(".is-current")).toHaveLength(0);
    expect(wrapper.findAll(".is-done")).toHaveLength(4);
  });
});
