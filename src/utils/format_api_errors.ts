/** Turns whatever the API sent for a 400 into one readable line: a message, or DRF field errors like {"end_date": ["..."]} */
export function formatApiErrors(data: unknown): string {
	if (typeof data === "string") {
		return data;
	}

	if (Array.isArray(data)) {
		return data.map(formatApiErrors).join(" ");
	}

	if (data !== null && typeof data === "object") {
		return Object.values(data as Record<string, unknown>).map(formatApiErrors).join(" ");
	}

	return String(data ?? "");
}
