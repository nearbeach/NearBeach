import { beforeEach, describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import RequirementProperties from "./RequirementProperties.vue";
import { ObjectStatus } from "@/components/object_components/object_status";
import { ObjectType } from "@/components/object_components/object_type";

describe("RequirementProperties", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("shows the properties heading with the status and type selectors", () => {
    const wrapper = mount(RequirementProperties, {
      global: { plugins: [i18n], stubs: { ObjectStatus: true, ObjectType: true } },
    });

    expect(wrapper.find("h3").text()).toBe("Properties");
    expect(wrapper.findComponent(ObjectStatus).classes()).toContain("status");
    expect(wrapper.findComponent(ObjectType).classes()).toContain("type");
  });
});
