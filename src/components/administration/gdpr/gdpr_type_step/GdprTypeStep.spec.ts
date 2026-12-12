import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import i18n from "@/i18n.ts";
import type { GdprType } from "@/utils/interfaces/GdprInterface.ts";
import { GdprTypeStep } from ".";

const mountStep = (modelValue: GdprType | "" = "") =>
  mount(GdprTypeStep, {
    props: { modelValue, "onUpdate:modelValue": () => undefined },
    global: { plugins: [i18n] },
  });

describe("GdprTypeStep", () => {
  test("offers customer, organisation and user, each with what happens to it", () => {
    const wrapper = mountStep();

    const choices = wrapper.findAll(".gdpr-type-choice");
    expect(choices.map((choice) => choice.find("strong").text())).toEqual(["Customer", "Organisation", "User"]);
    expect(choices[1].text()).toContain("deleted together with its projects");
  });

  test("warns that it can not be undone", () => {
    expect(mountStep().find(".warning").text()).toContain("can not be undone");
  });

  test("nothing is chosen to begin with", () => {
    const radios = mountStep().findAll<HTMLInputElement>("input[type=radio]");

    expect(radios.map((radio) => radio.element.checked)).toEqual([false, false, false]);
  });

  test("shows the chosen kind", () => {
    const radios = mountStep("organisation").findAll<HTMLInputElement>("input[type=radio]");

    expect(radios.map((radio) => radio.element.checked)).toEqual([false, true, false]);
  });

  test("choosing one emits it", async () => {
    const wrapper = mountStep();

    await wrapper.findAll("input[type=radio]")[2].setValue(true);

    expect(wrapper.emitted("update:modelValue")?.[0]).toEqual(["user"]);
  });
});
