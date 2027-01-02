import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import i18n from "@/i18n.ts";
import { ProfilePage } from "./index.ts";
import { ProfileDetails } from "@/components/profile/profile_details";
import { ProfilePictureUpload } from "@/components/profile/profile_picture";
import { ProfilePassword } from "@/components/profile/profile_password";
import { ProfileTwoFactor } from "@/components/profile/profile_two_factor";
import { ProfileOAuthApplications } from "@/components/profile/profile_oauth_applications";
import { ProfileCalendarSync } from "@/components/profile/profile_calendar_sync";

const CALENDAR_SYNC = {
  method: "off",
  email: "",
  providers: {
    google: { configured: false, connected: false, account_email: "", needs_reconnect: false },
    microsoft: { configured: false, connected: false, account_email: "", needs_reconnect: false },
  },
  failed_count: 0,
  pending_count: 0,
};

describe("ProfilePage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    // The two-factor and calendar panels want an object, the OAuth list wants an array
    vi.spyOn(globalThis, "fetch").mockImplementation((input) =>
      Promise.resolve({
        status: 200,
        statusText: "",
        json: () =>
          Promise.resolve(
            String(input).includes("two_factor")
              ? { methods: [], email: "", recovery_codes_remaining: 0 }
              : String(input).includes("calendar_sync")
                ? CALENDAR_SYNC
                : [],
          ),
      } as Response),
    );
  });

  afterEach(() => vi.restoreAllMocks());

  test("has a main heading and every profile section", async () => {
    const wrapper = mount(ProfilePage, { global: { plugins: [i18n] } });
    await flushPromises();

    expect(wrapper.find("h1#main-title").text()).toBe("My Profile");
    for (const section of [ProfileDetails, ProfilePictureUpload, ProfilePassword, ProfileTwoFactor, ProfileCalendarSync, ProfileOAuthApplications]) {
      expect(wrapper.findComponent(section).exists()).toBe(true);
    }
  });
});
