import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { WlkButton } from "whelk-ui";
import { useUserStore } from "@/stores/user/user.ts";
import i18n from "@/i18n.ts";
import ProfilePictureUpload from "./ProfilePictureUpload.vue";

function mockFetch(status: number, body: unknown = {}, statusText = "") {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText,
    json: () => Promise.resolve(body),
  } as Response);
}

function mountUpload() {
  return mount(ProfilePictureUpload, { global: { plugins: [i18n] }, attachTo: document.body });
}

// jsdom lets us set files on an input through defineProperty
function chooseFile(wrapper: ReturnType<typeof mountUpload>, file: File) {
  const input = wrapper.find("#profile-picture-file");
  Object.defineProperty(input.element, "files", { value: [file], configurable: true });
  return input.trigger("change");
}

describe("ProfilePictureUpload", () => {
  beforeEach(() => setActivePinia(createPinia()));
  afterEach(() => vi.restoreAllMocks());

  test("without a picture there is no remove button", () => {
    const wrapper = mountUpload();

    expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
    expect(wrapper.find("#profile-picture-file").attributes("accept")).toContain("image/png");
  });

  test("choosing a file uploads it as multipart and updates the store", async () => {
    const fetchSpy = mockFetch(200, { profile_picture: "abc", profile_picture_path: "/private/abc" });
    const wrapper = mountUpload();

    await chooseFile(wrapper, new File(["x"], "me.png", { type: "image/png" }));
    await flushPromises();

    const [url, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/profile/picture/");
    expect(init.method).toBe("POST");
    expect((init.body as FormData).get("file")).toBeInstanceOf(File);
    expect(useUserStore().profile_picture_path).toBe("/private/abc");
    expect(wrapper.find('[role="status"]').text()).toBe("Your profile picture has been updated.");
  });

  test("a rejected file shows the server's message", async () => {
    mockFetch(400, { file: ["Upload a valid image."] });
    const wrapper = mountUpload();

    await chooseFile(wrapper, new File(["x"], "bad.png", { type: "image/png" }));
    await flushPromises();

    expect(wrapper.find('[role="alert"]').text()).toBe("Upload a valid image.");
    expect(useUserStore().profile_picture_path).toBe("");
  });

  test("remove deletes the picture and clears the store", async () => {
    useUserStore().$patch({ profile_picture: "abc", profile_picture_path: "/private/abc" });
    const fetchSpy = mockFetch(200, { profile_picture: null, profile_picture_path: null });
    const wrapper = mountUpload();

    await wrapper.findComponent(WlkButton).trigger("click");
    await flushPromises();

    expect((fetchSpy.mock.calls[0][1] as RequestInit).method).toBe("DELETE");
    expect(useUserStore().profile_picture_path).toBe("");
    expect(wrapper.findComponent(WlkButton).exists()).toBe(false);
  });
});
