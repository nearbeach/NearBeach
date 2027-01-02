import {describe, expect, test} from "vitest";
import {mount} from "@vue/test-utils";
import i18n from "@/i18n.ts";
import NavMenuItem from "@/components/nav/nav_component/nav_menu/nav_menu_item/NavMenuItem.vue";
import {UserNavMenu} from "./index.ts";

function menuItems() {
	const wrapper = mount(UserNavMenu, {
		global: {plugins: [i18n], stubs: {NavMenuItem: true}},
	});
	return wrapper.findAllComponents(NavMenuItem);
}

describe("UserNavMenu", () => {
	test("offers My Profile and My Planner, in that order", () => {
		const items = menuItems();

		expect(items).toHaveLength(2);
		expect(items.map((item) => item.props("title"))).toEqual(["My Profile", "My Planner"]);
	});

	test("My Profile links to the profile page", () => {
		const profile = menuItems()[0];

		expect(profile.props("routeAddress")).toBe("/profile/");
		expect(profile.props("destination")).toBe("My Profile");
		expect(profile.props("overrideAriaLabel")).toBe("My Profile");
	});

	test("My Planner links to the planner page", () => {
		const planner = menuItems()[1];

		expect(planner.props("routeAddress")).toBe("/planner/");
		expect(planner.props("destination")).toBe("My Planner");
		expect(planner.props("overrideAriaLabel")).toBe("My Planner");
	});
});
