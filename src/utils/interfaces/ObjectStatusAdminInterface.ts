import type {HigherOrderStatusInterface} from "@/utils/interfaces/stores/HigherOrderStatusInterface.ts";

export type ObjectStatusDestination = "requirement" | "requirement_item" | "project" | "task";

export interface ObjectStatusAdminInterface {
    id: number,
    status: string,
    higher_order_status: HigherOrderStatusInterface,
    sort_order: number,
    // Live objects in this status
    object_count: number,
}

export interface ObjectStatusPayloadInterface {
    status: string,
    higher_order_status: string,
}
