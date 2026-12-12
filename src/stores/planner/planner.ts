// stores/planner.ts
import {defineStore} from "pinia";
import {safeFetch} from "@/composables/safeFetch.ts";
import {getCsrfToken} from "@/composables/getCsrfToken.ts";
import {visibleRange} from "@/composables/plannerDates.ts";
import {useErrorStore} from "@/stores/error/error.ts";
import type {PlannerEventBodyType, PlannerEventInterface} from "@/utils/interfaces/PlannerEventInterface.ts";

const URL = "/api/v1/planner_event/";

const JSON_HEADERS = () => ({
    "Content-Type": "application/json",
    "X-CSRFTOKEN": getCsrfToken(),
});

export const usePlannerStore = defineStore("planner", {
    state: () => ({
        events: [] as PlannerEventInterface[],
        mode: "month" as "month" | "week",
        anchor: new Date() as Date,
        isLoading: false as boolean,
        // The event being edited - null while booking a new one
        editingEvent: null as PlannerEventInterface | null,
        showEventModal: false as boolean,
    }),
    actions: {
        setError(message: string) {
            const errorStore = useErrorStore();
            errorStore.setError(message);
            errorStore.showErrorModal = true;
        },
        // Pulls a readable message out of a 400 - field errors or a plain string
        async readBadRequest(response: Response): Promise<string> {
            const data: Record<string, string[]> | string = await response.json();
            return typeof data === "string" ? data : Object.values(data).flat().join(" || ");
        },
        async loadEvents() {
            const {start, end} = visibleRange(this.anchor, this.mode);
            this.isLoading = true;
            const response = await safeFetch(
                `${URL}?start=${encodeURIComponent(start.toISOString())}&end=${encodeURIComponent(end.toISOString())}`,
                {method: "GET", headers: {"Content-Type": "application/json"}},
            );
            this.isLoading = false;

            if (response.status === 200) {
                this.events = await response.json();
                return;
            }
            this.setError(response.statusText);
        },
        async saveEvent(body: PlannerEventBodyType): Promise<boolean> {
            const isEdit = this.editingEvent !== null;
            const response = await safeFetch(
                isEdit ? `${URL}${this.editingEvent?.id}/` : URL,
                {method: isEdit ? "PATCH" : "POST", headers: JSON_HEADERS(), body: JSON.stringify(body)},
            );

            switch (response.status) {
                case 200:
                case 201:
                    await this.loadEvents();
                    return true;
                case 400:
                    this.setError(await this.readBadRequest(response));
                    return false;
                default:
                    this.setError(response.statusText);
                    return false;
            }
        },
        async deleteEvent(id: number): Promise<boolean> {
            const response = await safeFetch(`${URL}${id}/`, {method: "DELETE", headers: JSON_HEADERS()});

            if (response.status === 204) {
                this.events = this.events.filter((event) => event.id !== id);
                return true;
            }
            this.setError(response.statusText);
            return false;
        },
        openEventModal(event: PlannerEventInterface | null) {
            this.editingEvent = event;
            this.showEventModal = true;
        },
        // Moves the visible period by one month or week
        step(direction: 1 | -1) {
            const next = new Date(this.anchor);
            if (this.mode === "month") {
                next.setDate(1);
                next.setMonth(next.getMonth() + direction);
            } else {
                next.setDate(next.getDate() + direction * 7);
            }
            this.anchor = next;
        },
    },
});
