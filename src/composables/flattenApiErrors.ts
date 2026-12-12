// composable/flattenApiErrors

/**
 * The API answers a refused request with field errors ({"name": ["..."]}), a rule ({"detail": "..."}) or a plain
 * string. Turn any of them into one line to show the user.
 */
export function flattenApiErrors(data: unknown): string {
    if (typeof data === "string") {
        return data;
    }

    if (Array.isArray(data)) {
        return data.map(flattenApiErrors).join(" || ");
    }

    if (data !== null && typeof data === "object") {
        return Object.values(data).map(flattenApiErrors).join(" || ");
    }

    return String(data ?? "");
}
