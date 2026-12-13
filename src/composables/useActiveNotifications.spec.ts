import { afterEach, describe, expect, test, vi } from "vitest";
import { useActiveNotifications } from "@/composables/useActiveNotifications.ts";

function mockFetch(status: number, body: unknown) {
  return vi.spyOn(globalThis, "fetch").mockResolvedValue({
    status,
    json: () => Promise.resolve(body),
  } as Response);
}

describe("useActiveNotifications", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  test("the dashboard asks the logged in endpoint", async () => {
    const fetchSpy = mockFetch(200, [{ id: 1, header: "H", message: "M" }]);
    const { notifications, loadNotifications } = useActiveNotifications("dashboard");

    await loadNotifications();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/notification/active/?location=dashboard");
    expect(notifications.value).toEqual([{ id: 1, header: "H", message: "M" }]);
  });

  test("the login screen asks the public endpoint", async () => {
    const fetchSpy = mockFetch(200, []);

    await useActiveNotifications("login").loadNotifications();

    expect(fetchSpy.mock.calls[0][0]).toBe("/api/v1/notification/login/");
  });

  test("a failed request leaves the list empty", async () => {
    mockFetch(500, {});
    const { notifications, loadNotifications } = useActiveNotifications("login");

    await loadNotifications();

    expect(notifications.value).toEqual([]);
  });

  test("a network failure leaves the list empty", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("offline"));
    const { notifications, loadNotifications } = useActiveNotifications("dashboard");

    await loadNotifications();

    expect(notifications.value).toEqual([]);
  });

  test("an unexpected body leaves the list empty", async () => {
    mockFetch(200, { detail: "nope" });
    const { notifications, loadNotifications } = useActiveNotifications("dashboard");

    await loadNotifications();

    expect(notifications.value).toEqual([]);
  });

  test("a body that is not JSON leaves the list empty", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      status: 200,
      json: () => Promise.reject(new Error("bad json")),
    } as Response);
    const { notifications, loadNotifications } = useActiveNotifications("dashboard");

    await loadNotifications();

    expect(notifications.value).toEqual([]);
  });
});
