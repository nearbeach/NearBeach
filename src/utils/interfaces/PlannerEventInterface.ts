export interface PlannerEventInterface {
    id: number;
    title: string;
    notes: string;
    start_date: string;
    end_date: string;
    all_day: boolean;
    project: number | null;
    task: number | null;
    requirement: number | null;
    requirement_item: number | null;
    invitees: number[];
    send_invite: boolean;
    object_destination: string | null;
    object_id: number | null;
    object_title: string | null;
    // Where the copy in the user's own calendar is up to; null when calendar sync is off
    sync_status?: { target: string; status: "pending" | "synced" | "failed" } | null;
}

// What the modal sends when booking or changing time
export type PlannerEventBodyType = Partial<
    Omit<PlannerEventInterface, "id" | "object_destination" | "object_id" | "object_title" | "sync_status">
>;
