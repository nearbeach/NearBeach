import { beforeEach, describe, expect, test } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import {BadRequestPage} from ".";
import { useErrorStore } from "@/stores/error/error.ts";
import i18n from "@/i18n.ts";

describe("BadRequestPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  test("renders the server error message", async () => {
    const errorStore = useErrorStore();
    errorStore.message = "Something went wrong!";

    const wrapper = mount(BadRequestPage,
        {
          global: {
            plugins: [i18n],
          },
        });

    await flushPromises();

    const errorMessage = wrapper.find("p");
    expect(errorMessage.text()).toBe("Something went wrong!");
  });

  test("displays the correct title", async () => {
    const wrapper = mount(BadRequestPage,{
      global: {
        plugins: [i18n],
      },
    });

    await flushPromises();

    const title = wrapper.find("#main-title");
    expect(title.text()).toBe("Bad Request");
  });
});