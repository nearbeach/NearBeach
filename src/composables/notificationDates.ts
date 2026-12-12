// composable/notificationDates
// <input type="datetime-local"> wants "YYYY-MM-DDTHH:mm" in local time, the API speaks ISO strings

function pad(value: number): string {
    return value.toString().padStart(2, "0");
}

export function isoToLocalInput(iso: string | null | undefined): string {
    if (!iso) {
        return "";
    }

    const date = new Date(iso);
    if (isNaN(date.getTime())) {
        return "";
    }

    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function localInputToIso(value: string | null | undefined): string {
    if (!value) {
        return "";
    }

    const date = new Date(value);

    return isNaN(date.getTime()) ? "" : date.toISOString();
}
