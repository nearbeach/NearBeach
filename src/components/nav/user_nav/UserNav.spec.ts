import {afterEach, beforeEach, describe, expect, test} from "vitest";
import {enableAutoUnmount, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import {useNavStore} from "@/stores/nav/nav.ts";
import {UserNav} from "./index.ts";

function mountUserNav() {
	return mount(UserNav, {
		// isVisible() needs the element in the document
		attachTo: document.body,
		global: {stubs: {UserNavMenu: true, NavMenuLogout: true}},
	});
}

enableAutoUnmount(afterEach);

describe("UserNav", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	test("is hidden until the user opens it", () => {
		const nav = mountUserNav().find("nav.user-nav");

		expect(nav.exists()).toBe(true);
		expect(nav.isVisible()).toBe(false);
	});

	test("shows when the user menu is opened and hides when it is closed", async () => {
		const wrapper = mountUserNav();
		const navStore = useNavStore();

		navStore.toggleUserNav();
		await wrapper.vm.$nextTick();
		expect(wrapper.find("nav.user-nav").isVisible()).toBe(true);

		navStore.toggleUserNav();
		await wrapper.vm.$nextTick();
		expect(wrapper.find("nav.user-nav").isVisible()).toBe(false);
	});

	test("holds the user menu links and the logout link", () => {
		const wrapper = mountUserNav();

		expect(wrapper.find(".nav-bar--menu--list user-nav-menu-stub").exists()).toBe(true);
		expect(wrapper.find(".nav-bar--settings--list nav-menu-logout-stub").exists()).toBe(true);
	});

	test("is a navigation landmark", () => {
		expect(mountUserNav().find("nav").attributes("role")).toBe("navigation");
	});
});
