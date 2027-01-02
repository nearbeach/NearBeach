// stores/nav.spec.ts
import {setActivePinia, createPinia} from "pinia";
import {describe, test, expect, beforeEach} from "vitest";
import {useNavStore} from "./nav.ts";

describe('Nav - check "toggleNav" action works', () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	test("Make sure the toggleNav function updates the isNavOpen from false to true", () => {
		const nav = useNavStore();

		// Expect isNavOpen to be false by default
		expect(nav.isNavOpen).toBe(false);

		// Activate the toggleNav action
		nav.toggleNav();

		// Expect isNavOpen to be true now
		expect(nav.isNavOpen).toBe(true);
	});

	test("Make sure the toggleNav function updates the isNavOpen from true to false", () => {
		const nav = useNavStore();

		// Update the isNavOpen to true
		nav.isNavOpen = true;
		expect(nav.isNavOpen).toBe(true);

		// Active the toggleNav action
		nav.toggleNav();

		// Expect isNavOpen to be false now
		expect(nav.isNavOpen).toBe(false);
	});
});

describe('Nav - check "toggleUserNav" action works', () => {
	beforeEach(() => {
		setActivePinia(createPinia());
	});

	test("the user menu starts closed", () => {
		const nav = useNavStore();

		expect(nav.isUserNavOpen).toBe(false);
	});

	test("toggleUserNav opens the user menu and closes the main menu", () => {
		const nav = useNavStore();
		nav.isNavOpen = true;

		nav.toggleUserNav();

		expect(nav.isUserNavOpen).toBe(true);
		expect(nav.isNavOpen).toBe(false);
	});

	test("toggleUserNav closes an open user menu", () => {
		const nav = useNavStore();
		nav.isUserNavOpen = true;

		nav.toggleUserNav();

		expect(nav.isUserNavOpen).toBe(false);
	});

	test("opening the main menu closes the user menu", () => {
		const nav = useNavStore();
		nav.isUserNavOpen = true;

		nav.toggleNav();

		expect(nav.isNavOpen).toBe(true);
		expect(nav.isUserNavOpen).toBe(false);
	});
});
