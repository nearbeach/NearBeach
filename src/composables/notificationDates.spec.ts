import { describe, expect, test } from "vitest";
import { isoToLocalInput, localInputToIso } from "@/composables/notificationDates.ts";

describe("notificationDates", () => {
  test("an ISO string becomes a local datetime-local value", () => {
    const iso = new Date(2030, 0, 5, 9, 7).toISOString();

    expect(isoToLocalInput(iso)).toBe("2030-01-05T09:07");
  });

  test("a local value becomes an ISO string for the same moment", () => {
    expect(localInputToIso("2030-01-05T09:07")).toBe(new Date(2030, 0, 5, 9, 7).toISOString());
  });

  test("going there and back keeps the value", () => {
    expect(isoToLocalInput(localInputToIso("2031-12-31T23:59"))).toBe("2031-12-31T23:59");
  });

  test.each([null, undefined, "", "not a date"])("%s gives an empty string", (value) => {
    expect(isoToLocalInput(value)).toBe("");
    expect(localInputToIso(value)).toBe("");
  });
});
