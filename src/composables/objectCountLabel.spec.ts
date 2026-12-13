import { describe, expect, test } from "vitest";
import i18n from "@/i18n.ts";
import { objectCountLabel } from "@/composables/objectCountLabel.ts";

const t = i18n.global.t as unknown as (key: string, values?: Record<string, unknown>) => string;

describe("objectCountLabel", () => {
  test.each([
    [0, "Nothing in it"],
    [1, "1 object"],
    [2, "2 objects"],
    [1250, "1250 objects"],
  ])("%i is %s", (count, expected) => {
    expect(objectCountLabel(t, count)).toBe(expected);
  });
});
