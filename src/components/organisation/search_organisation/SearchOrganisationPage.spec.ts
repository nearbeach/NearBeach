import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import SearchOrganisationPage from "./SearchOrganisationPage.vue";
import SearchFilter from "@/components/search/search_filter/SearchFilter.vue";
import SearchOrganisationResults from "./search_organisation_results/SearchOrganisationResults.vue";

describe("SearchOrganisationPage", () => {
  test("shows the search filter followed by the results", () => {
    const wrapper = mount(SearchOrganisationPage, {
      global: { stubs: { SearchFilter: true, SearchOrganisationResults: true } },
    });

    expect(wrapper.findComponent(SearchFilter).exists()).toBe(true);
    expect(wrapper.findComponent(SearchOrganisationResults).exists()).toBe(true);
  });
});
