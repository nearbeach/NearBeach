import {afterEach, beforeEach, describe, expect, test, vi} from "vitest";
import {flushPromises, mount} from "@vue/test-utils";
import {createPinia, setActivePinia} from "pinia";
import i18n from "@/i18n.ts";
import {useRequestForChangeStore} from "@/stores/request_for_change/request_for_change.ts";
import RequestForChange from "./RequestForChange.vue";

const {pushMock} = vi.hoisted(() => ({pushMock: vi.fn()}));
vi.mock("@/router/router.ts", () => ({default: {push: pushMock}}));
vi.mock("vue-router", () => ({
	useRoute: () => ({params: {id: "5"}, meta: {destination: "request_for_change"}}),
	useRouter: () => ({push: vi.fn()}),
}));

const stubs = {
	GeneralDetailComponent: true, AccessComponent: true, PublicLinks: true,
	DocumentComponent: true, AuditComponent: true, NotesComponent: true, LinkObjects: true,
	RfcDetails: true, RfcPlan: true, RfcStatusComponent: true, ChangeTaskList: true,
};

describe("RequestForChange page", () => {
	beforeEach(() => {
		setActivePinia(createPinia());
		pushMock.mockReset();
	});

	afterEach(() => {
		vi.restoreAllMocks();
	});

	test("loads the request for change from the route id", async () => {
		const store = useRequestForChangeStore();
		const spy = vi.spyOn(store, "load").mockResolvedValue(200);

		mount(RequestForChange, {global: {plugins: [i18n], stubs}});
		await flushPromises();

		expect(spy).toHaveBeenCalledWith(5);
		expect(pushMock).not.toHaveBeenCalled();
	});

	test("a 403 goes to the forbidden page", async () => {
		vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(403);

		mount(RequestForChange, {global: {plugins: [i18n], stubs}});
		await flushPromises();

		expect(pushMock).toHaveBeenCalledWith({name: "forbidden"});
	});

	test("a 404 goes to the not found page", async () => {
		vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(404);

		mount(RequestForChange, {global: {plugins: [i18n], stubs}});
		await flushPromises();

		expect(pushMock).toHaveBeenCalledWith({name: "not-found"});
	});

	test("any other status goes to the server error page", async () => {
		vi.spyOn(useRequestForChangeStore(), "load").mockResolvedValue(500);

		mount(RequestForChange, {global: {plugins: [i18n], stubs}});
		await flushPromises();

		expect(pushMock).toHaveBeenCalledWith({name: "server-error"});
	});
});
