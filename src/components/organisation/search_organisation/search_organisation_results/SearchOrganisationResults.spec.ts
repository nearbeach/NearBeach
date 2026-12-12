import { beforeEach, describe, expect, test } from "vitest";
import { mount, RouterLinkStub } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { useSearchStore } from "@/stores/search/search.ts";
import i18n from "@/i18n.ts";
import SearchOrganisationResults from "./SearchOrganisationResults.vue";

function mountResults() {
  return mount(SearchOrganisationResults, {
    global: { plugins: [i18n], stubs: { RouterLink: RouterLinkStub } },
  });
}

describe("SearchOrganisationResults", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("renders nothing when there are no results", () => {
    const wrapper = mountResults();

    expect(wrapper.findAll(".organisation-item")).toHaveLength(0);
  });

  test("renders one card per organisation with its details", () => {
    const store = useSearchStore();
    store.searchResults = [
      { id: 1, name: "Acme", website: "https://acme.example.com", email: "hi@acme.example.com" },
      { id: 2, name: "Globex", website: "https://globex.example.com", email: "hi@globex.example.com" },
    ] as never;
    const wrapper = mountResults();

    const items = wrapper.findAll(".organisation-item");
    expect(items).toHaveLength(2);
    expect(items[0].find("h3").text()).toBe("Acme");
    expect(items[0].text()).toContain("Website:");
    expect(items[0].text()).toContain("https://acme.example.com");
    expect(items[1].text()).toContain("hi@globex.example.com");
  });

  test("each card links to its organisation page", () => {
    const store = useSearchStore();
    store.searchResults = [{ id: 7, name: "Initech", website: "", email: "" }] as never;
    const wrapper = mountResults();

    expect(wrapper.findComponent(RouterLinkStub).props("to")).toBe("/organisation/7/");
  });
});
