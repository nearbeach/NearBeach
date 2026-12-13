// Shared definitions for the Request for Change screens. The numbers match NearBeach/utils/enums/request_for_change_enums.py

export enum RfcStatus {
    DRAFT = 1,
    WAITING_FOR_APPROVAL = 2,
    APPROVED = 3,
    STARTED = 4,
    FINISHED = 5,
    REJECTED = 6,
    PAUSED = 7,
    READY_FOR_QA = 8,
    FAILED = 9,
}

// Moves the "status" endpoint accepts - mirrors STATUS_TRANSITIONS in RequestForChangeService.py
export const RFC_TRANSITIONS: Record<number, RfcStatus[]> = {
    [RfcStatus.WAITING_FOR_APPROVAL]: [RfcStatus.DRAFT],
    [RfcStatus.REJECTED]: [RfcStatus.DRAFT],
    [RfcStatus.APPROVED]: [RfcStatus.STARTED],
    [RfcStatus.STARTED]: [RfcStatus.PAUSED, RfcStatus.READY_FOR_QA, RfcStatus.FINISHED, RfcStatus.FAILED],
    [RfcStatus.PAUSED]: [RfcStatus.STARTED, RfcStatus.FAILED],
    [RfcStatus.READY_FOR_QA]: [RfcStatus.STARTED, RfcStatus.FINISHED, RfcStatus.FAILED],
};

// Statuses that end the life of a request for change
export const RFC_CLOSED = [RfcStatus.FINISHED, RfcStatus.FAILED, RfcStatus.REJECTED];

// Maps a status to the higher order status the search cards colour by
export function rfcHigherOrderStatus(status: number): string {
    if (RFC_CLOSED.includes(status)) {
        return "closed";
    }
    if (status === RfcStatus.DRAFT) {
        return "backlog";
    }
    if (status === RfcStatus.PAUSED) {
        return "blocked";
    }
    return "normal";
}

// Moves a single change task can make once its request for change is running - mirrors CHANGE_TASK_TRANSITIONS in ChangeTaskService.py
export const CHANGE_TASK_TRANSITIONS: Record<number, RfcStatus[]> = {
    [RfcStatus.APPROVED]: RFC_TRANSITIONS[RfcStatus.APPROVED] ?? [],
    [RfcStatus.STARTED]: RFC_TRANSITIONS[RfcStatus.STARTED] ?? [],
    [RfcStatus.PAUSED]: RFC_TRANSITIONS[RfcStatus.PAUSED] ?? [],
    [RfcStatus.READY_FOR_QA]: RFC_TRANSITIONS[RfcStatus.READY_FOR_QA] ?? [],
};

// Statuses that end a change task - finishing or failing one can not be undone
export const CHANGE_TASK_CLOSING = [RfcStatus.FINISHED, RfcStatus.FAILED];
