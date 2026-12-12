import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import i18n from "@/i18n.ts";
import RequestForChange from "./RequestForChange.vue";

describe("RequestForChange", () => {
  test("renders the placeholder heading and todo note", () => {
    const wrapper = mount(RequestForChange, { global: { plugins: [i18n] } });

    expect(wrapper.find("h1").text()).toBe("Request for Change");
    expect(wrapper.find("p").text()).toBe("TODO - Implement");
  });
});
