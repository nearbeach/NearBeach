import type {UserSettingLevelInterface} from "@/utils/interfaces/stores/UserSettingLevelInterface.ts";

export type SettingDataInterface = {
    can_drag: boolean,
    levels: UserSettingLevelInterface[],
}