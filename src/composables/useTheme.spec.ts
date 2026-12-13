import { afterEach, describe, expect, test } from "vitest";
import { applyTheme, normaliseTheme } from "./useTheme.ts";

describe("useTheme", () => {
  afterEach(() => {
    document.documentElement.classList.remove("dark");
  });

  test("dark adds the dark class", () => {
    expect(applyTheme("dark")).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });

  test("light removes the dark class again", () => {
    applyTheme("dark");
    expect(applyTheme("light")).toBe("light");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });

  test("anything unknown falls back to light", () => {
    for (const value of [undefined, null, "", "neon", 3]) {
      expect(normaliseTheme(value)).toBe("light");
    }
    expect(applyTheme("neon")).toBe("light");
  });
});
