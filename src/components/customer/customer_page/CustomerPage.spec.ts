import { beforeEach, describe, expect, test, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkTabs } from "whelk-ui";
import { useObjectMetaDataStore } from "@/stores/object_meta_data/object_meta_data.ts";
import i18n from "@/i18n.ts";
import CustomerPage from "./CustomerPage.vue";
import CustomerInformation from "./customer_infomration/CustomerInformation.vue";

function mountPage() {
  return mount(CustomerPage, {
    props: { id: "5", parentId: "9" },
    global: {
      plugins: [i18n],
      stubs: { CustomerInformation: true, AssociatedObjects: true },
    },
  });
}

describe("CustomerPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("refreshes the customer status options on mount", () => {
    const store = useObjectMetaDataStore();
    const updateSpy = vi.spyOn(store, "updateObjectStatus").mockImplementation(() => undefined);

    mountPage();

    expect(updateSpy).toHaveBeenCalledWith("customer");
  });

  test("passes the customer and organisation ids to the information panel", () => {
    const wrapper = mountPage();

    const info = wrapper.findComponent(CustomerInformation);
    expect(info.props("customerId")).toBe("5");
    expect(info.props("id")).toBe("9");
  });

  test("offers the associated objects tab", () => {
    const wrapper = mountPage();

    const tabList = wrapper.findComponent(WlkTabs).props("tabList") as { label: string; for: string }[];
    expect(tabList).toEqual([{ label: "Associated Objects", for: "associated_objects" }]);
  });
});
