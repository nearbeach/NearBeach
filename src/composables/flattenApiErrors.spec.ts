import { describe, expect, test } from "vitest";
import { flattenApiErrors } from "@/composables/flattenApiErrors.ts";

describe("flattenApiErrors", () => {
  test("a string is returned as it is", () => {
    expect(flattenApiErrors("Nope")).toBe("Nope");
  });

  test("field errors are joined", () => {
    expect(flattenApiErrors({ name: ["Too long"], email: ["Bad", "Worse"] })).toBe("Too long || Bad || Worse");
  });

  test("a detail message is returned", () => {
    expect(flattenApiErrors({ detail: "Not allowed" })).toBe("Not allowed");
  });

  test("a list is joined", () => {
    expect(flattenApiErrors(["a", "b"])).toBe("a || b");
  });

  test("nested errors are flattened", () => {
    expect(flattenApiErrors({ password1: { 0: "Too short" } })).toBe("Too short");
  });

  test.each([null, undefined])("%s gives an empty string", (value) => {
    expect(flattenApiErrors(value)).toBe("");
  });

  test("a number is turned into text", () => {
    expect(flattenApiErrors(5)).toBe("5");
  });
});
