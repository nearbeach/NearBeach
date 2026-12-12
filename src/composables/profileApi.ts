// composable/profileApi
import { safeFetch } from "@/composables/safeFetch.ts";
import { getCsrfToken } from "@/composables/getCsrfToken.ts";

export interface ProfileApiResult<T = Record<string, unknown>> {
    status: number;
    statusText: string;
    data: T;
}

/**
 * Call a /api/v1/profile/ endpoint. Never rejects (see safeFetch); `data` is {} when there is no JSON body.
 * Pass FormData for file uploads - the browser then sets the multipart header itself.
 */
export async function profileApi<T = Record<string, unknown>>(
    path: string,
    method: "GET" | "POST" | "PATCH" | "DELETE",
    body?: Record<string, unknown> | FormData,
): Promise<ProfileApiResult<T>> {
    const headers: Record<string, string> = { "X-CSRFTOKEN": getCsrfToken() };
    if (body !== undefined && !(body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const response = await safeFetch(`/api/v1/profile/${path}`, {
        method,
        headers,
        body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body),
    });

    let data = {} as T;
    try {
        data = (await response.json()) as T;
    } catch {
        // 204 and network failures have no body
    }

    return { status: response.status, statusText: response.statusText, data };
}

/** First readable message out of a DRF error body ({field: ["msg"]} or {detail: "msg"}) */
export function firstError(data: unknown, fallback: string): string {
    if (data && typeof data === "object") {
        for (const value of Object.values(data as Record<string, unknown>)) {
            if (Array.isArray(value) && typeof value[0] === "string") return value[0];
            if (typeof value === "string") return value;
        }
    }
    return fallback;
}
