import { describe, expect, test } from "vitest";
import { mount, RouterLinkStub } from "@vue/test-utils";
import i18n from "@/i18n.ts";
import { ObjectStatusListPage } from ".";

describe("ObjectStatusListPage", () => {
  const wrapper = () => mount(ObjectStatusListPage, { global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } } });

  test("has one main title", () => {
    expect(wrapper().findAll("h1")).toHaveLength(1);
    expect(wrapper().find("#main-title").text()).toBe("Object Status List");
  });

  test("links to the editor for each kind of object", () => {
    const links = wrapper().findAllComponents(RouterLinkStub).map((link) => link.props("to"));

    expect(links).toEqual([
      "/settings",
      "/settings/object_status/requirement/",
      "/settings/object_status/requirement_item/",
      "/settings/object_status/project/",
      "/settings/object_status/task/",
    ]);
  });

  test("names each kind of object", () => {
    expect(wrapper().findAll(".object-status-destination").map((item) => item.text())).toEqual([
      "Requirements", "Requirement items", "Projects", "Tasks",
    ]);
  });
});
