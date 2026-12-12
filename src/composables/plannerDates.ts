// composables/plannerDates
// Date helpers for the planner calendar. Everything works in the browser's local time zone.

export const DAYS_IN_WEEK = 7;
export const WEEKS_IN_MONTH_GRID = 6;

export function startOfDay(date: Date): Date {
    return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

export function addDays(date: Date, days: number): Date {
    // Built from the parts so a daylight saving change never shifts the day
    return new Date(date.getFullYear(), date.getMonth(), date.getDate() + days, date.getHours(), date.getMinutes());
}

// Weeks start on Monday
export function startOfWeek(date: Date): Date {
    const day = startOfDay(date);
    const offset = (day.getDay() + 6) % DAYS_IN_WEEK;
    return addDays(day, -offset);
}

export function isSameDay(a: Date, b: Date): boolean {
    return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate();
}

// The days shown for the month containing `anchor` - always 6 whole weeks
export function monthGridDays(anchor: Date): Date[] {
    const first = startOfWeek(new Date(anchor.getFullYear(), anchor.getMonth(), 1));
    return Array.from({length: DAYS_IN_WEEK * WEEKS_IN_MONTH_GRID}, (_, index) => addDays(first, index));
}

export function weekDays(anchor: Date): Date[] {
    const first = startOfWeek(anchor);
    return Array.from({length: DAYS_IN_WEEK}, (_, index) => addDays(first, index));
}

// The range the calendar needs events for: [start, end)
export function visibleRange(anchor: Date, mode: "month" | "week"): { start: Date; end: Date } {
    const days = mode === "month" ? monthGridDays(anchor) : weekDays(anchor);
    return {start: days[0] as Date, end: addDays(days[days.length - 1] as Date, 1)};
}

// An event is on a day if it overlaps any part of it
export function eventIsOnDay(event: { start_date: string; end_date: string }, day: Date): boolean {
    const dayStart = startOfDay(day);
    const dayEnd = addDays(dayStart, 1);
    return new Date(event.start_date) < dayEnd && new Date(event.end_date) > dayStart;
}

// Value for <input type="datetime-local"> in local time
export function toLocalInputValue(iso: string): string {
    const date = new Date(iso);
    const pad = (value: number) => String(value).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function fromLocalInputValue(value: string): string {
    return new Date(value).toISOString();
}
