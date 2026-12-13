import {describe, expect, test} from "vitest";
import {RFC_TRANSITIONS, RfcStatus, rfcHigherOrderStatus} from "@/utils/rfc.ts";

describe("rfc helpers", () => {
	test("closed statuses map to closed", () => {
		for (const status of [RfcStatus.FINISHED, RfcStatus.FAILED, RfcStatus.REJECTED]) {
			expect(rfcHigherOrderStatus(status)).toBe("closed");
		}
	});

	test("draft is backlog, paused is blocked, the rest are normal", () => {
		expect(rfcHigherOrderStatus(RfcStatus.DRAFT)).toBe("backlog");
		expect(rfcHigherOrderStatus(RfcStatus.PAUSED)).toBe("blocked");
		expect(rfcHigherOrderStatus(RfcStatus.STARTED)).toBe("normal");
		expect(rfcHigherOrderStatus(RfcStatus.WAITING_FOR_APPROVAL)).toBe("normal");
	});

	test("a draft and the closed statuses have no moves of their own", () => {
		expect(RFC_TRANSITIONS[RfcStatus.DRAFT]).toBeUndefined();
		expect(RFC_TRANSITIONS[RfcStatus.FINISHED]).toBeUndefined();
		expect(RFC_TRANSITIONS[RfcStatus.FAILED]).toBeUndefined();
	});

	test("an approved request for change can only be started", () => {
		expect(RFC_TRANSITIONS[RfcStatus.APPROVED]).toEqual([RfcStatus.STARTED]);
	});
});

describe("change task transitions", () => {
	test("only the running statuses have moves", async () => {
		const {CHANGE_TASK_TRANSITIONS} = await import("@/utils/rfc.ts");

		expect(Object.keys(CHANGE_TASK_TRANSITIONS).map(Number).sort()).toEqual([3, 4, 7, 8]);
		expect(CHANGE_TASK_TRANSITIONS[3]).toEqual([4]);
		expect(CHANGE_TASK_TRANSITIONS[4]).toEqual([7, 8, 5, 9]);
	});
});
