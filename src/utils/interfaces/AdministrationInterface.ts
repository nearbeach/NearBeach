import type {
    ADDITIVE_FIELDS,
    ADMINISTRATION_LEVEL_FIELDS,
    OBJECT_LEVEL_FIELDS,
} from "@/utils/administration.ts";

export type PermissionSetFieldName =
    typeof ADMINISTRATION_LEVEL_FIELDS[number]
    | typeof OBJECT_LEVEL_FIELDS[number]
    | typeof ADDITIVE_FIELDS[number];

export type PermissionSetAdminInterface = {
    id: number,
    name: string,
} & Record<PermissionSetFieldName, number>;

export interface GroupAdminInterface {
    id: number,
    name: string,
    parent_group: number | null,
    parent_group_name: string | null,
}

export interface UserAdminInterface {
    id: number,
    username: string,
    first_name: string,
    last_name: string,
    email: string,
    is_active: boolean,
    is_superuser: boolean,
    last_login: string | null,
}

export interface UserGroupAdminInterface {
    id: number,
    user: number,
    username: string,
    first_name: string,
    last_name: string,
    email: string,
    group: number,
    group_name: string,
    permission_set: number,
    permission_set_name: string,
    group_leader: boolean,
}

export interface PagedInterface<T> {
    count: number,
    next: string | null,
    previous: string | null,
    results: T[],
}
