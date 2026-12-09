// store/object.ts
import {defineStore} from 'pinia'
import type {GroupInterface} from "@/utils/interfaces/stores/GroupInterface.ts";
import type {UserInterface} from "@/utils/interfaces/stores/UserInterface.ts";
import type {OrganisationInterface} from "@/utils/interfaces/stores/OrganisationInterface.ts";
import type {CustomerInterface} from "@/utils/interfaces/stores/CustomerInterface.ts";
import type {KanbanColumnLevelInterface} from "@/utils/interfaces/stores/KanbanColumnLevelInterface.ts";
import type {StatusInterface} from "@/utils/interfaces/stores/StatusInterface.ts";
import type {KanbanStatusInterface} from "@/utils/interfaces/stores/KanbanStatusInterface.ts";
import type {KanbanCardInterface} from "@/utils/interfaces/KanbanCardInterface.ts";
import type {UserSettingInterface} from "@/utils/interfaces/stores/UserSettingInterface.ts";

export const useObjectStore = defineStore('object', {
    state: () => ({
        customers: [] as CustomerInterface[],
        description: "",
        destination: "",
        end_date: null as string | null,
        group_list: [] as GroupInterface[],
        id: 0,
        is_loaded: false,
        kanban_card: [] as KanbanCardInterface[],
        kanban_column: [] as KanbanColumnLevelInterface[] | null,
        kanban_level: [] as KanbanColumnLevelInterface[] | null,
        organisation: {} as OrganisationInterface | null,
        parent_destination: "" as string,
        parent_id: 0,
        potential_user_list: [] as UserInterface[],
        priority: {
            value: 0,
            label: "",
        },
        start_date: null as string | null,
        status: {
            id: 0,
            status: "",
            higher_order_status: {
                value: "",
                label: "",
            }
        } as StatusInterface | KanbanStatusInterface,
        story_point: 0,
        title: "",
        type: {
            id: 0,
            type: "",
        },
        user_list: [] as UserInterface[],
        user_setting: {} as UserSettingInterface | null,
    }),
    actions: {
        applyPermissions() {
            // Method
            // Recreate the user_settings -> levels array.
            // A little more work at the initial stage, but a lot less work later
            const user_setting: UserSettingInterface = this.user_setting
                ?? {object_id: null, setting_data: {can_drag: true, levels: []}, setting_type: ""};

            // Set levels
            user_setting.setting_data.levels = this.kanban_level?.map((level) => {
                // Get permission data
                const permissions = this.user_setting?.setting_data?.levels?.filter((row) => {
                    return row.level_id === level.id;
                }) ?? [];

                if (permissions.length === 0) {
                    // Default
                    return {
                        level_id: level.id,
                        is_collapsed: false,
                    };
                }

                // Return the permission data
                return {
                    level_id: level.id,
                    is_collapsed: permissions[0].is_collapsed ?? false,
                };
            }) ?? [];

            // Update the user settings
            this.user_setting = user_setting;
        },
        removeCustomer(customer_id: number) {
            this.customers = this.customers.filter((row) => {
                return row.id !== customer_id;
            });
        },
        removeGroup(group_id: number) {
            this.group_list = this.group_list.filter((row) => {
                return row.id !== group_id;
            });
        },
        removeUser(user_id: number) {
            this.user_list = this.user_list.filter((row) => {
                return row.id !== user_id;
            });
        },
        resetObject() {
            this.customers = [];
            this.description = "";
            this.destination = "";
            this.end_date = null;
            this.group_list = [];
            this.id = 0;
            this.is_loaded = false;
            this.kanban_card = [];
            this.kanban_column = [];
            this.kanban_level = [];
            this.organisation = null;
            this.parent_destination = "";
            this.parent_id = 0;
            this.priority = {
                value: 0,
                label: "",
            };
            this.start_date = null;
            this.status = {
                id: 0,
                status: "",
                higher_order_status: {
                    value: "",
                    label: "",
                }
            };
            this.story_point = 0;
            this.title = "";
            this.type = {
                id: 0,
                type: "",
            };
            this.user_list = [];
            this.user_setting = null;
        }
    },
    getters: {
        availableUsersToAdd: (state) => {
            // Send back a list of users that are not in user list
            return state.potential_user_list.filter((row: UserInterface) => {
                return !state.user_list.some(user => row.id === user.id);
            });
        },
        fetchArrayOfGroupIds: (state) => {
            return state.group_list.map((row) => {
                return row.id;
            });
        },
    }
});