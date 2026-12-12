import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton, WlkPasswordInput, WlkSwitch, WlkTextInput } from "whelk-ui";
import i18n from "@/i18n.ts";
import { useErrorStore } from "@/stores/error/error.ts";
import { useUserStore } from "@/stores/user/user.ts";
import { NewUser } from ".";

const { pushMock } = vi.hoisted(() => ({ pushMock: vi.fn() }));
vi.mock("@/router/router.ts", () => ({ default: { push: pushMock } }));

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountForm() {
  return mount(NewUser, { global: { plugins: [i18n] } });
}

// Username, first name, last name, email, then the two passwords - all valid
function fill(wrapper: ReturnType<typeof mountForm>, password2 = "Pass-Word-1234!") {
  const [username, first, last, email] = wrapper.findAllComponents(WlkTextInput);
  const [password1, again] = wrapper.findAllComponents(WlkPasswordInput);
  username.vm.$emit("update:modelValue", "newbie");
  first.vm.$emit("update:modelValue", "New");
  last.vm.$emit("update:modelValue", "Bie");
  email.vm.$emit("update:modelValue", "new@example.com");
  password1.vm.$emit("update:modelValue", "Pass-Word-1234!");
  again.vm.$emit("update:modelValue", password2);
  for (const input of [username, email, password1, again]) {
    input.vm.$emit("change", { isValid: true });
  }
}

describe("NewUser", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    pushMock.mockReset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("renders the heading and every field", () => {
    const wrapper = mountForm();

    expect(wrapper.find("h1").text()).toBe("New User");
    expect(wrapper.findAllComponents(WlkTextInput)).toHaveLength(4);
    expect(wrapper.findAllComponents(WlkPasswordInput)).toHaveLength(2);
  });

  test("the create button needs every required field valid", async () => {
    const wrapper = mountForm();
    const button = wrapper.findComponent(WlkButton);
    expect(button.attributes("disabled")).toBeDefined();

    fill(wrapper);
    await wrapper.vm.$nextTick();

    expect(button.attributes("disabled")).toBeUndefined();
  });

  test("two different passwords disable the button and say so", async () => {
    const wrapper = mountForm();

    fill(wrapper, "Something-else-9!");
    await wrapper.vm.$nextTick();

    expect(wrapper.findComponent(WlkButton).attributes("disabled")).toBeDefined();
    expect(wrapper.find(".password-mismatch").text()).toBe("The two passwords do not match.");
  });

  test("only a superuser is offered the superuser switch", () => {
    expect(mountForm().findComponent(WlkSwitch).exists()).toBe(false);

    useUserStore().is_superuser = true;
    expect(mountForm().findComponent(WlkSwitch).exists()).toBe(true);
  });

  test("posts the details and opens the new user", async () => {
    const fetchSpy = mockFetch(201, { id: 12 });
    const wrapper = mountForm();
    fill(wrapper);
    await wrapper.vm.$nextTick();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    const init = fetchSpy.mock.calls[0][1] as RequestInit;
    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/administration/user/");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({
      username: "newbie",
      email: "new@example.com",
      first_name: "New",
      last_name: "Bie",
      password1: "Pass-Word-1234!",
      password2: "Pass-Word-1234!",
      is_superuser: false,
    });
    expect(pushMock).toHaveBeenCalledWith("/settings/user/12/");
  });

  async function submit(status: number, body: unknown = {}, statusText = "") {
    mockFetch(status, body, statusText);
    const wrapper = mountForm();
    fill(wrapper);
    await wrapper.vm.$nextTick();
    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();
  }

  test("a 400 stays on the page and shows every reason", async () => {
    await submit(400, { username: ["Taken"], password1: ["Too common"] });

    expect(useErrorStore().message).toBe("Taken || Too common");
    expect(useErrorStore().showErrorModal).toBe(true);
    expect(pushMock).not.toHaveBeenCalled();
  });

  test("a 403 goes to the forbidden page", async () => {
    await submit(403);

    expect(pushMock).toHaveBeenCalledWith({ name: "forbidden" });
  });

  test("any other error goes to the server error page", async () => {
    await submit(500, {}, "Broken");

    expect(pushMock).toHaveBeenCalledWith({ name: "server-error" });
    expect(useErrorStore().message).toBe("Broken");
  });
});
