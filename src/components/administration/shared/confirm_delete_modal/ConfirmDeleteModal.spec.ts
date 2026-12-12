import { describe, expect, test } from "vitest";
import { mount } from "@vue/test-utils";
import { WlkModal } from "whelk-ui";
import i18n from "@/i18n.ts";
import { ConfirmDeleteModal } from ".";

function mountModal(isDeleting = false) {
  return mount(ConfirmDeleteModal, {
    props: { title: "Delete it", message: "Are you sure?", isDeleting },
    global: { plugins: [i18n] },
  });
}

describe("ConfirmDeleteModal", () => {
  test("shows the title and message", () => {
    const wrapper = mountModal();

    expect(wrapper.text()).toContain("Delete it");
    expect(wrapper.text()).toContain("Are you sure?");
  });

  test("is open - a WlkModal is hidden until it has the open class", () => {
    const wrapper = mountModal();

    expect(wrapper.findComponent(WlkModal).classes()).toContain("open");
  });

  test("cancel emits cancel", async () => {
    const wrapper = mountModal();

    await wrapper.find(".cancel-delete").trigger("click");

    expect(wrapper.emitted("cancel")).toHaveLength(1);
    expect(wrapper.emitted("confirm")).toBeUndefined();
  });

  test("delete emits confirm", async () => {
    const wrapper = mountModal();

    await wrapper.find(".confirm-delete").trigger("click");

    expect(wrapper.emitted("confirm")).toHaveLength(1);
  });

  test("shows the working label while deleting", () => {
    const wrapper = mountModal(true);

    expect(wrapper.find(".confirm-delete").text()).toContain("Deleting...");
  });
});
