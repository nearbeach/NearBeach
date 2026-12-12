// utils/administration
// The administration_* permission fields, and what each level of them allows (see Architecture.md)

export const ADMIN_PERMISSION_SET = "administration_create_permission_set";
export const ADMIN_GROUP = "administration_create_group";
export const ADMIN_USER = "administration_create_user";
export const ADMIN_ASSIGN = "administration_assign_user_to_group";

// Whoever can assign people also needs to read the lists they pick from
export const READ_FIELDS = {
    permission_set: [ADMIN_PERMISSION_SET, ADMIN_ASSIGN],
    group: [ADMIN_GROUP, ADMIN_ASSIGN],
    user: [ADMIN_USER, ADMIN_ASSIGN],
};

// Levels: 1 view, 2 edit, 3 create, 4 delete
export const LEVEL_VIEW = 1;
export const LEVEL_EDIT = 2;
export const LEVEL_CREATE = 3;
export const LEVEL_DELETE = 4;

// The built-in Administration group and permission set - they can not be changed or deleted
export const PROTECTED_ID = 1;

// Fields of a permission set, in the order the form shows them
export const ADMINISTRATION_LEVEL_FIELDS = [
    ADMIN_ASSIGN,
    ADMIN_GROUP,
    ADMIN_PERMISSION_SET,
    ADMIN_USER,
] as const;

export const OBJECT_LEVEL_FIELDS = [
    "customer",
    "kanban_board",
    "organisation",
    "project",
    "request_for_change",
    "requirement",
    "schedule_object",
    "sprint",
    "task",
    "tag",
] as const;

export const ADDITIVE_FIELDS = [
    "document",
    "kanban_note",
    "project_note",
    "task_note",
    "requirement_note",
    "requirement_item_note",
    "organisation_note",
] as const;

// The kinds of object whose statuses an administrator edits, with the longest name each table allows
export const OBJECT_STATUS_DESTINATIONS = {
    requirement: 50,
    requirement_item: 50,
    project: 100,
    task: 100,
} as const;

export const HIGHER_ORDER_STATUSES = ["Backlog", "Normal", "Blocked", "Closed"] as const;

export const GDPR_TYPES = ["customer", "organisation", "user"] as const;
export const GDPR_OBJECT_KINDS = ["project", "requirement", "requirement_item", "task"] as const;
