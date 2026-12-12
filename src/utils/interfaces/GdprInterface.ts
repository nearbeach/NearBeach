export type GdprType = "customer" | "organisation" | "user";

export type GdprObjectKind = "project" | "requirement" | "requirement_item" | "task";

export interface GdprSearchResultInterface {
    value: number,
    label: string,
}

export interface GdprObjectInterface {
    id: number,
    title: string,
    status: string,
    // The requirement a requirement item belongs to - its page is under it
    parent_id: number | null,
}

export type GdprObjectGroupsInterface = Record<GdprObjectKind, GdprObjectInterface[]>;

export interface GdprPreviewInterface {
    type: GdprType,
    id: number,
    user_action_required: GdprObjectGroupsInterface,
    data_to_be_deleted: GdprObjectGroupsInterface,
    will_also_delete: { label: string, count: number }[],
    // Users only: how many rows say they created or changed them
    repointed?: number,
}

export interface GdprResultInterface {
    overwritten: number,
    files_deleted: number,
    files_failed: number,
}
