// permission.spec.ts
import {setActivePinia, createPinia} from "pinia";
import {describe, test, expect, beforeEach} from "vitest";
import {usePermissionStore} from "@/stores/permissions/permission.ts";
import type {PermissionDataInterface} from "@/utils/interfaces/stores/PermissionDataInterface.ts";

describe("Permission store - _getMaximumFieldValue action", () => {
    beforeEach(() => {
        setActivePinia(createPinia());
    });

    test("Permission Data is empty, and thus everything returns a 0", () => {
        const permissionStore = usePermissionStore();

        expect(permissionStore._getMaximumFieldValue("administration_assign_user_to_group")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("administration_create_group")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("administration_create_permission_set")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("administration_create_user")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("customer")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("document")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("group_name")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("kanban_board")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("organisation")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("organisation_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("project")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("project_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("request_for_change")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement_item_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("schedule_object")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("sprint")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("task")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("tag")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("kanban_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("task_note")).toBe(0);
    });

     test("Test with fake field", () => {
        const permissionStore = usePermissionStore();

        // Set the data
        permissionStore.permissionData = [
            {
                "administration_assign_user_to_group": 4,
                "administration_create_group": 4,
                "administration_create_permission_set": 4,
                "administration_create_user": 4,
                "customer": 4,
                "document": 1,
                "group_id": 1,
                "group_name": "Administration",
                "kanban_board": 4,
                "organisation": 4,
                "organisation_note": 1,
                "project": 4,
                "project_note": 1,
                "request_for_change": 4,
                "requirement": 4,
                "requirement_item_note": 1,
                "requirement_note": 1,
                "schedule_object": 4,
                "sprint": 1,
                "task": 4,
                "tag": 4,
                "kanban_note": 1,
                "task_note": 1
            },
            {
                "administration_assign_user_to_group": 0,
                "administration_create_group": 0,
                "administration_create_permission_set": 0,
                "administration_create_user": 0,
                "customer": 0,
                "document": 0,
                "group_id": 0,
                "group_name": "QA Team",
                "kanban_board": 0,
                "organisation": 0,
                "organisation_note": 0,
                "project": 0,
                "project_note": 0,
                "request_for_change": 0,
                "requirement": 0,
                "requirement_item_note": 0,
                "requirement_note": 0,
                "schedule_object": 0,
                "sprint": 0,
                "task": 0,
                "tag": 0,
                "kanban_note": 0,
                "task_note": 0
            }
        ];



        // Tests
        expect(permissionStore._getMaximumFieldValue("fake_field")).toBe(0);
    })

    test("Permission Data with variation number 1", () => {
        const permissionStore = usePermissionStore();

        // Set the data
        permissionStore.permissionData = [
            {
                "administration_assign_user_to_group": 4,
                "administration_create_group": 4,
                "administration_create_permission_set": 4,
                "administration_create_user": 4,
                "customer": 4,
                "document": 1,
                "group_id": 1,
                "group_name": "Administration",
                "kanban_board": 4,
                "organisation": 4,
                "organisation_note": 1,
                "project": 4,
                "project_note": 1,
                "request_for_change": 4,
                "requirement": 4,
                "requirement_item_note": 1,
                "requirement_note": 1,
                "schedule_object": 4,
                "sprint": 1,
                "task": 4,
                "tag": 4,
                "kanban_note": 1,
                "task_note": 1
            },
            {
                "administration_assign_user_to_group": 0,
                "administration_create_group": 0,
                "administration_create_permission_set": 0,
                "administration_create_user": 0,
                "customer": 0,
                "document": 0,
                "group_id": 0,
                "group_name": "QA Team",
                "kanban_board": 0,
                "organisation": 0,
                "organisation_note": 0,
                "project": 0,
                "project_note": 0,
                "request_for_change": 0,
                "requirement": 0,
                "requirement_item_note": 0,
                "requirement_note": 0,
                "schedule_object": 0,
                "sprint": 0,
                "task": 0,
                "tag": 0,
                "kanban_note": 0,
                "task_note": 0
            }
        ];



        // Tests
        expect(permissionStore._getMaximumFieldValue("administration_assign_user_to_group")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("administration_create_group")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("administration_create_permission_set")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("administration_create_user")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("customer")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("document")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("group_name")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("kanban_board")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("organisation")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("organisation_note")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("project")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("project_note")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("request_for_change")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("requirement")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("requirement_item_note")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("requirement_note")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("schedule_object")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("sprint")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("task")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("tag")).toBe(4);
        expect(permissionStore._getMaximumFieldValue("kanban_note")).toBe(1);
        expect(permissionStore._getMaximumFieldValue("task_note")).toBe(1);
    })


    test("Permission Data with variation number 2", () => {
        const permissionStore = usePermissionStore();

        // Set the data
        permissionStore.permissionData = [
            {
                "administration_assign_user_to_group": 3,
                "administration_create_group": 3,
                "administration_create_permission_set": 3,
                "administration_create_user": 3,
                "customer": 3,
                "document": 0,
                "group_id": 0,
                "group_name": "Administration",
                "kanban_board": 3,
                "organisation": 3,
                "organisation_note": 0,
                "project": 3,
                "project_note": 0,
                "request_for_change": 3,
                "requirement": 3,
                "requirement_item_note": 0,
                "requirement_note": 0,
                "schedule_object": 3,
                "sprint": 0,
                "task": 3,
                "tag": 3,
                "kanban_note": 0,
                "task_note": 0
            },
            {
                "administration_assign_user_to_group": 0,
                "administration_create_group": 0,
                "administration_create_permission_set": 0,
                "administration_create_user": 0,
                "customer": 0,
                "document": 0,
                "group_id": 0,
                "group_name": "QA Team",
                "kanban_board": 0,
                "organisation": 0,
                "organisation_note": 0,
                "project": 0,
                "project_note": 0,
                "request_for_change": 0,
                "requirement": 0,
                "requirement_item_note": 0,
                "requirement_note": 0,
                "schedule_object": 0,
                "sprint": 0,
                "task": 0,
                "tag": 0,
                "kanban_note": 0,
                "task_note": 0
            }
        ];



        // Tests
        expect(permissionStore._getMaximumFieldValue("administration_assign_user_to_group")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("administration_create_group")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("administration_create_permission_set")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("administration_create_user")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("customer")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("document")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("group_name")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("kanban_board")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("organisation")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("organisation_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("project")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("project_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("request_for_change")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("requirement")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("requirement_item_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("schedule_object")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("sprint")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("task")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("tag")).toBe(3);
        expect(permissionStore._getMaximumFieldValue("kanban_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("task_note")).toBe(0);
    })



    test("Permission Data with variation number 3", () => {
        const permissionStore = usePermissionStore();

        // Set the data
        permissionStore.permissionData = [
            {
                "administration_assign_user_to_group": 0,
                "administration_create_group": 0,
                "administration_create_permission_set": 0,
                "administration_create_user": 0,
                "customer": 0,
                "document": 0,
                "group_id": 0,
                "group_name": "QA Team",
                "kanban_board": 0,
                "organisation": 0,
                "organisation_note": 0,
                "project": 0,
                "project_note": 0,
                "request_for_change": 0,
                "requirement": 0,
                "requirement_item_note": 0,
                "requirement_note": 0,
                "schedule_object": 0,
                "sprint": 0,
                "task": 0,
                "tag": 0,
                "kanban_note": 0,
                "task_note": 0
            }
        ];

        // Tests
        expect(permissionStore._getMaximumFieldValue("administration_assign_user_to_group")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("administration_create_group")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("administration_create_permission_set")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("administration_create_user")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("customer")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("document")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("group_name")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("kanban_board")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("organisation")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("organisation_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("project")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("project_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("request_for_change")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement_item_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("requirement_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("schedule_object")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("sprint")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("task")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("tag")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("kanban_note")).toBe(0);
        expect(permissionStore._getMaximumFieldValue("task_note")).toBe(0);
    });
})
function makePermission(overrides: Partial<PermissionDataInterface> = {}): PermissionDataInterface {
    return {
        administration_assign_user_to_group: 0,
        administration_create_group: 0,
        administration_create_permission_set: 0,
        administration_create_user: 0,
        customer: 0,
        document: 0,
        group_id: 1,
        group_name: "Group 1",
        kanban_board: 0,
        organisation: 0,
        organisation_note: 0,
        project: 0,
        project_note: 0,
        request_for_change: 0,
        requirement: 0,
        requirement_item_note: 0,
        requirement_note: 0,
        schedule_object: 0,
        sprint: 0,
        task: 0,
        tag: 0,
        kanban_note: 0,
        task_note: 0,
        ...overrides,
    };
}

describe("Permission store - processing", () => {
    beforeEach(() => {
        setActivePinia(createPinia());
    });

    test("_getMaximumFieldValue returns 0 when permissionData is null", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = null;

        expect(permissionStore._getMaximumFieldValue("project")).toBe(0);
    });

    test("_getMaximumFieldValue ignores non-numeric fields", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [makePermission({ group_name: "Admins" })];

        expect(permissionStore._getMaximumFieldValue("group_name")).toBe(0);
    });

    test("_setMaximumPermissions takes the highest value across groups", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [
            makePermission({ project: 1, task: 3, settings: 2 } as Partial<PermissionDataInterface>),
            makePermission({ group_id: 2, project: 4, task: 2, kanban_board: 1 }),
        ];

        permissionStore._setMaximumPermissions();

        expect(permissionStore.maximumPermissions.project).toBe(4);
        expect(permissionStore.maximumPermissions.task).toBe(3);
        expect(permissionStore.maximumPermissions.kanban_board).toBe(1);
        expect(permissionStore.maximumPermissions.requirement).toBe(0);
        expect(permissionStore.maximumPermissions.settings).toBe(2);
    });

    test.each([
        "administration_assign_user_to_group",
        "administration_create_group",
        "administration_create_permission_set",
        "administration_create_user",
    ] as const)("%s alone grants administration permission", (field) => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [makePermission({ [field]: 1 })];

        permissionStore._setMaximumPermissions();
        permissionStore._setHasAdministrationPermission();

        expect(permissionStore.hasAdministrationPermission).toBe(true);
    });

    test("without administration fields there is no administration permission", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [makePermission({ project: 4 })];

        permissionStore._setMaximumPermissions();
        permissionStore._setHasAdministrationPermission();

        expect(permissionStore.hasAdministrationPermission).toBe(false);
    });

    test("_setUserGroups builds select options from the permission data", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [
            makePermission({ group_id: 5, group_name: "Five" }),
            makePermission({ group_id: 6, group_name: "Six" }),
        ];

        permissionStore._setUserGroups();

        expect(permissionStore.userGroups).toEqual([
            { value: "5", label: "Five", optGroup: "" },
            { value: "6", label: "Six", optGroup: "" },
        ]);
        expect(permissionStore.getUserGroups).toEqual(permissionStore.userGroups);
    });

    test("_setUserGroups gives an empty list when permissionData is null", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = null;

        permissionStore._setUserGroups();

        expect(permissionStore.userGroups).toEqual([]);
    });

    test("processPermissionData fills everything and marks the store loaded", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [
            makePermission({ project: 2, administration_create_user: 1 }),
        ];

        permissionStore.processPermissionData();

        expect(permissionStore.maximumPermissions.project).toBe(2);
        expect(permissionStore.hasAdministrationPermission).toBe(true);
        expect(permissionStore.userGroups).toHaveLength(1);
        expect(permissionStore.is_loaded).toBe(true);
    });

    test("hasPermission is true for a permission above zero", () => {
        const permissionStore = usePermissionStore();
        permissionStore.maximumPermissions.project = 1;

        expect(permissionStore.hasPermission("project")).toBe(true);
    });

    test("hasPermission is false for a known permission at zero", () => {
        const permissionStore = usePermissionStore();

        expect(permissionStore.hasPermission("project")).toBe(false);
    });

    test("hasPermission defaults to true for unknown destinations", () => {
        const permissionStore = usePermissionStore();

        expect(permissionStore.hasPermission("dashboard")).toBe(true);
    });

    test("getErrorInformation returns the stored error", () => {
        const permissionStore = usePermissionStore();
        permissionStore.errorInformation = "Something broke";

        expect(permissionStore.getErrorInformation).toBe("Something broke");
    });
});

describe("Permission store - state getters", () => {
    beforeEach(() => {
        setActivePinia(createPinia());
    });

    test("getCurrentObjectPermissions returns the current object permissions", () => {
        const permissionStore = usePermissionStore();
        permissionStore.currentObjectPermissions.document = 3;

        expect(permissionStore.getCurrentObjectPermissions).toEqual(permissionStore.currentObjectPermissions);
        expect(permissionStore.getCurrentObjectPermissions?.document).toBe(3);
    });

    test("getMaximumPermissions returns the maximum permissions", () => {
        const permissionStore = usePermissionStore();
        permissionStore.maximumPermissions.project = 4;

        expect(permissionStore.getMaximumPermissions).toEqual(permissionStore.maximumPermissions);
        expect(permissionStore.getMaximumPermissions?.project).toBe(4);
    });

    test("getPermissionData returns the permission data", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [makePermission({ group_id: 8 })];

        expect(permissionStore.getPermissionData).toEqual(permissionStore.permissionData);
    });

    test("processPermissionData maps schedule_object onto scheduled_object", () => {
        const permissionStore = usePermissionStore();
        permissionStore.permissionData = [
            {schedule_object: 2, group_id: 1, group_name: "A"},
            {schedule_object: 4, group_id: 2, group_name: "B"},
        ] as unknown as typeof permissionStore.permissionData;

        permissionStore.processPermissionData();

        expect(permissionStore.maximumPermissions.scheduled_object).toBe(4);
        expect(permissionStore.hasPermission("scheduled_object")).toBe(true);
    });
});

describe("Permission store - hasAdministrationLevel getter", () => {
    beforeEach(() => {
        setActivePinia(createPinia());
    });

    function storeWith(create_group: number, assign: number) {
        const permissionStore = usePermissionStore();
        permissionStore.maximumPermissions.administration_create_group = create_group;
        permissionStore.maximumPermissions.administration_assign_user_to_group = assign;
        return permissionStore;
    }

    test("a user with no administration levels has none", () => {
        const permissionStore = usePermissionStore();

        expect(permissionStore.hasAdministrationLevel(["administration_create_group"], 1)).toBe(false);
    });

    test("one field reaching the level is enough", () => {
        const permissionStore = storeWith(0, 2);

        expect(permissionStore.hasAdministrationLevel(["administration_create_group", "administration_assign_user_to_group"], 2)).toBe(true);
    });

    test("the level has to be reached, not just held", () => {
        const permissionStore = storeWith(2, 0);

        expect(permissionStore.hasAdministrationLevel(["administration_create_group"], 3)).toBe(false);
        expect(permissionStore.hasAdministrationLevel(["administration_create_group"], 2)).toBe(true);
    });

    test("a field the store does not know counts as none", () => {
        const permissionStore = storeWith(4, 4);

        expect(permissionStore.hasAdministrationLevel(["not_a_field"], 1)).toBe(false);
    });
});
