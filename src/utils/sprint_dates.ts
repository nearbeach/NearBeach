/** Helpers for turning sprint timestamps into date-input values and back */

export function toDateInput(value: string | null | undefined): string {
	return value ? value.slice(0, 10) : "";
}

export function startOfDay(date: string): string {
	return `${date}T00:00:00Z`;
}

export function endOfDay(date: string): string {
	return `${date}T23:59:59Z`;
}

/** Where a bar starts and how wide it is, as percentages of the sprint. Null when the object has no dates */
export function ganttBar(
	sprintStart: string,
	sprintEnd: string,
	start: string | null,
	end: string | null,
): { left: number, width: number } | null {
	if (!start || !end) {
		return null;
	}

	const total = Date.parse(sprintEnd) - Date.parse(sprintStart);
	if (!(total > 0)) {
		return null;
	}

	// Keep the bar inside the sprint
	const from = Math.min(Math.max(Date.parse(start), Date.parse(sprintStart)), Date.parse(sprintEnd));
	const to = Math.min(Math.max(Date.parse(end), from), Date.parse(sprintEnd));

	return {
		left: ((from - Date.parse(sprintStart)) / total) * 100,
		width: Math.max(((to - from) / total) * 100, 1),
	};
}
