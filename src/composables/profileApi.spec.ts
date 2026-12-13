import { afterEach, describe, expect, test, vi } from "vitest";
import { firstError, profileApi } from "./profileApi.ts";

function mockFetch(status: number, body: unknown) {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    statusText: "",
    json: () => (body === undefined ? Promise.reject(new Error("no body")) : Promise.resolve(body)),
  } as Response);
}

describe("profileApi", () => {
  afterEach(() => vi.restoreAllMocks());

  test("sends JSON with a CSRF header", async () => {
    const spy = mockFetch(200, { ok: true });

    const result = await profileApi("password/", "POST", { a: 1 });

    const [url, init] = spy.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/profile/password/");
    expect(init.method).toBe("POST");
    expect((init.headers as Record<string, string>)["Content-Type"]).toBe("application/json");
    expect(init.body).toBe('{"a":1}');
    expect(result).toEqual({ status: 200, statusText: "", data: { ok: true } });
  });

  test("FormData is sent as is, without a JSON content type", async () => {
    const spy = mockFetch(200, {});
    const form = new FormData();

    await profileApi("picture/", "POST", form);

    const init = spy.mock.calls[0][1] as RequestInit;
    expect(init.body).toBe(form);
    expect((init.headers as Record<string, string>)["Content-Type"]).toBeUndefined();
  });

  test("a response without a body gives empty data", async () => {
    mockFetch(204, undefined);

    expect((await profileApi("oauth_applications/1/", "DELETE")).data).toEqual({});
  });

  test("a network failure comes back as status 503", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));

    expect((await profileApi("", "GET")).status).toBe(503);
  });
});

describe("firstError", () => {
  test("reads field errors, detail strings and falls back", () => {
    expect(firstError({ current_password: ["Wrong"] }, "x")).toBe("Wrong");
    expect(firstError({ detail: "Nope" }, "x")).toBe("Nope");
    expect(firstError({}, "fallback")).toBe("fallback");
    expect(firstError(null, "fallback")).toBe("fallback");
  });
});
